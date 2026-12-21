"""Ferramenta ler_notas: lê as notas do próprio agente."""

import os

from atenaspy.modulos.ferramentas import _notas

NOME = "ler_notas"
CATEGORIA = "Anotações"
DESCRICAO = "Lê as notas que você mesmo guardou com `anotar` em conversas anteriores."
PARAMETROS = {"type": "object", "properties": {}, "required": []}
PARALELA = True
RISCO = "leitura"


def executar(args, ctx):
    alvo = _notas.caminho(ctx)
    if not os.path.exists(alvo):
        return {"notas": ""}
    with open(alvo, encoding="utf-8") as arquivo:
        return {"notas": arquivo.read()}
