"""Agentes e projetos: listar, criar/editar, apagar e os projetos do Workspace."""

from atenaspy.nucleo import agentes, caminhos, projetos, sessoes


def listar(consulta):
    return {"agentes": agentes.listar(caminhos.dados())}


def salvar(consulta, corpo):
    return {"ok": True, "agente": agentes.salvar(caminhos.dados(), corpo)}


def apagar(consulta, corpo):
    return agentes.apagar(caminhos.dados(), corpo.get("id"))


def listar_projetos(consulta):
    return {"projetos": projetos.listar()}


def vincular_projeto(consulta, corpo):
    return agentes.vincular_projeto(caminhos.dados(), corpo.get("id"), corpo.get("projeto"))


def desvincular_projeto(consulta, corpo):
    return agentes.desvincular_projeto(caminhos.dados(), corpo.get("id"),
                                       corpo.get("projeto"), corpo.get("para"))


def criar_projeto(consulta, corpo):
    return projetos.criar(corpo.get("nome"))


def renomear_projeto(consulta, corpo):
    nome = corpo.get("nome") or corpo.get("de")
    resultado = projetos.renomear(nome, corpo.get("para"))
    resultado["movidas"] = sessoes.trocar_projeto(
        caminhos.dados(), resultado["de"], resultado["projeto"])["sessoes"]
    return resultado


def apagar_projeto(consulta, corpo):
    nome = corpo.get("nome") or corpo.get("caminho")
    resultado = projetos.apagar(nome)
    # Sem a pasta, as sessões daquele projeto ficam soltas em vez de apontar
    # para um projeto que não existe mais.
    resultado["movidas"] = sessoes.trocar_projeto(
        caminhos.dados(), resultado["apagado"], "")["sessoes"]
    return resultado
