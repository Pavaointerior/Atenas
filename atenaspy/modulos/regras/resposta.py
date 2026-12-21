"""Regra Resposta: tamanho da resposta (só instrução; o código não corta a fala)."""

TIPO = "resposta"
ROTULO = "Tamanho da resposta"
AJUDA = "Instrui o tamanho da resposta; não trunca o texto."
CAMPOS = [{"nome": "caracteres", "rotulo": "Caracteres", "tipo": "inteiro",
           "min": 80, "max": 20000, "opcoes": [150, 300, 600, 1500]}]


def frase(params):
    return "TAMANHO DA RESPOSTA: responda em no máximo %d caracteres." % params["caracteres"]
