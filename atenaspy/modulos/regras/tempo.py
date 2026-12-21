"""Regra Tempo: teto de duração do turno."""

from atenaspy.modulos.regras import _limite

TIPO = "tempo"
ROTULO = "Tempo do turno"
AJUDA = "Duração máxima do turno. No limite, as ferramentas desligam e o agente responde."
TETO = True  # teto do turno: o aviso de agente sem teto olha isto
CAMPOS = [{"nome": "minutos", "rotulo": "Minutos", "tipo": "inteiro",
           "min": 1, "max": 120, "opcoes": [1, 5, 10]}]


def frase(params):
    return ("LIMITE DE TEMPO: este turno dura no máximo %d min; depois disso as "
            "ferramentas são desligadas." % params["minutos"])


def rodada(params, estado):
    return _limite.avaliar(estado["segundos"], params["minutos"] * 60, "tempo do turno", " s")
