"""Diretórios do Atenas em cada ambiente.

No Termux/desktop a raiz é a pasta do projeto. Dentro do APK o código é
copiado para o diretório privado do app (`filesDir`), que é gravável — é por
isso que a edição feita na interface sobrevive entre umaberturas do app.
"""

import os
import posixpath
import shutil

# <raiz>/atenaspy/nucleo/caminhos.py
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ---- Atenas: dados persistentes dentro do APK ----
# Reinstalar o APK apaga o diretório privado do app, e com ele os provedores,
# as chaves e os agentes cadastrados. Por isso `dados/` e `workspace/` moram no
# armazenamento compartilhado, para sobreviver ao build.
# A raiz continua sendo a pasta do projeto. Para o resto do app o caminho
# continua sendo "workspace/...": a tradução acontece só neste arquivo.
PERSISTENTE = os.environ.get("ATENAS_DADOS_PERSISTENTES", "").strip()

if not PERSISTENTE and os.environ.get("ANDROID_ARGUMENT"):
    PERSISTENTE = "/storage/emulated/0/Atenas/dados"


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
DADOS_FORA = os.path.abspath(PERSISTENTE) if PERSISTENTE and _gravarel(
    os.path.abspath(PERSISTENTE)) else None
WORKSPACE_FORA = os.path.join(DADOS_FORA, "workspace") if DADOS_FORA else None

# Nada aqui dentro pode ser lido ou gravado pela interface.
# Segredos do app: a aba raiz mostra estes arquivos, mas ninguém os abre
# nem os regrava pela interface ou pelas ferramentas.
PROTEGIDOS = (("dados", "token"), ("dados", "segredos.json"))


class CaminhoInvalido(Exception):
    """Caminho fora da raiz do app ou em área protegida."""


def raiz():
    return RAIZ


def sub(nome):
    if nome == "workspace":
        return workspace()
    return os.path.join(RAIZ, nome)


def www():
    return sub("www")


def dados():
    return DADOS_FORA if DADOS_FORA else sub("dados")


def workspace():
    return WORKSPACE_FORA if WORKSPACE_FORA else os.path.join(RAIZ, "workspace")


def backups():
    return os.path.join(dados(), "backups")


def garantir():
    """Cria www/, dados/ e workspace/ e devolve o mapa de caminhos."""
    mapa = {"raiz": RAIZ, "www": www(), "dados": dados(),
            "workspace": workspace(), "backups": backups()}
    for caminho in mapa.values():
        os.makedirs(caminho, exist_ok=True)
    return mapa


def _dentro(alvo, base):
    return alvo == base or alvo.startswith(base + os.sep)


def relativo(alvo):
    """Caminho relativo à raiz, sempre com '/' (vazio quando é a própria raiz)."""
    base, prefixo = RAIZ, ""
    if WORKSPACE_FORA:
        fora, real = os.path.realpath(WORKSPACE_FORA), os.path.realpath(alvo)
        if _dentro(real, fora):
            alvo, base, prefixo = real, fora, "workspace"
    rel = os.path.relpath(alvo, base)
    rel = "" if rel == "." else rel.replace(os.sep, "/")
    return posixpath.join(prefixo, rel) if prefixo and rel else prefixo or rel


def resolver(pedido):
    """Caminho absoluto dentro da raiz (ou do workspace), ou CaminhoInvalido."""
    bruto = (pedido or "").strip()
    if not bruto:
        raise CaminhoInvalido("caminho vazio")
    if bruto.startswith(("/", "\\")):
        raise CaminhoInvalido("caminho absoluto: " + pedido)
    texto = bruto.replace("\\", "/").lstrip("/")
    if "\x00" in texto:
        raise CaminhoInvalido("caminho invalido")
    partes = posixpath.normpath(texto).split("/")
    if WORKSPACE_FORA and partes[0] == "workspace":
        base = os.path.realpath(WORKSPACE_FORA)
        alvo = os.path.realpath(os.path.join(base, *partes[1:]))
        if not _dentro(alvo, base):
            raise CaminhoInvalido("fora da raiz: " + pedido)
        return alvo
    base = os.path.realpath(RAIZ)
    alvo = os.path.realpath(os.path.join(base, texto))
    if not _dentro(alvo, base):
        raise CaminhoInvalido("fora da raiz: " + pedido)
    partes = os.path.relpath(alvo, base).split(os.sep)
    for proibido in PROTEGIDOS:
        if tuple(partes[: len(proibido)]) == proibido:
            raise CaminhoInvalido("area protegida: " + pedido)
    return alvo


def _migrar_workspace():
    """Move o que estiver no workspace de dentro do app para o de fora.

    Move, não copia. O que já existe lá fora não é sobrescrito.
    """
    if not WORKSPACE_FORA:
        return
    antigo = os.path.join(RAIZ, "workspace")
    try:
        os.makedirs(WORKSPACE_FORA, exist_ok=True)
        for pasta, subpastas, nomes in os.walk(antigo):
            destino = os.path.normpath(os.path.join(WORKSPACE_FORA,
                                                    os.path.relpath(pasta, antigo)))
            os.makedirs(destino, exist_ok=True)
            for nome in nomes:
                para = os.path.join(destino, nome)
                if not os.path.exists(para):
                    shutil.move(os.path.join(pasta, nome), para)
        os.makedirs(antigo, exist_ok=True)
    except OSError:
        pass  # o app precisa abrir mesmo se a mudança falhar


_migrar_workspace()
