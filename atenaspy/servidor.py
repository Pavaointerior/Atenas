"""Sobe o servidor local do Atenas. Compartilhado pelas duas entradas.

main.py roda isto no Termux/desktop; android_main.py, dentro do APK.
"""

import os

from atenaspy.nucleo.seguranca import ler_ou_criar_token
from atenaspy.rotas.estatico import criar_servidor

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WWW = os.path.join(AQUI, "www")
DADOS = os.path.join(AQUI, "dados")
PORTA_PADRAO = 5002
HOST = "127.0.0.1"


def subir(porta=PORTA_PADRAO, host=HOST):
    """Sobe o servidor e devolve (servidor, url_com_token)."""
    token = ler_ou_criar_token(os.path.join(DADOS, "token"))
    servidor = criar_servidor(host, porta, WWW, token)
    real = servidor.server_address[1]
    return servidor, "http://%s:%d/?t=%s" % (host, real, token)
