"""Projetos do agente.

Dois tipos:

1. cada subpasta de `workspace/` é um projeto comum;
2. `workspace/Atenas/` são **atalhos** (symlinks) para o código real do app:
   `atenaspy/`, `www/`, `tests/`, `main.py`... Editar por ali altera o app de
   verdade — não é cópia, é o mesmo arquivo. É assim que o agente trabalha
   no próprio servidor sem duplicar código.
"""

import logging
import os

from atenaspy.nucleo import caminhos

IGNORAR = {"__pycache__", ".git"}
NOME_APP = "Atenas"
ALVOS = ("atenaspy", "www", "tests", "tools", "main.py", "buildozer.spec", "LEIA-ME.md")


def preparar_atalhos():
    """Cria workspace/Atenas/ com atalhos para o código real (idempotente)."""
    pasta = os.path.join(caminhos.workspace(), NOME_APP)
    os.makedirs(pasta, exist_ok=True)
    criados = []
    for alvo in ALVOS:
        origem = os.path.join(caminhos.raiz(), alvo)
        destino = os.path.join(pasta, alvo)
        if not os.path.exists(origem) or os.path.lexists(destino):
            continue
        try:
            os.symlink(os.path.relpath(origem, pasta), destino)
            criados.append(alvo)
        except OSError as erro:
            logging.warning("atalho de %s falhou: %s", alvo, erro)
    if criados:
        logging.info("workspace/%s: atalhos criados %s", NOME_APP, ", ".join(criados))
    return criados


def listar():
    """Projetos disponíveis: subpastas de workspace/ (atalhos já preparados)."""
    preparar_atalhos()
    raiz = caminhos.workspace()
    if not os.path.isdir(raiz):
        return []
    return sorted(
        nome for nome in os.listdir(raiz)
        if os.path.isdir(os.path.join(raiz, nome)) and nome not in IGNORAR
    )


def existe(nome):
    return str(nome) in listar()
