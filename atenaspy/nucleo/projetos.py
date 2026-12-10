"""Projetos = subpastas de workspace/, criadas pelo Workspace.

O UruChat tem cadastro de projetos; no Atenas o projeto é a pasta. Assim a
aba Agentes oferece exatamente a mesma opção (vincular projetos) sem inventar
um cadastro paralelo.
"""

import os

from atenaspy.nucleo import caminhos

IGNORAR = {"__pycache__", ".git"}


def listar():
    raiz = caminhos.workspace()
    if not os.path.isdir(raiz):
        return []
    return sorted(
        nome for nome in os.listdir(raiz)
        if os.path.isdir(os.path.join(raiz, nome)) and nome not in IGNORAR
    )


def existe(nome):
    return str(nome) in listar()
