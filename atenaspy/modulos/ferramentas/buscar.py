"""Ferramenta buscar: procura um texto nos arquivos de uma pasta."""

import os

from atenaspy.modulos.ferramentas import _acesso, _varredura

NOME = "buscar"
CATEGORIA = "Arquivos: leitura"
DESCRICAO = ("Procura um texto (sem diferenciar maiúsculas) nos arquivos de texto de uma pasta "
             "e suas subpastas. Devolve caminho, linha e trecho de cada ocorrência (até 100).")
PARAMETROS = {"type": "object", "properties": {
    "texto": {"type": "string"},
    "dir": {"type": "string", "description": "pasta relativa à raiz; vazio = raiz"}},
    "required": ["texto"]}
PARALELA = True
RISCO = "leitura"
LIMITE = 100
TAMANHO_MAX = 1024 * 1024


def executar(args, ctx):
    from atenaspy.nucleo import caminhos
    procurado = str(args.get("texto") or "").lower()
    if not procurado:
        raise ValueError("campo 'texto' obrigatorio")
    pedido = str(args.get("dir") or "")
    _acesso.exigir(pedido, ctx.get("projetos"))
    base = caminhos.resolver(pedido) if pedido else caminhos.raiz()
    if not os.path.isdir(base):
        raise ValueError("nao e uma pasta: " + pedido)
    achados = []
    for pasta, subpastas, nomes in os.walk(base):
        subpastas[:] = sorted(n for n in subpastas if n not in _varredura.IGNORAR)
        for nome in sorted(nomes):
            arquivo = os.path.join(pasta, nome)
            try:
                if os.path.getsize(arquivo) > TAMANHO_MAX:
                    continue
                with open(arquivo, "rb") as aberto:
                    conteudo = aberto.read().decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for numero, linha in enumerate(conteudo.split("\n"), 1):
                if procurado in linha.lower():
                    achados.append({"caminho": caminhos.relativo(arquivo), "linha": numero,
                                    "trecho": linha.strip()[:200]})
                    if len(achados) >= LIMITE:
                        return {"achados": achados, "cortado": True}
    return {"achados": achados, "cortado": False}
