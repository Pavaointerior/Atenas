"""Ligação de voz (speech to speech) com o provedor escolhido no cartão.

Um socket por sessão. Quem abre escolhe o tipo pelo cartão salvo em
`dados/voz.json`; o módulo em `atenaspy/modulos/voz/` diz o endereço, o
formato do áudio e como traduzir os eventos.

Caminho usado (medido em /docs/live-api/live-interactions.md, 2026-12-22):

    WSS /v1beta/interactions/live
    cabeçalho `x-goog-api-key`
    primeiro evento: `interaction.create` com model, store=false,
    system_instruction e generation_config
    depois: `input.audio.append` (PCM 16 kHz em base64)
    volta: `output.audio.append` (PCM 24 kHz em base64), `interaction.completed`

O formato exato do corpo de `interaction.create` NÃO foi medido: a doc só diz
quais campos ele leva. Se o servidor recusar, o texto do erro dele volta
inteiro para a tela — é o que o teste mostra.
"""

import base64
import json
import time

from atenaspy.modulos import voz as modulos_voz
from atenaspy.nucleo import voz_chaves, voz_config, ws

PRAZO = 20.0
# Eventos que confirmam a sessão aberta.
CONFIRMAM = ("interaction.created", "interaction.connected", "interaction.status_update")
# Eventos que encerram a espera do teste.
ENCERRAM = ("interaction.completed", "interaction.cancelled", "error")


class Sessao:
    """Socket aberto de uma sessão de voz."""

    def __init__(self, socket_ws, modulo, cfg):
        self.ws = socket_ws
        self.modulo = modulo
        self.cfg = cfg
        self.eventos = []

    def enviar_audio(self, pcm):
        """Manda um pedaço de PCM (bytes) como o provedor pede."""
        self.ws.enviar_json({"event_type": "input.audio.append",
                             "data": base64.b64encode(pcm).decode("ascii")})

    def resultado(self, ident, nome, saida, falhou=False):
        """Devolve ao provedor o resultado de uma ferramenta."""
        self.ws.enviar_json({"event_type": "function_result", "call_id": ident,
                             "name": nome, "is_error": bool(falhou), "result": saida})

    def texto(self, texto):
        self.ws.enviar_json({"event_type": "input", "content": [{"type": "text", "text": texto}]})

    def completar(self):
        try:
            self.ws.enviar_json({"event_type": "interaction.complete"})
        except ws.ErroWs:
            pass

    def receber(self):
        """Próximo evento interno, ou None quando o servidor fechar."""
        while True:
            cru = self.ws.receber()
            if cru is None:
                return None
            if isinstance(cru, bytes):
                # O Gemini manda os eventos JSON em quadro binario (medido 22/12).
                try:
                    cru = cru.decode("utf-8")
                except UnicodeDecodeError:
                    continue
            try:
                dados = json.loads(cru)
            except ValueError:
                self.eventos.append({"cru": cru[:200]})
                continue
            self.eventos.append(dados)
            traduzido = self.modulo.evento(dados)
            if traduzido:
                return traduzido
            if dados.get("event_type") in ENCERRAM:
                return {"tipo": "fim", "cru": dados}

    def fechar(self):
        self.ws.fechar()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.fechar()


def _cabecalhos(modulo, chave):
    if modulo.AUTENTICACAO == "chave":
        return [("x-goog-api-key", chave)]
    return [("Authorization", "Bearer " + chave)]


def abrir(pasta_dados, instrucoes="", prazo=PRAZO, ferramentas=None, ajustes=None):
    """Abre a sessão, passando para a próxima chave se a cota acabou."""
    return voz_chaves.tentar(
        pasta_dados, lambda: _abrir(pasta_dados, instrucoes, prazo, ferramentas, ajustes))


def _abrir(pasta_dados, instrucoes, prazo, ferramentas, ajustes):
    """Abre a sessão de voz e devolve a Sessao (já com interaction.create enviado)."""
    cfg = voz_config.ler(pasta_dados)
    cfg.update(ajustes or {})
    tipos = modulos_voz.tipos()
    modulo = tipos.get(cfg["tipo"])
    if modulo is None:
        raise ValueError("tipo de voz nao instalado: " + str(cfg["tipo"]))
    chave = voz_config.chave(pasta_dados)
    if not chave:
        raise ValueError("sem chave: salve a chave da voz na tela de Voz")
    corpo = modulo.abrir(cfg["modelo"], cfg["voz"], instrucoes, chave, ferramentas)
    if cfg.get("idioma"):
        fala = (corpo.get("generation_config") or {}).get("speech_config") or []
        if fala:
            fala[0]["language"] = cfg["idioma"]
    corpo["event_type"] = "interaction.create"
    socket_ws = ws.Socket(modulo.ENDERECO, _cabecalhos(modulo, chave), prazo=prazo)
    sessao = Sessao(socket_ws, modulo, cfg)
    sessao.chave = chave
    socket_ws.enviar_json(corpo)
    return sessao


def testar(pasta_dados, instrucoes="Teste de ligação do Atenas.", segundos=15.0):
    """Abre a sessão e espera a confirmação. Devolve etapa por etapa."""
    etapas = []

    def etapa(nome, ok, detalhe=""):
        etapas.append({"nome": nome, "ok": bool(ok), "detalhe": str(detalhe)[:500]})

    try:
        cfg = voz_config.ler(pasta_dados)
        modulo = modulos_voz.tipos().get(cfg["tipo"])
        if modulo is None:
            raise ValueError("tipo de voz nao instalado: " + str(cfg["tipo"]))
        etapa("catalogo", True, "%s · %s · voz %s" % (modulo.ROTULO, cfg["modelo"], cfg["voz"]))
        chave = voz_config.chave(pasta_dados)
        if not chave:
            raise ValueError("sem chave: cole a chave na tela de Voz e salve")
        etapa("chave", True, "guardada (%d caracteres)" % len(chave))
    except ValueError as erro:
        etapa("configuracao", False, erro)
        return {"ok": False, "etapas": etapas}

    sessao, socket_ws = None, None
    try:
        socket_ws = ws.Socket(modulo.ENDERECO, _cabecalhos(modulo, chave), prazo=PRAZO)
        etapa("socket", True, modulo.ENDERECO)
        sessao = Sessao(socket_ws, modulo, cfg)
        corpo = modulo.abrir(cfg["modelo"], cfg["voz"], instrucoes, chave)
        corpo["event_type"] = "interaction.create"
        socket_ws.enviar_json(corpo)
        etapa("interaction.create", True, "enviado")
        limite = time.time() + float(segundos)
        confirmou = False
        while time.time() < limite:
            cru = socket_ws.receber()
            if cru is None:
                motivo = (socket_ws.motivo_fechamento or "").strip()
                etapa("resposta", False, motivo or "o servidor fechou a conexao")
                break
            if isinstance(cru, bytes):
                cru = cru.decode("utf-8", "replace")
            try:
                dados = json.loads(cru)
            except ValueError:
                dados = {"cru": str(cru)[:200]}
            tipo = dados.get("event_type") or ""
            if tipo == "error" or dados.get("error"):
                etapa("resposta", False, json.dumps(dados, ensure_ascii=False)[:500])
                break
            if tipo in CONFIRMAM:
                confirmou = True
                etapa("resposta", True, tipo)
                break
            etapa("evento", True, tipo or "sem event_type")
        return {"ok": confirmou, "etapas": etapas}
    except (ws.ErroWs, ValueError, OSError) as erro:
        etapa("socket" if not etapa_ok(etapas, "socket") else "resposta", False, erro)
        return {"ok": False, "etapas": etapas}
    finally:
        if sessao is not None:
            sessao.fechar()


def etapa_ok(etapas, nome):
    for item in etapas:
        if item["nome"] == nome:
            return item["ok"]
    return False
