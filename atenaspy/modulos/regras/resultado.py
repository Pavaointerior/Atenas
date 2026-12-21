"""Regra Resultado: tamanho máximo do que cada ferramenta devolve ao modelo."""

TIPO = "resultado"
ROTULO = "Tamanho do resultado das ferramentas"
AJUDA = "Corta o que a ferramenta devolve ao modelo; o excedente se lê em partes."
CAMPOS = [{"nome": "caracteres", "rotulo": "Caracteres", "tipo": "inteiro",
           "min": 500, "max": 100000, "opcoes": [4000, 8000, 16000]}]


def frase(params):
    return ("RESULTADOS CORTADOS: o que cada ferramenta devolve vem limitado a %d "
            "caracteres; em arquivo grande, leia em partes." % params["caracteres"])


def resultado(params, texto):
    limite = params["caracteres"]
    return texto if len(texto) <= limite else texto[:limite] + "...(truncado)"


def limite(params):
    """Tamanho máximo, informado às ferramentas que paginam (ler, web_baixar)."""
    return params["caracteres"]
