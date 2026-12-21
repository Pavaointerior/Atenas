"""Projetos do agente.

Não há cópia nem atalho: o projeto `raiz` é o próprio app — o mesmo
`atenaspy/`, `www/`, `tests/` que o servidor executa. As demais opções são as
subpastas de `workspace/`, criadas pelo usuário.
"""

import os
import shutil

from atenaspy.nucleo import caminhos

IGNORAR = {"__pycache__", ".git"}
# Pastas do próprio Atenas dentro de workspace/: não são projetos.
RESERVADOS = {"agentes", "skills"}
NOME_RAIZ = "raiz"
NOME_MAX = 60


def _limpo(nome):
    """Nome de projeto é uma pasta só: sem barra, sem ponto na frente, sem vazio."""
    texto = str(nome or "").strip()
    if (not texto or len(texto) > NOME_MAX
            or texto.startswith(".") or "/" in texto or "\\" in texto):
        raise ValueError("nome de projeto invalido: " + str(nome))
    if texto in RESERVADOS:
        raise ValueError("nome reservado: " + texto)
    return texto


def _pasta(nome):
    return os.path.join(caminhos.workspace(), _limpo(nome))


def limpar_atalhos_antigos():
    """Remove workspace/Atenas se ele só contiver atalhos (formato abandonado)."""
    pasta = os.path.join(caminhos.workspace(), "Atenas")
    if not os.path.isdir(pasta) or os.path.islink(pasta):
        return False
    itens = os.listdir(pasta)
    if itens and not all(os.path.islink(os.path.join(pasta, item)) for item in itens):
        return False
    for item in itens:
        try:
            os.unlink(os.path.join(pasta, item))
        except OSError:
            return False
    try:
        os.rmdir(pasta)
    except OSError:
        return False
    return True


def listar():
    """`raiz` (o app inteiro) + subpastas de workspace/."""
    itens = [NOME_RAIZ]
    base = caminhos.workspace()
    if os.path.isdir(base):
        itens += sorted(
            nome for nome in os.listdir(base)
            if os.path.isdir(os.path.join(base, nome))
            and nome not in IGNORAR and nome not in RESERVADOS
        )
    return itens


def existe(nome):
    return str(nome) in listar()


def criar(nome):
    """Cria a pasta do projeto dentro de workspace/."""
    limpo = _limpo(nome)
    if limpo == NOME_RAIZ or os.path.exists(_pasta(limpo)):
        raise ValueError("projeto ja existe: " + limpo)
    os.makedirs(_pasta(limpo))
    return {"projeto": limpo}


def renomear(nome, para):
    """Renomeia a pasta do projeto. `raiz` é o app: fica de fora."""
    de = _limpo(nome)
    novo = _limpo(para)
    if de == NOME_RAIZ:
        raise ValueError("'raiz' e o proprio app: nao renomeio")
    origem, destino = _pasta(de), _pasta(novo)
    if de == novo:
        return {"de": de, "projeto": novo}
    if not os.path.isdir(origem):
        raise FileNotFoundError("projeto nao encontrado: " + de)
    if os.path.exists(destino):
        raise ValueError("projeto ja existe: " + novo)
    os.rename(origem, destino)
    return {"de": de, "projeto": novo}


def apagar(nome):
    """Apaga a pasta do projeto com tudo dentro."""
    limpo = _limpo(nome)
    if limpo == NOME_RAIZ:
        raise ValueError("'raiz' e o proprio app: nao apago")
    alvo = _pasta(limpo)
    if not os.path.isdir(alvo):
        raise FileNotFoundError("projeto nao encontrado: " + limpo)
    shutil.rmtree(alvo)
    return {"apagado": limpo}
