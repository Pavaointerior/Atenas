"""Ditado em tempo real com o Gemini Transcribe Live.

Uma ligação WebSocket enquanto o microfone estiver ligado. O provedor manda um
texto provisório enquanto a pessoa fala e depois o texto final de cada trecho.
Usa a mesma chave guardada no cartão de Voz.
"""

import base64
import json
import logging
import threading
import time

from atenaspy.nucleo import voz_chaves, voz_config, ws

logger = logging.getLogger(__name__)

MODELO = "models/gemini-transcribe-live-1"
ENDERECO = ("wss://generativelanguage.googleapis.com/ws/"
            "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent")
PRAZO = 20.0
ESPERA_FINAL = 5.0

_LOCK = threading.RLock()
_atual = None


def _mensagem(sock):
    """Próxima mensagem do provedor como dict; erro se a ligação fechar."""
    cru = sock.receber()
    if cru is None:
        raise ws.ErroWs(sock.motivo_fechamento or "a ligação fechou")
    if isinstance(cru, bytes):
        cru = cru.decode("utf-8", "replace")
    dados = json.loads(cru)
    if dados.get("error"):
        raise ws.ErroWs(str(dados["error"].get("message") or dados["error"]))
    return dados


class _Ditado:
    def __init__(self, sock):
        self.ws = sock
        self.final, self.parcial, self.erro = "", "", ""
        self.ultimo = time.time()
        self.fechado = False

    def texto(self):
        return " ".join(p for p in (self.final, self.parcial.strip()) if p)

    def ler(self):
        try:
            while not self.fechado:
                conteudo = _mensagem(self.ws).get("serverContent") or {}
                parcial = (conteudo.get("interimInputTranscription") or {}).get("text")
                final = (conteudo.get("inputTranscription") or {}).get("text")
                with _LOCK:
                    if final:
                        # no modo smart o "final" já vem com a sessão inteira: substitui
                        self.final = final.strip()
                        self.parcial = ""
                    if parcial:
                        self.parcial = parcial
                    if final or parcial:
                        self.ultimo = time.time()
        except (OSError, ValueError, ws.ErroWs) as erro:
            if not self.fechado:
                self.erro = str(erro)


def iniciar(pasta_dados):
    return voz_chaves.tentar(pasta_dados, lambda: _iniciar(pasta_dados))


def _iniciar(pasta_dados):
    global _atual
    chave = voz_config.chave(pasta_dados)
    if not chave:
        raise ValueError("sem chave: salve a chave do Gemini em Configurações > Voz")
    _descartar()
    try:
        sock = ws.Socket(ENDERECO, [("x-goog-api-key", chave)], prazo=PRAZO)
        sock.enviar_json({"setup": {
            "model": MODELO,
            "generationConfig": {"responseModalities": ["TEXT"]},
            "inputAudioTranscription": {"mode": "smart"}}})
        while "setupComplete" not in _mensagem(sock):
            pass
    except (OSError, ValueError, ws.ErroWs) as erro:
        raise ValueError("ditado: %s" % erro)
    sock.prazo(600.0)
    ditado = _Ditado(sock)
    with _LOCK:
        _atual = ditado
    threading.Thread(target=ditado.ler, name="atenas-ditado", daemon=True).start()
    return {"ok": True}


def _ativo():
    with _LOCK:
        if _atual is None:
            raise ValueError("o ditado não está ligado")
        return _atual


def enviar_audio(audio):
    ditado = _ativo()
    try:
        base64.b64decode(audio or "", validate=True)
        ditado.ws.enviar_json({"realtimeInput": {"audio": {
            "data": audio, "mimeType": "audio/pcm;rate=16000"}}})
    except (OSError, ValueError, TypeError) as erro:
        raise ValueError("ditado: %s" % erro)
    return {"ok": True}


def estado():
    with _LOCK:
        if _atual is None:
            return {"texto": "", "erro": "o ditado não está ligado"}
        return {"texto": _atual.texto(), "erro": _atual.erro}


def parar():
    """Avisa o fim do áudio, espera o texto final assentar e fecha."""
    ditado = _ativo()
    try:
        ditado.ws.enviar_json({"realtimeInput": {"audioStreamEnd": True}})
        inicio = time.time()
        while time.time() - inicio < ESPERA_FINAL and not ditado.erro:
            quieto = time.time() - max(ditado.ultimo, inicio)
            if quieto > (1.0 if not ditado.parcial else 2.5):
                break
            time.sleep(0.1)
    except OSError as erro:
        logger.warning("ditado: %s", erro)
    saida = {"texto": ditado.texto(), "erro": ditado.erro}
    _descartar()
    return saida


def _descartar():
    global _atual
    with _LOCK:
        ditado, _atual = _atual, None
    if ditado is not None:
        ditado.fechado = True
        ditado.ws.fechar()
