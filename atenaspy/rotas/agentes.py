"""Agentes e projetos: listar, criar/editar, apagar e os projetos do Workspace."""

from atenaspy.nucleo import agentes, caminhos, projetos


def listar(consulta):
    return {"agentes": agentes.listar(caminhos.dados())}


def salvar(consulta, corpo):
    return {"ok": True, "agente": agentes.salvar(caminhos.dados(), corpo)}


def apagar(consulta, corpo):
    return agentes.apagar(caminhos.dados(), corpo.get("id"))


def listar_projetos(consulta):
    return {"projetos": projetos.listar()}
