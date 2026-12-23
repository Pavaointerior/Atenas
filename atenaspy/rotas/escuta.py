"""Rotas da escuta por voz: estado, liga/desliga e o pedido de abrir o Live."""

from atenaspy.nucleo import escuta, saudacao


def ver(consulta):
    return escuta.estado()


def mudar(consulta, corpo):
    return escuta.ligar() if (corpo or {}).get("ligada") else escuta.desligar()


def pedido(consulta, corpo):
    """Na tela do chat consome o pedido; nas outras só pergunta se existe."""
    if (corpo or {}).get("atender"):
        return {"pedido": escuta.atender()}
    return {"pedido": escuta.tem_pedido() and not escuta.bloqueado()}


def saudar(consulta, corpo):
    return saudacao.saudar()
