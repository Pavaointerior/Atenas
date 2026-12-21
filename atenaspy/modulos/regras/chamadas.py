"""Regra Chamadas: teto de chamadas de ferramenta no turno."""

from atenaspy.modulos.regras import _limite

TIPO = "chamadas"
ROTULO = "Chamadas de ferramenta"
AJUDA = "Total de chamadas de ferramenta no turno. No limite, as ferramentas desligam e o agente responde."
TETO = True  # teto do turno: o aviso de agente sem teto olha isto
CAMPOS = [{"nome": "chamadas", "rotulo": "Chamadas", "tipo": "inteiro",
           "min": 1, "max": 500, "opcoes": [10, 20, 40, 80]}]


def frase(params):
    return ("LIMITE DE CHAMADAS: no máximo %d chamadas de ferramenta neste turno; "
            "depois disso as ferramentas são desligadas." % params["chamadas"])


def rodada(params, estado):
    return _limite.avaliar(estado["chamadas"], params["chamadas"], "chamadas de ferramenta")
