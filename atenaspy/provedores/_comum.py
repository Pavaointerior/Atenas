"""Peças que os arquivos de provedor dividem."""

ROTULOS = {"": "Padrão", "desligado": "Desligado", "baixo": "Baixo",
           "medio": "Médio", "alto": "Alto", "maximo": "Máximo"}
NOMES_API = {"baixo": "low", "medio": "medium", "alto": "high", "maximo": "max"}
TRES = ["baixo", "medio", "alto"]


def limpar(mensagem):
    """Cópia sem nada que seja particular de um provedor."""
    item = {k: v for k, v in mensagem.items() if k != "extras"}
    if item.get("tool_calls"):
        item["tool_calls"] = [{k: v for k, v in c.items() if k != "extra_content"}
                              for c in item["tool_calls"]]
    return item


def extras_de(mensagem, nome, modelo=None):
    """Extras guardados, só se vieram deste provedor (e modelo, se pedido)."""
    extras = mensagem.get("extras") or {}
    if extras.get("de") != nome or (modelo and extras.get("modelo") != modelo):
        return {}
    return extras


def somar_texto(extras, bloco, campo="reasoning_content"):
    pedaco = bloco.get(campo)
    if isinstance(pedaco, str) and pedaco:
        extras[campo] = extras.get(campo, "") + pedaco
