"""Arquivos do app: listar, ler, gravar, criar pasta, renomear, apagar,
baixar e enviar.

Caminhos são sempre relativos à raiz do app e passam por `caminhos.resolver`,
que recusa sair da raiz. Toda gravação faz cópia de segurança antes.
"""

import base64
import mimetypes
import os

from atenaspy.nucleo import backup, caminhos

LIMITE_LEITURA = 512 * 1024
LIMITE_GRAVACAO = 1024 * 1024
LIMITE_ENVIO = 8 * 1024 * 1024
# Nada é escondido: a árvore do app é a árvore real. Só o temporário de
# gravação (usado por milissegundos) não aparece.
OCULTAR = {".atenas-tmp"}
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
}


def _texto(consulta, chave):
    valores = consulta.get(chave) or [""]
    return valores[0] if isinstance(valores, list) else str(valores)


def _brigadeiro(corpo, chave, obrigatorio=True):
    valor = corpo.get(chave)
    if valor is None or str(valor).strip() == "":
        if obrigatorio:
            raise ValueError("campo '%s' obrigatorio" % chave)
        return ""
    return str(valor)


def listar(consulta):
    pedido = _texto(consulta, "dir")
    pasta = caminhos.resolver(pedido) if pedido else caminhos.raiz()
    if not os.path.isdir(pasta):
        raise FileNotFoundError("nao e uma pasta: " + pedido)
    itens = []
    for nome in sorted(os.listdir(pasta), key=str.lower):
        if nome in OCULTAR or nome.endswith(".atenas-tmp"):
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
    dados = {"caminho": caminhos.relativo(alvo), "conteudo": texto, "tamanho": tamanho}
    copias = backup.listar(caminhos.relativo(alvo), caminhos.backups())
    if copias:
        dados["backups"] = copias
    return dados


def validar_python(alvo, bruto):
    """Recusa gravar .py que nao compila: um erro de sintaxe pode brickar o app."""
    if not str(alvo).lower().endswith(".py"):
        return
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("arquivo .py precisa ser UTF-8")
    try:
        compile(texto, os.path.basename(alvo), "exec")
    except SyntaxError as erro:
        raise ValueError(
            "erro de sintaxe em %s (linha %s): %s"
            % (os.path.basename(alvo), erro.lineno, erro.msg))


def _gravar_bytes(alvo, bruto):
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    temporario = alvo + ".atenas-tmp"
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "wb") as arquivo:
        arquivo.write(bruto)
    os.replace(temporario, alvo)


def gravar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    conteudo = corpo.get("conteudo")
    if not isinstance(conteudo, str):
        raise ValueError("campo 'conteudo' deve ser texto")
    bruto = conteudo.encode("utf-8")
    if len(bruto) > LIMITE_GRAVACAO:
        raise ValueError("conteudo grande demais (%d bytes)" % len(bruto))
    alvo = caminhos.resolver(pedido)
    if os.path.isdir(alvo):
        raise IsADirectoryError("e uma pasta: " + pedido)
    validar_python(alvo, bruto)
    backup.guardar(alvo, caminhos.raiz(), caminhos.backups())
    _gravar_bytes(alvo, bruto)
    return {"caminho": caminhos.relativo(alvo), "tamanho": len(bruto)}


def criar_pasta(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    alvo = caminhos.resolver(pedido)
    if os.path.isfile(alvo):
        raise ValueError("ja existe um arquivo com esse nome: " + pedido)
    os.makedirs(alvo, exist_ok=True)
    return {"caminho": caminhos.relativo(alvo)}


def renomear(consulta, corpo):
    origem = caminhos.resolver(_brigadeiro(corpo, "de"))
    destino = caminhos.resolver(_brigadeiro(corpo, "para"))
    if origem == caminhos.raiz():
        raise ValueError("a raiz do app nao pode ser renomeada")
    if not os.path.exists(origem):
        raise FileNotFoundError("nao existe: " + str(corpo.get("de")))
    if os.path.exists(destino):
        raise ValueError("destino ja existe: " + str(corpo.get("para")))
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    os.rename(origem, destino)
    return {"de": caminhos.relativo(origem), "para": caminhos.relativo(destino)}


def apagar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    alvo = caminhos.resolver(pedido)
    if alvo == caminhos.raiz():
        raise ValueError("a raiz do app nao pode ser apagada")
    if os.path.isdir(alvo):
        if not corpo.get("recursivo"):
            raise ValueError("e uma pasta: envie 'recursivo': true para apagar")
        for raiz, pastas, nomes in os.walk(alvo, topdown=False):
            for nome in nomes:
                os.remove(os.path.join(raiz, nome))
            for nome in pastas:
                os.rmdir(os.path.join(raiz, nome))
        os.rmdir(alvo)
    elif os.path.isfile(alvo):
        os.remove(alvo)
    else:
        raise FileNotFoundError("nao existe: " + pedido)
    return {"apagado": caminhos.relativo(alvo)}


def baixar(consulta):
    """Devolve (codigo, bytes, tipo) — não é JSON."""
    pedido = _texto(consulta, "caminho")
    alvo = caminhos.resolver(pedido)
    if not os.path.isfile(alvo):
        raise FileNotFoundError("nao existe: " + pedido)
    extensao = os.path.splitext(alvo)[1].lower()
    tipo = TIPOS.get(extensao) or mimetypes.guess_type(alvo)[0] or "application/octet-stream"
    with open(alvo, "rb") as arquivo:
        return 200, arquivo.read(), tipo


def enviar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    dados = _brigadeiro(corpo, "conteudo_base64")
    try:
        bruto = base64.b64decode(dados, validate=True)
    except (ValueError, base64.binascii.Error):
        raise ValueError("conteudo_base64 invalido")
    if len(bruto) > LIMITE_ENVIO:
        raise ValueError("arquivo grande demais (%d bytes)" % len(bruto))
    alvo = caminhos.resolver(pedido)
    if os.path.isdir(alvo):
        raise IsADirectoryError("e uma pasta: " + pedido)
    validar_python(alvo, bruto)
    backup.guardar(alvo, caminhos.raiz(), caminhos.backups())
    _gravar_bytes(alvo, bruto)
    return {"caminho": caminhos.relativo(alvo), "tamanho": len(bruto)}


def backups(consulta):
    pedido = _texto(consulta, "caminho")
    alvo = caminhos.resolver(pedido)
    relativo = caminhos.relativo(alvo)
    return {"caminho": relativo, "copias": backup.listar(relativo, caminhos.backups())}


def restaurar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    nome = _brigadeiro(corpo, "copia")
    alvo = caminhos.resolver(pedido)
    backup.restaurar(caminhos.relativo(alvo), nome, alvo, caminhos.backups())
    return {"caminho": caminhos.relativo(alvo), "copia": nome, "tamanho": os.path.getsize(alvo)}
