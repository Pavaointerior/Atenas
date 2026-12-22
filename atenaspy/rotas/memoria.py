"""Rotas da tela Memória: ver, corrigir e apagar os arquivos da memória.

    GET  /api/memoria          lista os arquivos com o texto de cada um
    POST /api/memoria/salvar   {arquivo, texto}; texto vazio apaga o arquivo

`termos` é a lista de palavras do cutucão (um termo por linha).
"""

import os

from atenaspy.nucleo import memoria

TERMOS = "termos"


def _alvo(nome):
    if nome == TERMOS:
        return os.path.join(memoria.pasta(), "termos.txt")
    return memoria._caminho(nome)[1]


def listar(consulta):
    nomes = list(memoria.FIXOS)
    for grupo in memoria.GRUPOS:
        pasta = os.path.join(memoria.pasta(), grupo)
        if os.path.isdir(pasta):
            nomes += sorted(grupo + "/" + item[:-3] for item in os.listdir(pasta)
                            if item.endswith(".md"))
    arquivos = []
    for nome in nomes:
        try:
            arquivos.append({"nome": nome, "texto": memoria.ler(nome)})
        except ValueError:
            continue
    arquivos.append({"nome": TERMOS, "texto": "\n".join(memoria.termos()) + "\n"})
    return {"arquivos": arquivos}


def salvar(consulta, corpo):
    nome = str(corpo.get("arquivo") or "")
    texto = str(corpo.get("texto") or "").strip()
    alvo = _alvo(nome)
    with memoria._TRAVA:
        if texto:
            memoria._salvar(alvo, texto + "\n")
        elif os.path.isfile(alvo):
            os.remove(alvo)
    return {"ok": True}
