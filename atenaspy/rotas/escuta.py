"""Rotas da escuta por voz: estado, liga/desliga e o pedido de abrir o Live."""

from atenaspy.nucleo import escuta, escuta_nomes, saudacao


def ver(consulta):
    return escuta.estado()


def mudar(consulta, corpo):
    if not (corpo or {}).get("ligada"):
        return escuta.desligar()
    escuta_nomes.atualizar()
    return escuta.ligar()


def pedido(consulta, corpo):
    """Na tela do chat consome o pedido; nas outras só pergunta se existe."""
    if (corpo or {}).get("atender"):
        agente = escuta.agente_pedido()
        return {"pedido": escuta.atender(), "agente": agente}
    return {"pedido": escuta.tem_pedido() and not escuta.bloqueado()}


def saudar(consulta, corpo):
    return saudacao.saudar()
