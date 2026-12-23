"""Cadastro do agente na tela: catálogo de ferramentas e regras, e o CRUD dos agentes.

O catálogo vem do código (um arquivo por ferramenta e por tipo de regra) e
nunca é copiado para dados: a tela desenha o que existe agora.
"""

from atenaspy.modulos import agentes, catalogo
from atenaspy.nucleo import escuta_nomes, voz_por_agente


def _campo(campo):
    saida = {chave: campo[chave] for chave in ("nome", "rotulo", "tipo")}
    for chave in ("min", "max", "opcoes", "rotulos"):
        if chave in campo:
            saida[chave] = campo[chave]
    return saida


def ver_catalogo(consulta):
    ferramentas = sorted(
        ({"nome": m.NOME, "categoria": m.CATEGORIA, "descricao": m.DESCRICAO,
          "risco": m.RISCO, "paralela": m.PARALELA}
         for m in catalogo.catalogo_ferramentas().values()),
        key=lambda item: (item["categoria"], item["nome"]))
    regras = [{"tipo": m.TIPO, "rotulo": m.ROTULO, "ajuda": m.AJUDA,
               "campos": [_campo(c) for c in m.CAMPOS]}
              for m in sorted(catalogo.catalogo_regras().values(), key=lambda m: m.ROTULO)]
    return {"ferramentas": ferramentas, "regras": regras,
            "identidade_max": agentes.LIMITE_IDENTIDADE}


def listar(consulta):
    return {"agentes": agentes.listar()}


def obter(consulta):
    ident = (consulta.get("id") or [""])[0]
    if not ident:
        raise ValueError("id ausente")
    return agentes.obter(ident)


def salvar(consulta, corpo):
    registro = agentes.salvar(corpo)
    escuta_nomes.atualizar()
    return {"ok": True, "agente": registro}


def apagar(consulta, corpo):
    resposta = agentes.apagar(corpo.get("id"))
    voz_por_agente.apagar(resposta["apagado"])
    escuta_nomes.atualizar()
    return resposta


def _com_projetos(registro):
    """Resposta das rotas de vínculo: o agente e, no topo, a lista de projetos
    (o painel esquerdo relê os projetos sem precisar de outro pedido)."""
    return {"ok": True, "agente": registro, "projetos": registro.get("projetos") or []}


def vincular(consulta, corpo):
    return _com_projetos(agentes.vincular_projeto(corpo.get("id"), corpo.get("projeto")))


def desvincular(consulta, corpo):
    return _com_projetos(agentes.desvincular_projeto(
        corpo.get("id"), corpo.get("projeto"), corpo.get("para")))


def avisos(consulta, corpo):
    return {"avisos": agentes.avisos(corpo)}
