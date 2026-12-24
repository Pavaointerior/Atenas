"""Rotas da voz por agente."""

from atenaspy.nucleo import escuta_nomes, voz_por_agente


def ver(consulta):
    ident = (consulta.get("id") or [""])[0]
    vozes, padrao = voz_por_agente.vozes()
    return {**voz_por_agente.ler(ident), "vozes": vozes, "padrao": padrao}


def salvar(consulta, corpo):
    salvo = voz_por_agente.salvar(str(corpo.get("id") or ""), corpo.get("voz"),
                                  corpo.get("jeito"), corpo.get("chamar", True))
    escuta_nomes.atualizar()
    return salvo
