"""Rotas do navegador: adaptam o HTTP para atenaspy.nucleo.navegador."""

from atenaspy.nucleo import navegador


def estado(consulta):
    return navegador.estado()


def abrir(consulta, corpo):
    return navegador.abrir(str(corpo.get("url") or ""))


def acao(consulta, corpo):
    return navegador.acao(str(corpo.get("acao") or ""))


def modo(consulta, corpo):
    return navegador.definir_modo(str(corpo.get("modo") or ""))


def mostrar(consulta, corpo):
    try:
        x, y, largura, altura = (int(round(float(corpo[k]))) for k in ("x", "y", "largura", "altura"))
    except (KeyError, TypeError, ValueError):
        raise ValueError("retângulo inválido") from None
    if largura <= 0 or altura <= 0:
        raise ValueError("retângulo vazio")
    return navegador.mostrar(x, y, largura, altura)


def esconder(consulta, corpo):
    return navegador.esconder()
