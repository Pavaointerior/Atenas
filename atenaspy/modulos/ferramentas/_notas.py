"""Onde ficam as notas de cada agente: dentro da casa dele."""

import os

LIMITE = 20000


def caminho(ctx):
    casa = ctx.get("casa")
    if not casa:
        raise ValueError("notas indisponiveis: agente nao identificado")
    return os.path.join(str(casa), "notas.md")
