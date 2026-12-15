"""Diretórios do Atenas em cada ambiente.

No Termux/desktop a raiz é a pasta do projeto. Dentro do APK o código é
copiado para o diretório privado do app (`filesDir`), que é gravável — é por
isso que a edição feita na interface sobrevive entre umaberturas do app.
"""

import os

# <raiz>/atenaspy/nucleo/caminhos.py
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Nada aqui dentro pode ser lido ou gravado pela interface.
# Segredos do app: a aba raiz mostra estes arquivos, mas ninguém os abre
# nem os regrava pela interface ou pelas ferramentas.
PROTEGIDOS = (("dados", "token"), ("dados", "segredos.json"))


class CaminhoInvalido(Exception):
    """Caminho fora da raiz do app ou em área protegida."""


def raiz():
    return RAIZ


def sub(nome):
    return os.path.join(RAIZ, nome)


def www():
    return sub("www")


def dados():
    return sub("dados")


def workspace():
    return sub("workspace")


def backups():
    return sub("dados/backups")


def garantir():
    """Cria www/, dados/ e workspace/ e devolve o mapa de caminhos."""
    mapa = {"raiz": RAIZ, "www": www(), "dados": dados(),
            "workspace": workspace(), "backups": backups()}
    for caminho in mapa.values():
        os.makedirs(caminho, exist_ok=True)
    return mapa


def relativo(alvo):
    """Caminho relativo à raiz, sempre com '/' (vazio quando é a própria raiz)."""
    rel = os.path.relpath(alvo, RAIZ)
    return "" if rel == "." else rel.replace(os.sep, "/")


def resolver(pedido):
    """Caminho absoluto dentro da raiz, ou CaminhoInvalido."""
    bruto = (pedido or "").strip()
    if not bruto:
        raise CaminhoInvalido("caminho vazio")
    if bruto.startswith(("/", "\\")):
        raise CaminhoInvalido("caminho absoluto: " + pedido)
    texto = bruto.replace("\\", "/").lstrip("/")
    if "\x00" in texto:
        raise CaminhoInvalido("caminho invalido")
    base = os.path.realpath(RAIZ)
    alvo = os.path.realpath(os.path.join(base, texto))
    if alvo != base and not alvo.startswith(base + os.sep):
        raise CaminhoInvalido("fora da raiz: " + pedido)
    partes = os.path.relpath(alvo, base).split(os.sep)
    for proibido in PROTEGIDOS:
        if tuple(partes[: len(proibido)]) == proibido:
            raise CaminhoInvalido("area protegida: " + pedido)
    return alvo
