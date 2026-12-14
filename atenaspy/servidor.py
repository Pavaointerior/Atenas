"""Sobe o servidor local do Atenas.

Há uma única entrada (main.py), que decide entre Termux/desktop e APK.

No APK o servidor sobe sob demanda: a tela `_boot.html` (asset do APK) tem o
botão "Subir servidor", que chama `/api/subir` e só então o HTTP local entra
no ar. `guardar`/`esta_no_ar`/`url_atual` são o estado desse servidor único.
"""

from atenaspy.nucleo import caminhos
from atenaspy.nucleo.seguranca import ler_ou_criar_token
from atenaspy.rotas.estatico import criar_servidor

PORTA_PADRAO = 5002
HOST = "127.0.0.1"

_ESTADO = {"servidor": None, "url": None}


def subir(porta=PORTA_PADRAO, host=HOST):
    """Sobe o servidor e devolve (servidor, url_com_token)."""
    mapa = caminhos.garantir()
    token = ler_ou_criar_token(mapa["dados"] + "/token")
    servidor = criar_servidor(host, porta, mapa["www"], token)
    real = servidor.server_address[1]
    return servidor, f"http://{host}:{real}/?t={token}"


def guardar(servidor, url):
    """Registra o servidor que subiu, para o botão não subir outro."""
    _ESTADO["servidor"] = servidor
    _ESTADO["url"] = url


def esta_no_ar():
    return _ESTADO["servidor"] is not None


def url_atual():
    return _ESTADO["url"]
