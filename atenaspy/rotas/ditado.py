"""Rotas do ditado em tempo real."""

from atenaspy.nucleo import caminhos, ditado


def iniciar(consulta, corpo):
    return ditado.iniciar(caminhos.dados())


def audio(consulta, corpo):
    return ditado.enviar_audio(corpo.get("audio"))


def estado(consulta):
    return ditado.estado()


def parar(consulta, corpo):
    return ditado.parar()
