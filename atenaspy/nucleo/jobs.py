"""Tarefas do chat: cada turno roda fora do pedido HTTP.

O envio cria o job e devolve na hora; a tela acompanha por polling em
`/api/job`. É o que faz o turno sobreviver a recarregar a página e o que
impede duas tarefas disputarem a mesma sessão.

Estados:

    rodando → concluido | erro | parado
    rodando → parando → parado        (quando alguém pede para parar)

O job tem duas metades: o que a tela vê (`transcricao`, parciais, uso) e o
que só existe em memória (o evento de parada e a fila de mensagens).

Regras que este módulo garante:

* gravação em disco nunca acontece com o `_LOCK` na mão;
* o controle do job só é descartado depois que o estado final foi gravado;
* mensagem digitada no fim do turno não se perde: entra na fila ou é
  recusada com `False`, nunca descartada em silêncio;
* job órfão de um processo anterior é reconciliado na leitura.
"""

import copy
import json
import logging

logger = logging.getLogger(__name__)
import os
import re
import threading
import time

from atenaspy.modulos import laco
from atenaspy.nucleo import segundoplano, sessoes

PADRAO_ID = re.compile(r"^j_[0-9]{10,20}$")
VIVOS = ("rodando", "parando")
CONCLUIDOS_EM_MEMORIA = 20
INTERVALO_GRAVACAO = 1.0

_LOCK = threading.RLock()
_LOCK_DISCO = threading.Lock()   # serializa a gravação, sem segurar o _LOCK
_JOBS = {}       # id -> job
_CONTROLE = {}   # id -> {"parar": Event, "fila": [textos], "aprovar": {evento, resultado}}
_SEQUENCIA = [0]


class Ocupada(Exception):
    """A sessão já tem uma tarefa viva: a tela deve entrar nela."""

    def __init__(self, jid):
        super().__init__("esta sessao ja tem uma tarefa em andamento")
        self.job = jid


# ---------- arquivos ----------

def _pasta(pasta_dados):
    return os.path.join(pasta_dados, "jobs")


def _caminho(pasta_dados, jid):
    return os.path.join(_pasta(pasta_dados), jid + ".json")


def _gravar(pasta_dados, job):
    """Grava o job no disco. Nunca chamar com o `_LOCK` na mão."""
    with _LOCK_DISCO:
        pasta = _pasta(pasta_dados)
        os.makedirs(pasta, exist_ok=True)
        caminho = _caminho(pasta_dados, job["id"])
        temporario = caminho + ".tmp"
        with open(temporario, "w", encoding="utf-8") as arquivo:
            json.dump(job, arquivo, ensure_ascii=False)
        os.replace(temporario, caminho)


def novo_id():
    """Id único mesmo com dois pedidos no mesmo milissegundo."""
    with _LOCK:
        _SEQUENCIA[0] = (_SEQUENCIA[0] + 1) % 1000
        sufixo = _SEQUENCIA[0]
    return f"j_{int(time.time() * 1000)}{sufixo}"


def _podar():
    """Mantém em memória só os jobs recém-concluídos. Quem chama segura o lock."""
    concluidos = [(jid, job) for jid, job in _JOBS.items()
                  if job.get("estado") not in VIVOS]
    if len(concluidos) <= CONCLUIDOS_EM_MEMORIA:
        return
    concluidos.sort(key=lambda par: par[1].get("atualizado") or 0)
    for jid, _ in concluidos[:len(concluidos) - CONCLUIDOS_EM_MEMORIA]:
        _JOBS.pop(jid, None)


# ---------- leitura ----------

def _reconciliar(job):
    """Job vivo no disco sem thread viva é resto de um processo anterior."""
    if job.get("estado") in VIVOS:
        job["estado"] = "parado"
        job["erro"] = job.get("erro") or "tarefa interrompida pelo reinicio do app"
        job["atualizado"] = time.time()
        job["aprovacao"] = None   # ninguém mais espera esta aprovação
    return job


def ler(pasta_dados, jid):
    """Job por id (memória primeiro, disco depois); None quando não existe."""
    ident = str(jid or "").strip()
    if not PADRAO_ID.match(ident):
        return None
    with _LOCK:
        job = _JOBS.get(ident)
        if job:
            return copy.deepcopy(job)
    try:
        with open(_caminho(pasta_dados, ident), encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return None
    if not isinstance(dados, dict):
        return None
    return _reconciliar(dados)


def ativos(pasta_dados):
    """{sessao: id do job} das tarefas que ainda estão rodando."""
    with _LOCK:
        return {job["sessao"]: jid for jid, job in _JOBS.items()
                if job.get("sessao") and job.get("estado") in VIVOS}


# ---------- criação ----------

def _novo_job(jid, sessao, agente_id, modelo, base):
    agora = time.time()
    return {
        "id": jid, "sessao": sessao, "agente": str(agente_id or ""),
        "modelo": str(modelo or ""), "estado": "rodando",
        "transcricao": [], "parcial": "", "parcial_r": "", "parcial_p": None,
        "base": base, "erro": "",
        "uso_ok": False, "entrada": 0, "saida": 0, "tokens": 0,
        "cache_hit": 0, "cache_miss": 0, "cache_gravado": 0,
        "ultimo_prompt": 0, "janela": 0,
        # Estado da janela de reconexao (None = sem falha de conexao no turno).
        "reconexao": None,
        # Aprovacao pendente de uma ferramenta (None = sem nada para aprovar).
        "aprovacao": None,
        "criado": agora, "atualizado": agora, "salvo_em": 0.0,
    }


def iniciar(pasta_dados, sessao, texto, agente_id="", modelo="", anexos=()):
    """Cria e dispara o turno. Devolve o job já em memória.

    Levanta FileNotFoundError quando a sessão não existe e Ocupada quando ela
    já tem tarefa viva (a tela usa o id devolvido em `Ocupada.job`).
    """
    ident = str(sessao or "").strip()
    if not ident:
        raise ValueError("sessao ausente")
    anexos = [a for a in (anexos or ()) if isinstance(a, dict)]
    if not str(texto or "").strip() and not anexos:
        raise ValueError("mensagem vazia")

    sessao_reg = sessoes.ler(pasta_dados, ident)
    base = len(sessao_reg.get("mensagens") or [])

    with _LOCK:
        for jid, job in _JOBS.items():
            if job.get("sessao") == ident and job.get("estado") in VIVOS:
                raise Ocupada(jid)
        jid = novo_id()
        while jid in _JOBS:
            jid = novo_id()
        job = _novo_job(jid, ident, agente_id, modelo, base)
        _JOBS[jid] = job
        _CONTROLE[jid] = {"parar": threading.Event(), "fila": [], "aprovar": None}
        _podar()
        copia = copy.deepcopy(job)
    _gravar(pasta_dados, copia)

    linha = threading.Thread(
        target=_rodar, name="atenas-job-" + jid, daemon=True,
        args=(pasta_dados, jid, ident, texto, agente_id, modelo, tuple(anexos)))
    linha.start()
    return copia


# ---------- controle ----------

def parar(pasta_dados, jid):
    """Pede a interrupção. Devolve False quando a tarefa já não está viva."""
    ident = str(jid or "").strip()
    with _LOCK:
        controle = _CONTROLE.get(ident)
        if not controle:
            return False
        controle["parar"].set()
        job = _JOBS.get(ident)
        if not job or job.get("estado") not in VIVOS:
            return False
        job["estado"] = "parando"
        job["atualizado"] = time.time()
        copia = copy.deepcopy(job)
    _gravar(pasta_dados, copia)
    return True


def aprovacao_pendente(jid):
    """Devolve {pergunta, nome, args} quando o job está esperando aprovação,
    ou None quando não há aprovação pendente."""
    ident = str(jid or "").strip()
    with _LOCK:
        job = _JOBS.get(ident)
        if not job:
            return None
        ap = job.get("aprovacao")
        return copy.deepcopy(ap) if ap else None


def responder_aprovacao(pasta_dados, jid, aceita):
    """Registra a decisão do usuário (True = aprova, False = recusa) e
    desbloqueia o job que está esperando. Devolve False quando não há
    aprovação pendente ou o job não existe."""
    ident = str(jid or "").strip()
    with _LOCK:
        controle = _CONTROLE.get(ident)
        job = _JOBS.get(ident)
        if not controle or not job:
            return False
        ap = controle.get("aprovar")
        if not ap:
            return False
        ap["resultado"] = aceita
        # Some com o pedido na hora: a tela não pode reabrir a janela enquanto
        # a thread do job ainda está acordando.
        job["aprovacao"] = None
        job["atualizado"] = time.time()
        copia = copy.deepcopy(job)
        ap["evento"].set()
    _gravar(pasta_dados, copia)
    return True


def injetar(pasta_dados, jid, texto):
    """Põe uma mensagem na fila do agente; ele a lê no próximo ponto seguro.

    Devolve False quando o job não existe ou já terminou — a tela avisa o
    usuário em vez de perder a mensagem em silêncio.
    """
    limpo = str(texto or "").strip()
    if not limpo:
        return False
    ident = str(jid or "").strip()
    with _LOCK:
        controle = _CONTROLE.get(ident)
        job = _JOBS.get(ident)
        if not controle or not job or job.get("estado") not in VIVOS:
            return False
        controle["fila"].append(limpo)
    return True


# ---------- execução ----------

def _rodar(pasta_dados, jid, sessao, texto, agente_id, modelo, anexos):
    with _LOCK:
        controle = _CONTROLE.get(jid) or {"parar": threading.Event(), "fila": [], "aprovar": None}
    parada = controle["parar"]

    def ao_evento(evento):
        _aplicar(pasta_dados, jid, evento)

    def proxima():
        with _LOCK:
            fila = controle["fila"]
            return fila.pop(0) if fila else None

    def aprovar(pergunta, nome, argumentos):
        """Bloqueia a ferramenta até o usuário aprovar ou recusar via tela."""
        evento = threading.Event()
        with _LOCK:
            controle["aprovar"] = {"evento": evento, "resultado": None}
            job = _JOBS.get(jid)
            if job is not None:
                job["aprovacao"] = {"pergunta": pergunta, "nome": nome,
                                    "args": argumentos, "id": jid}
                job["atualizado"] = time.time()
                copia = copy.deepcopy(job)
            else:
                copia = None
        if copia is not None:
            _gravar(pasta_dados, copia)

        # Espera a decisão, mas acorda também quando o turno pede para parar.
        while not evento.wait(0.5):
            if parada.is_set():
                break

        with _LOCK:
            ap = controle.get("aprovar") or {}
            resultado = ap.get("resultado")
            controle["aprovar"] = None
            job = _JOBS.get(jid)
            if job is not None:
                job["aprovacao"] = None
                job["atualizado"] = time.time()
                copia = copy.deepcopy(job)
            else:
                copia = None
        if copia is not None:
            _gravar(pasta_dados, copia)
        return bool(resultado)

    segundoplano.entrar()
    try:
        laco.responder(pasta_dados, sessao, texto, ao_evento, agente_id,
                       modelo=modelo, anexos=anexos,
                       parar=parada.is_set, fila=proxima,
                       ao_evento_rede=ao_evento, aprovar=aprovar)
        _fechar(pasta_dados, jid, "parado" if parada.is_set() else "concluido")
    except Exception as erro:
        logger.exception("job %s falhou: %s")
        _falhar(pasta_dados, jid, str(erro))
    finally:
        with _LOCK:
            _CONTROLE.pop(jid, None)
        segundoplano.sair()


def _aplicar(pasta_dados, jid, evento):
    """Do evento do agente para o que a tela vê."""
    tipo = evento.get("tipo")
    with _LOCK:
        job = _JOBS.get(jid)
        if not job:
            return
        agora = time.time()
        gravar = False

        if tipo == "delta":
            job["parcial"] += evento.get("texto") or ""
        elif tipo == "raciocinio":
            job["parcial_r"] += evento.get("texto") or ""
        elif tipo == "chamada":
            _fechar_texto(job)
            passo = {"role": "passo", "ferramenta": evento.get("nome") or "",
                     "args": evento.get("argumentos") or "",
                     "content": "", "erro": False,
                     "id": evento.get("id") or ""}
            job["transcricao"].append(passo)
            job["parcial_p"] = {"ferramenta": passo["ferramenta"], "args": passo["args"]}
            gravar = True
        elif tipo == "resultado":
            _concluir_passo(job, evento.get("id") or "", evento.get("resultado") or "")
            gravar = True
        elif tipo == "rodada":
            _fechar_texto(job)
            job["transcricao"].append({"role": "rodada"})
            gravar = True
        elif tipo == "usuario":
            _fechar_texto(job)
            job["transcricao"].append({"role": "user", "content": evento.get("texto") or ""})
            gravar = True
        elif tipo == "fim":
            _fechar_texto(job)
            _somar_uso(job, evento.get("uso") or {})
            if evento.get("janela"):
                job["janela"] = int(evento["janela"] or 0)
            gravar = True
        elif tipo in ("reconectando", "reconectado", "reconexao_esgotada"):
            # Falha de conexao: a tela abre a janela e o turno fica esperando
            # aqui. Nada entra na transcricao — nao e fala do modelo.
            if tipo == "reconectado":
                job["reconexao"] = None
            else:
                job["reconexao"] = {
                    "estado": tipo,
                    "tentativa": int(evento.get("tentativa") or 0),
                    "total": int(evento.get("total") or 0),
                    "espera": evento.get("espera") or 0,
                    "host": evento.get("host") or "",
                    "motivo": evento.get("motivo") or "",
                }
            gravar = True
        elif tipo == "erro":
            _fechar_texto(job)
            job["transcricao"].append({"role": "assistant", "content": "",
                                       "erro": evento.get("mensagem") or ""})
            gravar = True

        job["atualizado"] = agora
        if not gravar and agora - job.get("salvo_em", 0.0) < INTERVALO_GRAVACAO:
            return
        job["salvo_em"] = agora
        copia = copy.deepcopy(job)
    _gravar(pasta_dados, copia)


def _fechar_texto(job):
    """O texto acumulado vira uma fala da transcrição (com o raciocínio antes)."""
    if job.get("parcial_r"):
        job["transcricao"].append({"role": "raciocinio", "content": job["parcial_r"]})
        job["parcial_r"] = ""
    if job.get("parcial"):
        job["transcricao"].append({"role": "assistant", "content": job["parcial"]})
        job["parcial"] = ""


def _concluir_passo(job, ident, resultado):
    """Casa o resultado com a chamada de mesmo id; sem id, usa o último aberto."""
    alvo = None
    for item in reversed(job["transcricao"]):
        if item.get("role") != "passo" or item.get("content"):
            continue
        if ident and item.get("id") == ident:
            alvo = item
            break
        if not ident and alvo is None:
            alvo = item
    if alvo is None:
        for item in reversed(job["transcricao"]):
            if item.get("role") == "passo" and not item.get("content"):
                alvo = item
                break
    if alvo is not None:
        alvo["content"] = resultado
        alvo["erro"] = str(resultado).startswith('{"erro"')
    job["parcial_p"] = None


def _numero(*valores):
    for valor in valores:
        try:
            numero = int(valor)
        except (TypeError, ValueError):
            continue
        if numero > 0:
            return numero
    return 0


def _somar_uso(job, uso):
    if not isinstance(uso, dict) or not uso:
        return
    detalhe = uso.get("prompt_tokens_details") or {}
    entrada = _numero(uso.get("prompt_tokens"), uso.get("input_tokens"))
    saida = _numero(uso.get("completion_tokens"), uso.get("output_tokens"))
    acerto = _numero(detalhe.get("cached_tokens"), uso.get("cache_read_input_tokens"))
    if acerto > entrada:
        logger.warning("uso inconsistente no job %s: cache %s > entrada %s",
                        job.get("id"), acerto, entrada)
        acerto = entrada
    job["entrada"] += entrada
    job["saida"] += saida
    job["cache_hit"] += acerto
    job["cache_miss"] += entrada - acerto
    job["tokens"] = job["entrada"] + job["saida"]
    job["ultimo_prompt"] = entrada
    job["uso_ok"] = job["entrada"] > 0 or job["saida"] > 0


def _finalizar(pasta_dados, jid, estado, mensagem=""):
    """Grava o estado final e só então libera o controle do job."""
    with _LOCK:
        job = _JOBS.get(jid)
        if not job:
            return
        _fechar_texto(job)
        job["parcial_p"] = None
        job["aprovacao"] = None
        job["estado"] = estado
        job["atualizado"] = time.time()
        if mensagem:
            job["erro"] = mensagem
            job["transcricao"].append({"role": "assistant", "content": "",
                                       "erro": mensagem})
        copia = copy.deepcopy(job)
    _gravar(pasta_dados, copia)


def _fechar(pasta_dados, jid, estado):
    _finalizar(pasta_dados, jid, estado)


def _falhar(pasta_dados, jid, mensagem):
    _finalizar(pasta_dados, jid, "erro", str(mensagem or "falha desconhecida"))
