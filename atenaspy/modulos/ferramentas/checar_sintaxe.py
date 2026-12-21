"""Ferramenta checar_sintaxe: confere se um .py ou .json está válido."""

import json
import os

from atenaspy.modulos.ferramentas import _acesso

NOME = "checar_sintaxe"
CATEGORIA = "Código"
DESCRICAO = "Confere se um arquivo .py ou .json tem sintaxe válida e diz a linha do erro."
PARAMETROS = {"type": "object", "properties": {"caminho": {"type": "string"}},
              "required": ["caminho"]}
PARALELA = True
RISCO = "leitura"


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    alvo = str(args.get("caminho") or "")
    _acesso.exigir(alvo, ctx.get("projetos"))
    lido = arquivos.ler({"caminho": [alvo]})
    caminho, texto = lido["caminho"], lido["conteudo"]
    extensao = os.path.splitext(caminho)[1].lower()
    if extensao == ".py":
        try:
            compile(texto, os.path.basename(caminho), "exec")
        except SyntaxError as erro:
            return {"caminho": caminho, "ok": False, "erro": "linha %s: %s" % (erro.lineno, erro.msg)}
    elif extensao == ".json":
        try:
            json.loads(texto)
        except ValueError as erro:
            return {"caminho": caminho, "ok": False, "erro": str(erro)}
    else:
        raise ValueError("so confere .py e .json por enquanto")
    return {"caminho": caminho, "ok": True}
