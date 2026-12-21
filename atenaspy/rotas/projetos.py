"""Projetos do Workspace: listar, criar, renomear e apagar.

Renomear ou apagar um projeto atualiza as sessões e TODOS os agentes que o usavam.
"""

from atenaspy.modulos import agentes
from atenaspy.nucleo import caminhos, projetos, sessoes


def listar_projetos(consulta):
    return {"projetos": projetos.listar()}


def criar_projeto(consulta, corpo):
    return projetos.criar(corpo.get("nome"))


def renomear_projeto(consulta, corpo):
    nome = corpo.get("nome") or corpo.get("de")
    resultado = projetos.renomear(nome, corpo.get("para"))
    resultado["movidas"] = sessoes.trocar_projeto(
        caminhos.dados(), resultado["de"], resultado["projeto"])["sessoes"]
    resultado["agentes"] = agentes.trocar_projeto(resultado["de"], resultado["projeto"])
    return resultado


def apagar_projeto(consulta, corpo):
    nome = corpo.get("nome") or corpo.get("caminho")
    resultado = projetos.apagar(nome)
    # Sem a pasta, as sessões e os agentes daquele projeto ficam soltos em vez
    # de apontar para um projeto que não existe mais.
    resultado["movidas"] = sessoes.trocar_projeto(
        caminhos.dados(), resultado["apagado"], "")["sessoes"]
    resultado["agentes"] = agentes.trocar_projeto(resultado["apagado"], "")
    return resultado
