"""Rotas mínimas de edição: listar uma pasta, ler e gravar um arquivo.

É só isto. Nenhuma ferramenta, nenhum comando, nenhuma execução de código.
"""

import os

from atenaspy.nucleo import caminhos

LIMITE_LEITURA = 512 * 1024
LIMITE_GRAVACAO = 1024 * 1024
IGNORAR = {".git", "__pycache__", ".buildozer", "bin"}


def _texto(consulta, chave):
    valores = consulta.get(chave) or [""]
    return valores[0] if isinstance(valores, list) else str(valores)


def listar(consulta):
    pedido = _texto(consulta, "dir")
    pasta = caminhos.resolver(pedido) if pedido else caminhos.raiz()
    if not os.path.isdir(pasta):
        raise FileNotFoundError("nao e uma pasta: " + pedido)
    itens = []
    for nome in sorted(os.listdir(pasta), key=str.lower):
        if nome in IGNORAR or nome.endswith(".pyc"):
            continue
        caminho = os.path.join(pasta, nome)
        eh_pasta = os.path.isdir(caminho)
        itens.append({
            "nome": nome,
            "caminho": caminhos.relativo(caminho),
            "pasta": eh_pasta,
            "tamanho": 0 if eh_pasta else os.path.getsize(caminho),
        })
    return {"dir": caminhos.relativo(pasta), "itens": itens}


def ler(consulta):
    pedido = _texto(consulta, "caminho")
    alvo = caminhos.resolver(pedido)
    if os.path.isdir(alvo):
        raise IsADirectoryError("e uma pasta: " + pedido)
    tamanho = os.path.getsize(alvo)
    if tamanho > LIMITE_LEITURA:
        raise ValueError("arquivo grande demais para editar (%d bytes)" % tamanho)
    with open(alvo, "rb") as arquivo:
        bruto = arquivo.read()
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("arquivo binario: " + pedido)
    return {"caminho": caminhos.relativo(alvo), "conteudo": texto, "tamanho": tamanho}


def gravar(consulta, corpo):
    pedido = corpo.get("caminho") or ""
    conteudo = corpo.get("conteudo")
    if not isinstance(conteudo, str):
        raise ValueError("campo 'conteudo' deve ser texto")
    bruto = conteudo.encode("utf-8")
    if len(bruto) > LIMITE_GRAVACAO:
        raise ValueError("conteudo grande demais (%d bytes)" % len(bruto))
    alvo = caminhos.resolver(pedido)
    if os.path.isdir(alvo):
        raise IsADirectoryError("e uma pasta: " + pedido)
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    # grava em temporário e troca: nunca deixa o arquivo pela metade
    temporario = alvo + ".atenas-tmp"
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "wb") as arquivo:
        arquivo.write(bruto)
    os.replace(temporario, alvo)
    return {"caminho": caminhos.relativo(alvo), "tamanho": len(bruto)}
