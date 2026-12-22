"""Rota do ditado: áudio entra, texto sai."""

from atenaspy.nucleo import caminhos, ditado


def transcrever(consulta, corpo):
    return ditado.transcrever(caminhos.dados(), corpo.get("audio"), corpo.get("tipo"))
