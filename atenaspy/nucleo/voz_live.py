"""Sessão do modo live: uma ligação de voz aberta enquanto o botão estiver ligado.

    POST /api/voz/live/iniciar   → abre o socket e manda interaction.create
    POST /api/voz/live/audio     → recebe um pedaço de PCM 16 kHz em base64
    GET  /api/voz/live/estado    → devolve o áudio que chegou e esvazia o buffer
    POST /api/voz/live/parar     → encerra a ligação

A leitura do socket roda numa thread e cada ferramenta em outra, para o áudio
não parar. O agente, as regras e o histórico ficam em `voz_agente`.
"""

import base64
import logging
import threading
import time

from atenaspy.nucleo import voz, voz_agente, voz_chaves, voz_por_agente

logger = logging.getLogger(__name__)

# silêncio longo é normal numa conversa: o prazo da abertura não serve aqui
PRAZO_CONVERSA = 600.0
_LOCK = threading.RLock()
_G = {}


def _limpar():
    with _LOCK:
        _G.update({"sessao": None, "parar": None, "ponte": None, "audio": bytearray(),
                   "erro": "", "ferramenta": "", "cortes": 0, "inicio": 0.0})


_limpar()


def _abrir(ponte):
    sessao = voz.abrir(ponte.pasta, ponte.instrucoes(), ferramentas=ponte.ferramentas(),
                       ajustes=voz_por_agente.ajustes(ponte))
    sessao.ws.prazo(PRAZO_CONVERSA)
    return sessao


def _chamar(sessao, ponte, evento):
    nome, ident = evento.get("nome") or "", evento.get("id") or ""
    with _LOCK:
        _G["ferramenta"] = nome
    try:
        saida, falhou = ponte.executar(nome, evento.get("argumentos") or "", ident)
    except Exception as erro:  # noqa: BLE001 - o modelo precisa de uma resposta
        logger.exception("voz: falha na ferramenta %s", nome)
        saida, falhou = {"erro": str(erro)}, True
    with _LOCK:
        _G["ferramenta"] = ""
    try:
        sessao.resultado(ident, nome, saida, falhou)
    except (OSError, voz.ws.ErroWs) as erro:
        logger.warning("voz: nao entreguei o resultado: %s", erro)


def _ler(sessao, parar):
    """Lê o socket até fechar ou até alguém pedir para parar."""
    ponte = _G["ponte"]
    erro, trocas = "", 0
    while not parar.is_set():
        try:
            evento = sessao.receber()
            if evento is None:
                evento = {"tipo": "erro",
                          "texto": sessao.ws.motivo_fechamento or "a ligação fechou"}
            tipo = evento.get("tipo")
            if tipo == "erro" and voz_chaves.vale_trocar(
                    ponte.pasta, evento.get("texto"), sessao.chave, trocas):
                trocas += 1
                tipo = "reconectar"  # cota: reabre com a próxima chave
            if tipo == "reconectar":
                # o provedor vai derrubar: abre outra levando a conversa junto
                ponte.fechar_fala()
                nova = _abrir(ponte)
                with _LOCK:
                    if parar.is_set():
                        nova.fechar()
                        break
                    _G["sessao"] = nova
                sessao.fechar()
                sessao = nova
                continue
        except Exception as falha:  # noqa: BLE001 - a falha vira aviso na tela
            erro = str(falha)
            break
        if tipo == "audio":
            trocas = 0
            with _LOCK:
                _G["audio"].extend(evento.get("dados") or b"")
        elif tipo == "transcricao":
            ponte.ouvir(evento.get("de") or "assistant", evento.get("texto") or "")
        elif tipo == "interrompido":
            with _LOCK:
                _G["audio"] = bytearray()
                _G["cortes"] += 1
        elif tipo == "chamada":
            threading.Thread(target=_chamar, args=(sessao, ponte, evento),
                             name="atenas-voz-ferramenta", daemon=True).start()
        elif tipo == "erro":
            erro = evento.get("texto") or "erro do provedor"
            break
        elif tipo == "fim":
            break
    ponte.fechar_fala()
    with _LOCK:
        if not parar.is_set() and _G["sessao"] is sessao:
            _G["sessao"] = None
            _G["erro"] = erro or "a ligação encerrou"
    sessao.fechar()


def estado():
    with _LOCK:
        audio = bytes(_G["audio"])
        _G["audio"] = bytearray()
        return {"ativo": _G["sessao"] is not None,
                "audio": base64.b64encode(audio).decode("ascii") if audio else "",
                "erro": _G["erro"], "ferramenta": _G["ferramenta"],
                "cortes": _G["cortes"],
                "falas": _G["ponte"].falas() if _G["ponte"] else []}


def iniciar(pasta_dados, ident_sessao="", agente_id=""):
    with _LOCK:
        if _G["sessao"] is not None:
            parar()  # ligação esquecida aberta (tela recarregada)
        _limpar()
        ponte = voz_agente.Ponte(pasta_dados, ident_sessao, agente_id)
        sessao = _abrir(ponte)
        fim = threading.Event()
        _G.update({"sessao": sessao, "parar": fim, "ponte": ponte, "inicio": time.time()})
        threading.Thread(target=_ler, args=(sessao, fim),
                         name="atenas-voz-live", daemon=True).start()
    return {"ok": True, "ferramentas": len(ponte.modulos)}


def sessao_aberta():
    with _LOCK:
        return _G["sessao"]


def enviar_audio_b64(texto):
    try:
        pcm = base64.b64decode(texto or "")
    except (ValueError, TypeError):
        raise ValueError("áudio em base64 inválido")
    if not pcm:
        raise ValueError("áudio vazio")
    with _LOCK:
        sessao = _G["sessao"]
    if sessao is None:
        raise ValueError("a ligação não está aberta")
    sessao.enviar_audio(pcm)
    return {"ok": True, "bytes": len(pcm)}


def parar():
    with _LOCK:
        sessao, evento, ponte = _G["sessao"], _G["parar"], _G["ponte"]
        _G["sessao"] = None
    if evento is not None:
        evento.set()
    if sessao is not None:
        sessao.completar()
        time.sleep(0.2)
        sessao.fechar()
    if ponte is not None:
        ponte.fechar_fala()
    _limpar()
    return {"ok": True}
