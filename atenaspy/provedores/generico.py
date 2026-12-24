"""Provedor desconhecido: formato OpenAI puro, sem nada de raciocínio."""

from atenaspy.provedores import _comum

NOME = "nenhum"
ROTULO = "Genérico (não envia raciocínio)"
HOSTS = ()


def niveis(modelo):
    return []


def aplicar(corpo, modelo, nivel):
    pass


def preparar(mensagens, corpo):
    return [_comum.limpar(m) for m in mensagens]


def guardar(extras, bloco):
    pass
