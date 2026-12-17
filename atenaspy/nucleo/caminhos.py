"""Diretórios do Atenas em cada ambiente.

No Termux/desktop a raiz é a pasta do projeto. Dentro do APK o código é
copiado para o diretório privado do app (`filesDir`), que é gravável — é por
isso que a edição feita na interface sobrevive entre umaberturas do app.
"""

import os

# <raiz>/atenaspy/nucleo/caminhos.py
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ---- Atenas: raiz persistente dentro do APK ----
# Reinstalar o APK apaga o diretório privado do app, e com ele os provedores,
# as chaves e os agentes cadastrados. Para o cadastro sobreviver ao build, no
# Android a raiz passa a ser uma pasta do armazenamento compartilhado.
# Reverter = apagar este bloco (a raiz volta a ser a pasta do projeto).
PERSISTENTE = os.environ.get("ATENAS_RAIZ_PERSISTENTE", "").strip()

if not PERSISTENTE and os.environ.get("ANDROID_ARGUMENT"):
    PERSISTENTE = "/storage/emulated/0/Atenas"


def _gravarel(caminho):
    """True se dá para criar e apagar um arquivo em `caminho`."""
    try:
        os.makedirs(caminho, exist_ok=True)
        teste = os.path.join(caminho, ".atenas-teste")
        with open(teste, "w", encoding="utf-8") as arquivo:
            arquivo.write("ok")
        os.remove(teste)
        return True
    except OSError:
        return False


# A pasta externa só é adotada se estiver realmente gravável: sem a permissão
# de armazenamento concedida, o app precisa abrir mesmo assim, no diretório
# privado. Assim o build nunca deixa o app numa tela branca.
if PERSISTENTE and _gravarel(os.path.abspath(PERSISTENTE)):
    # www/ vem do APK e não é gravável: continua na pasta do código.
    WWW = os.path.join(RAIZ, "www")
    RAIZ = os.path.abspath(PERSISTENTE)
else:
    WWW = None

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
    return WWW if WWW else sub("www")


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
