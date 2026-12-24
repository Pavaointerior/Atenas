"""Token Router: roteador no formato OpenAI (regras em _roteador.py)."""

from atenaspy.provedores import _roteador

NOME = "tokenrouter"
ROTULO = "Token Router"
HOSTS = ("tokenrouter",)
niveis = _roteador.niveis
aplicar = _roteador.aplicar
guardar = _roteador.guardar


def preparar(mensagens, corpo):
    return _roteador.preparar(NOME, mensagens, corpo)
