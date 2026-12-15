"""Regras na tela: catálogo de tipos, CRUD e vínculo com os agentes.

O catálogo (`tipos`) vem do código — é o conjunto fechado de comportamentos.
As regras criadas ficam em `dados/regras/*.json` e os ids ligados a cada
agente no `agente.json` dele.
"""

from atenaspy.nucleo import agentes, caminhos, regras


def catalogo(consulta):
    """O que a tela precisa para desenhar a aba: tipos, regras e agentes."""
    return {"tipos": regras.tipos(),
            "ferramentas": regras.ferramentas_disponiveis(),
            "regras": regras.listar(caminhos.dados()),
            "agentes": agentes.listar(caminhos.dados())}


def salvar(consulta, corpo):
    return {"ok": True, "regra": regras.salvar(caminhos.dados(), corpo)}


def apagar(consulta, corpo):
    regras.remover(caminhos.dados(), corpo.get("id"))
    return {"ok": True, "regras": regras.listar(caminhos.dados())}


def vincular(consulta, corpo):
    """Liga ou desliga uma regra nos agentes marcados na tela."""
    regra = str(corpo.get("regra") or "").strip()
    ligado = bool(corpo.get("ligado", True))
    ids = corpo.get("agentes") or []
    if isinstance(ids, str):
        ids = [item for item in ids.replace(",", " ").split() if item]
    alterados = []
    for ident in ids:
        alterados.append(agentes.vincular_regra(caminhos.dados(), ident, regra, ligado))
    return {"ok": True, "agentes": alterados}
