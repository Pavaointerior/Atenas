"""Sobe o servidor local do Atenas.

Há uma única entrada (main.py), que decide entre Termux/desktop e APK.
"""

from atenaspy.nucleo import caminhos
from atenaspy.nucleo.seguranca import ler_ou_criar_token
from atenaspy.rotas.estatico import criar_servidor

PORTA_PADRAO = 5002
HOST = "127.0.0.1"


def subir(porta=PORTA_PADRAO, host=HOST):
    """Sobe o servidor e devolve (servidor, url_com_token)."""
    mapa = caminhos.garantir()
    token = ler_ou_criar_token(mapa["dados"] + "/token")
    servidor = criar_servidor(host, porta, mapa["www"], token)
    real = servidor.server_address[1]
    return servidor, "http://%s:%d/?t=%s" % (host, real, token)
