"""Ferramenta arvore: estrutura de pastas e arquivos em uma chamada só."""

import os

from atenaspy.modulos.ferramentas import _acesso, _varredura

NOME = "arvore"
CATEGORIA = "Arquivos: leitura"
DESCRICAO = ("Mostra a estrutura de uma pasta (subpastas e arquivos com tamanho em bytes) "
             "em uma chamada só, até a profundidade pedida (padrão 2, máximo 4).")
PARAMETROS = {"type": "object", "properties": {
    "dir": {"type": "string", "description": "pasta relativa à raiz; vazio = raiz"},
    "profundidade": {"type": "integer"}},
    "required": []}
PARALELA = True
RISCO = "leitura"
LIMITE = 300


def executar(args, ctx):
    from atenaspy.nucleo import caminhos
    pedido = str(args.get("dir") or "")
    _acesso.exigir(pedido, ctx.get("projetos"))
    base = caminhos.resolver(pedido) if pedido else caminhos.raiz()
    if not os.path.isdir(base):
        raise ValueError("nao e uma pasta: " + pedido)
    maxima = min(4, max(1, int(args.get("profundidade") or 2)))
    linhas = []

    def descer(pasta, nivel):
        try:
            nomes = sorted(os.listdir(pasta), key=str.lower)
        except OSError:
            return
        for nome in nomes:
            if nome in _varredura.IGNORAR:
                continue
            if len(linhas) >= LIMITE:
                return
            caminho = os.path.join(pasta, nome)
            if os.path.isdir(caminho):
                linhas.append("  " * nivel + nome + "/")
                if nivel + 1 < maxima:
                    descer(caminho, nivel + 1)
            else:
                linhas.append("  " * nivel + "%s (%d)" % (nome, os.path.getsize(caminho)))

    descer(base, 0)
    return {"dir": caminhos.relativo(base), "arvore": "\n".join(linhas),
            "cortado": len(linhas) >= LIMITE}
