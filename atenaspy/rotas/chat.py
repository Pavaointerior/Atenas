"""Chat do agente: sessões persistentes e tarefas acompanhadas por polling.

POST /api/chat cria a tarefa e responde `{job, sessao}` na hora. A tela
consulta GET /api/job até o estado virar concluido, erro ou parado — é o que
mantém o turno vivo quando a página é recarregada. Parar e falar no meio do
turno são POST /api/job/parar e POST /api/job/mensagem.

O corpo do pedido é JSON: {"mensagem": "...", "sessao": "s_...", "agente": "",
"modelo": "", "anexos": [{"nome", "tipo", "dataUrl"}]}.
"""

from atenaspy.nucleo import caminhos, jobs, sessoes

Ocupada = jobs.Ocupada


def sessao_padrao(pasta_dados):
    """Sessão mais recente; cria uma quando ainda não existe nenhuma."""
    itens = sessoes.listar(pasta_dados)
    if itens:
        return itens[0]["id"]
    return sessoes.criar(pasta_dados)["id"]


def _texto(consulta, chave):
    """Valor único da query string (o servidor entrega lista), ou None."""
    valores = consulta.get(chave)
    if not valores:
        return None
    return valores[0] if isinstance(valores, list) else str(valores)


# ---------- tarefas ----------

def iniciar_conversa(consulta, corpo):
    pasta = caminhos.dados()
    ident = str(corpo.get("sessao") or "").strip() or sessao_padrao(pasta)
    anexos = corpo.get("anexos") or []
    if not isinstance(anexos, list):
        raise TypeError("anexos deve ser uma lista")
    job = jobs.iniciar(pasta, ident, corpo.get("mensagem"),
                       agente_id=corpo.get("agente") or "",
                       modelo=corpo.get("modelo") or "",
                       anexos=anexos)
    return {"job": job["id"], "sessao": ident, "base": job["base"],
            "estado": job["estado"], "modelo": job["modelo"]}


def ler_job(consulta):
    job = jobs.ler(caminhos.dados(), _texto(consulta, "id") or "")
    if not job:
        raise FileNotFoundError("tarefa nao encontrada")
    return job


def jobs_ativos(consulta):
    return {"ativos": jobs.ativos(caminhos.dados())}


def parar_job(consulta, corpo):
    return {"ok": jobs.parar(caminhos.dados(), corpo.get("id"))}


def enviar_mensagem(consulta, corpo):
    return {"ok": jobs.injetar(caminhos.dados(), corpo.get("id"),
                               corpo.get("mensagem"))}


def aprovar_job(consulta, corpo):
    jid = corpo.get("id")
    aceita = bool(corpo.get("aceita"))
    if not jid:
        raise ValueError("id do job ausente")
    ok = jobs.responder_aprovacao(caminhos.dados(), jid, aceita)
    return {"ok": bool(ok)}


# ---------- sessões ----------

def listar_sessoes(consulta):
    return {"sessoes": sessoes.listar(caminhos.dados(),
                                      agente=_texto(consulta, "agente"),
                                      projeto=_texto(consulta, "projeto"))}


def criar_sessao(consulta, corpo):
    return sessoes.criar(caminhos.dados(), corpo.get("titulo") or "",
                         agente=corpo.get("agente") or "",
                         projeto=corpo.get("projeto") or "")


def abrir_sessao(consulta):
    return sessoes.ler(caminhos.dados(), _texto(consulta, "id") or "")


def editar_sessao(consulta, corpo):
    pasta = caminhos.dados()
    ident = corpo.get("id")
    acao = str(corpo.get("acao") or "renomear")
    if acao == "limpar":
        return sessoes.limpar(pasta, ident)
    if acao == "dono":
        return sessoes.definir_dono(pasta, ident, corpo.get("agente"), corpo.get("projeto"))
    return sessoes.renomear(pasta, ident, corpo.get("titulo"))


def apagar_sessao(consulta, corpo):
    return sessoes.apagar(caminhos.dados(), corpo.get("id"))