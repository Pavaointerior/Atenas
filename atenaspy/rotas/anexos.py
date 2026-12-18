"""Anexos do chat: recebe o arquivo cru, guarda em anexos/ e serve a miniatura.

O arquivo sobe sem base64 e sem JSON (o corpo do POST são os bytes do arquivo)
e fica em anexos/AAAA-MM-DD/HHMMSS-nome, pasta que todos os agentes enxergam.
"""

import os
import re
import time

from atenaspy.nucleo import caminhos
from atenaspy.nucleo.anexos_agente import PASTA, em_anexos

LIMITE_ANEXO = 12 * 1024 * 1024
IMAGENS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
           ".webp": "image/webp", ".gif": "image/gif"}


def _texto(consulta, chave):
    valores = consulta.get(chave) or [""]
    return valores[0] if isinstance(valores, list) else str(valores)


def _gravar(alvo, bruto):
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    temporario = alvo + ".atenas-tmp"
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "wb") as arquivo:
        arquivo.write(bruto)
    os.replace(temporario, alvo)


def salvar(consulta, bruto):
    """Grava o anexo e devolve o caminho. Nunca sobrescreve nem faz cópia extra."""
    nome = os.path.basename(_texto(consulta, "nome").replace("\\", "/"))
    nome = re.sub(r"[^\w.\- ]", "_", nome).strip(" .")[-120:] or "anexo"
    if not bruto:
        raise ValueError("arquivo vazio")
    if len(bruto) > LIMITE_ANEXO:
        raise ValueError("arquivo grande demais (máx. 12 MB)")
    agora = time.localtime()
    pasta = PASTA + "/" + time.strftime("%Y-%m-%d", agora)
    hora = time.strftime("%H%M%S", agora)
    alvo = caminhos.resolver("{}/{}-{}".format(pasta, hora, nome))
    contador = 1
    while os.path.exists(alvo):
        contador += 1
        alvo = caminhos.resolver("{}/{}-{}-{}".format(pasta, hora, contador, nome))
    _gravar(alvo, bruto)
    return {"caminho": caminhos.relativo(alvo), "tamanho": len(bruto)}


def ver(consulta):
    """Devolve (codigo, bytes, tipo) de uma imagem de anexos/ — a miniatura do histórico."""
    pedido = _texto(consulta, "caminho")
    alvo = caminhos.resolver(pedido)
    if not em_anexos(caminhos.relativo(alvo)):
        raise ValueError("so a pasta anexos/ pode ser vista aqui")
    tipo = IMAGENS.get(os.path.splitext(alvo)[1].lower())
    if not tipo:
        raise ValueError("so imagens")
    if not os.path.isfile(alvo):
        raise FileNotFoundError("nao existe: " + pedido)
    with open(alvo, "rb") as arquivo:
        return 200, arquivo.read(), tipo
