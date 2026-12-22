"""Sessão do modo live: uma ligação de voz aberta enquanto o botão estiver ligado.

Fluxo (tudo em HTTP local, porque a tela do Atenas fala por fetch):

    POST /api/voz/live/iniciar   → abre o socket e manda interaction.create
    POST /api/voz/live/audio     → recebe um pedaço de PCM 16 kHz em base64
    GET  /api/voz/live/estado    → devolve o áudio que chegou (PCM 24 kHz em
                                   base64) e as transcrições, e esvazia o buffer
    POST /api/voz/live/parar     → encerra a ligação

A leitura do socket roda numa thread: o que o provedor manda fica no buffer
até a tela puxar. Uma sessão por vez.
"""

import base64
import json
import logging
import threading
import time

from atenaspy.nucleo import voz

logger = logging.getLogger(__name__)

_LOCK = threading.RLock()
_G = {"sessao": None, "parar": None, "thread": None, "audio": bytearray(),
      "texto": "", "erro": "", "eventos": 0, "inicio": 0.0,
      "ultimo": 0.0, "pedacos": 0}


def _limpar():
    with _LOCK:
        _G.update({"sessao": None, "parar": None, "thread": None,
                   "audio": bytearray(), "texto": "", "erro": "",
                   "eventos": 0, "inicio": 0.0, "ultimo": 0.0, "pedacos": 0})


def _ler(sessao, parar):
    """Lê o socket até fechar ou até alguém pedir para parar."""
    while not parar.is_set():
        try:
            evento = sessao.receber()
        except Exception as erro:  # noqa: BLE001 - a falha vira aviso na tela
            with _LOCK:
                _G["erro"] = str(erro)
            break
        if evento is None:
            with _LOCK:
                if not _G["erro"]:
                    _G["erro"] = "a ligação fechou"
            break
        tipo = evento.get("tipo")
        with _LOCK:
            _G["eventos"] += 1
            _G["ultimo"] = time.time()
            if tipo == "audio":
                _G["audio"].extend(evento.get("dados") or b"")
            elif tipo in ("transcricao", "fala"):
                _G["texto"] += evento.get("texto") or ""
            elif tipo == "erro":
                _G["erro"] = evento.get("texto") or "erro do provedor"
        if tipo == "fim":
            break
    _limpar_sessao(sessao)


def _limpar_sessao(sessao):
    with _LOCK:
        if _G["sessao"] is sessao:
            _G["sessao"] = None
            _G["parar"] = None
            _G["thread"] = None


def estado():
    with _LOCK:
        audio = bytes(_G["audio"])
        _G["audio"] = bytearray()
        return {"ativo": _G["sessao"] is not None,
                "audio": base64.b64encode(audio).decode("ascii") if audio else "",
                "texto": _G["texto"], "erro": _G["erro"],
                "eventos": _G["eventos"], "pedacos": _G["pedacos"],
                "segundos": round(time.time() - _G["inicio"], 1) if _G["inicio"] else 0}


def iniciar(pasta_dados, instrucoes=""):
    with _LOCK:
        if _G["sessao"] is not None:
            raise ValueError("a ligação já está aberta")
    sessao = voz.abrir(pasta_dados, instrucoes or "Você é o Atenas. Responda curto, em português do Brasil.")
    parar = threading.Event()
    with _LOCK:
        _G.update({"sessao": sessao, "parar": parar, "audio": bytearray(),
                   "texto": "", "erro": "", "eventos": 0, "pedacos": 0,
                   "inicio": time.time(), "ultimo": time.time()})
        linha = threading.Thread(target=_ler, args=(sessao, parar),
                                 name="atenas-voz-live", daemon=True)
        _G["thread"] = linha
    linha.start()
    return {"ok": True}


def enviar_audio(pcm):
    with _LOCK:
        sessao = _G["sessao"]
    if sessao is None:
        raise ValueError("a ligação não está aberta")
    sessao.enviar_audio(pcm)
    with _LOCK:
        _G["pedacos"] += 1
    return {"ok": True, "bytes": len(pcm)}


def enviar_audio_b64(texto):
    try:
        pcm = base64.b64decode(texto or "")
    except (ValueError, TypeError):
        raise ValueError("áudio em base64 inválido")
    if not pcm:
        raise ValueError("áudio vazio")
    return enviar_audio(pcm)


def parar():
    with _LOCK:
        sessao = _G["sessao"]
        evento = _G["parar"]
    if evento is not None:
        evento.set()
    if sessao is not None:
        sessao.completar()
        time.sleep(0.2)
        sessao.fechar()
    _limpar()
    return {"ok": True}
