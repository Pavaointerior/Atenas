"""Regra Passos: teto de passos do turno (cada chamada ao modelo é um passo)."""

TIPO = "passos"
ROTULO = "Passos do turno"
AJUDA = "Total de passos do turno. No último, as ferramentas desligam e o agente responde."
TETO = True  # teto do turno: o aviso de agente sem teto olha isto
CAMPOS = [{"nome": "passos", "rotulo": "Passos", "tipo": "inteiro",
           "min": 2, "max": 100, "opcoes": [5, 8, 10, 15, 20, 30]}]


def frase(params):
    """Aviso ao agente, escrito a partir do número."""
    return ("LIMITE DE PASSOS: este turno tem no máximo %d passos; no último as "
            "ferramentas são desligadas e você só responde." % params["passos"])


def rodada(params, estado):
    """Gancho: consultado antes de cada passo. `estado["rodada"]` começa em 1.

    Devolve None (nada a fazer) ou um dict: `ferramentas` False desliga as
    ferramentas neste passo; `aviso` entra como lembrete [sistema] no passo.
    """
    limite, atual = params["passos"], estado["rodada"]
    if atual >= limite:
        return {"ferramentas": False, "aviso": (
            "[sistema] Limite de %d passos atingido. As ferramentas foram desligadas. "
            "Responda agora, em português, com o que já foi feito e diga com clareza "
            "o que ficou faltando, para o usuário decidir se continua." % limite)}
    if atual >= limite - 2:
        return {"aviso": (
            "[sistema] Você está perto do limite de passos (passo %d de %d). No último "
            "passo as ferramentas serão desligadas. Termine o essencial e prepare a "
            "resposta final." % (atual, limite))}
    return None
