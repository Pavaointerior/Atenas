"""Amostra de voz: o próprio modelo do live fala uma frase com a voz pedida.

Cada amostra fica em `dados/amostras/` e só gasta um pedido na primeira vez.
"""

import base64
import os
import socket
import time

from atenaspy.nucleo import voz, voz_chaves, voz_config, ws

# o gemini-live-duplex-1 não aceita texto: a amostra usa sempre este
MODELO = "gemini-live-1"
INSTRUCAO = "Repita exatamente a frase que receber, sem acrescentar nada."
FRASE = "Olá! Esta é a minha voz. Que bom falar com você."
PRAZO_TOTAL = 25.0


def _gerar(pasta_dados, ajustes):
    sessao = voz.abrir(pasta_dados, INSTRUCAO, ajustes=ajustes)
    audio = bytearray()
    try:
        sessao.texto(FRASE)
        limite = time.time() + PRAZO_TOTAL
        while time.time() < limite:
            try:
                evento = sessao.receber()
            except socket.timeout:
                break
            if evento is None:
                break
            tipo = evento.get("tipo")
            if tipo == "erro":
                raise ValueError(evento.get("texto") or "erro do provedor")
            if tipo == "audio":
                audio.extend(evento.get("dados") or b"")
                sessao.ws.prazo(3.0)  # depois que começou, silêncio é o fim
            elif tipo in ("turno", "fim") and audio:
                break
        if not audio:
            raise ValueError(sessao.ws.motivo_fechamento or "o Gemini não mandou áudio")
        sessao.completar()
    finally:
        sessao.fechar()
    return bytes(audio)


def amostra(pasta_dados, nome, idioma=""):
    tipos = {t["nome"]: t for t in voz_config.catalogo()}
    tipo = tipos.get(voz_config.ler(pasta_dados)["tipo"]) or {}
    if nome not in tipo.get("vozes", []):
        raise ValueError("voz desconhecida: " + str(nome))
    idioma = "".join(c for c in str(idioma or "pt-BR") if c.isalnum() or c == "-")[:12]
    caminho = os.path.join(pasta_dados, "amostras", "%s_%s.pcm" % (nome, idioma))
    try:
        with open(caminho, "rb") as arquivo:
            audio = arquivo.read()
    except OSError:
        try:
            ajustes = {"voz": nome, "idioma": idioma, "modelo": MODELO}
            audio = voz_chaves.tentar(pasta_dados, lambda: _gerar(pasta_dados, ajustes))
        except (OSError, ws.ErroWs) as erro:
            raise ValueError("amostra: %s" % erro)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho + ".tmp", "wb") as arquivo:
            arquivo.write(audio)
        os.replace(caminho + ".tmp", caminho)
    return {"audio": base64.b64encode(audio).decode("ascii")}
