"""Regra Tokens: orçamento de tokens do turno (entrada + saída)."""

from atenaspy.modulos.regras import _limite

TIPO = "tokens"
ROTULO = "Orçamento de tokens"
AJUDA = "Tokens gastos no turno (entrada + saída). No limite, as ferramentas desligam e o agente responde."
TETO = True  # teto do turno: o aviso de agente sem teto olha isto
CAMPOS = [{"nome": "tokens", "rotulo": "Tokens", "tipo": "inteiro",
           "min": 10000, "max": 5000000, "opcoes": [50000, 200000, 1000000]}]


def frase(params):
    return ("ORÇAMENTO DE TOKENS: este turno pode gastar no máximo %d tokens; "
            "depois disso as ferramentas são desligadas." % params["tokens"])


def rodada(params, estado):
    return _limite.avaliar(estado["tokens"], params["tokens"], "orçamento de tokens", " tokens")
