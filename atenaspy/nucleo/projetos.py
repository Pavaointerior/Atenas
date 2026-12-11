"""Projetos do agente.

Não há cópia nem atalho: o projeto `raiz` é o próprio app — o mesmo
`atenaspy/`, `www/`, `tests/` que o servidor executa. As demais opções são as
subpastas de `workspace/`, criadas pelo usuário.
"""

import os

from atenaspy.nucleo import caminhos

IGNORAR = {"__pycache__", ".git"}
NOME_RAIZ = "raiz"


def limpar_atalhos_antigos():
    """Remove workspace/Atenas se ele só contiver atalhos (formato abandonado)."""
    pasta = os.path.join(caminhos.workspace(), "Atenas")
    if not os.path.isdir(pasta) or os.path.islink(pasta):
        return False
    itens = os.listdir(pasta)
    if itens and not all(os.path.islink(os.path.join(pasta, item)) for item in itens):
        return False
    for item in itens:
        try:
            os.unlink(os.path.join(pasta, item))
        except OSError:
            return False
    try:
        os.rmdir(pasta)
    except OSError:
        return False
    return True


def listar():
    """`raiz` (o app inteiro) + subpastas de workspace/."""
    itens = [NOME_RAIZ]
    base = caminhos.workspace()
    if os.path.isdir(base):
        itens += sorted(
            nome for nome in os.listdir(base)
            if os.path.isdir(os.path.join(base, nome)) and nome not in IGNORAR
        )
    return itens


def existe(nome):
    return str(nome) in listar()
