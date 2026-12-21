"""Regra Paralelo: empurra o agente a pedir várias ferramentas no mesmo passo."""

TIPO = "paralelo"
ROTULO = "Ferramentas em paralelo"
AJUDA = "Instrui o agente a agrupar chamadas independentes; o Atenas roda juntas as ferramentas seguras."
CAMPOS = []


def frase(params):
    return ("PARALELO: quando precisar de várias ferramentas independentes, peça todas "
            "juntas na mesma mensagem, em vez de uma por vez.")


def paralelo(params):
    return True


def avisos(regras):
    chamadas = regras.get("chamadas")
    if chamadas and chamadas["chamadas"] <= 10:
        return ["Paralelo pede várias chamadas por passo, mas o teto de %d chamadas pode "
                "acabar logo nos primeiros passos." % chamadas["chamadas"]]
    return []
