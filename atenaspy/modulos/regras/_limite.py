"""Lógica comum dos tetos do turno: desliga no limite, avisa perto dele."""


def avaliar(atual, limite, nome, unidade=""):
    if atual >= limite:
        return {"ferramentas": False, "aviso": (
            "[sistema] Limite de %s atingido (%d%s). As ferramentas foram desligadas. "
            "Responda agora, em português, com o que já foi feito e diga com clareza "
            "o que ficou faltando, para o usuário decidir se continua."
            % (nome, limite, unidade))}
    if atual >= limite * 0.8:
        return {"aviso": (
            "[sistema] Você está perto do limite de %s (%d de %d%s). Ao atingi-lo as "
            "ferramentas serão desligadas. Termine o essencial e prepare a resposta final."
            % (nome, atual, limite, unidade))}
    return None
