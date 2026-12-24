"""OpenRouter: objeto `reasoning`; `reasoning_details` volta sem alteração.

https://openrouter.ai/docs/guides/best-practices/reasoning-tokens
Os níveis de cada modelo vêm do próprio OpenRouter (GET /api/v1/models).
"""

import json
import urllib.request

from atenaspy.nucleo import tls
from atenaspy.provedores import _comum

NOME = "openrouter"
ROTULO = "OpenRouter"
HOSTS = ("openrouter.ai",)
CATALOGO = "https://openrouter.ai/api/v1/models"
_cache = None


def _catalogo():
    global _cache
    if _cache is None:
        try:
            with urllib.request.urlopen(CATALOGO, timeout=6, context=tls.contexto()) as r:
                dados = json.loads(r.read().decode("utf-8", "replace"))
            _cache = {m["id"]: m for m in dados.get("data") or []}
        except (OSError, ValueError, KeyError, TypeError):
            return {}  # sem rede agora: tenta de novo na próxima vez
    return _cache


def niveis(modelo):
    ficha = _catalogo().get(str(modelo).split(":")[0]) or _catalogo().get(modelo)
    if ficha is None:
        return ["desligado"] + _comum.TRES
    raciocinio = ficha.get("reasoning")
    if not raciocinio:
        return []
    aceitos = raciocinio.get("supported_efforts")
    lista = [n for n, api in _comum.NOMES_API.items()
             if (aceitos is None and n != "maximo") or (aceitos and api in aceitos)]
    return ([] if raciocinio.get("mandatory") else ["desligado"]) + lista


def aplicar(corpo, modelo, nivel):
    if nivel == "desligado":
        corpo["reasoning"] = {"enabled": False}
    elif nivel:
        corpo["reasoning"] = {"effort": _comum.NOMES_API[nivel]}


def preparar(mensagens, corpo):
    saida = []
    for mensagem in mensagens:
        item = _comum.limpar(mensagem)
        detalhes = _comum.extras_de(mensagem, NOME, corpo["model"]).get("reasoning_details")
        if detalhes:
            item["reasoning_details"] = detalhes
        saida.append(item)
    return saida


def guardar(extras, bloco):
    detalhes = bloco.get("reasoning_details")
    if isinstance(detalhes, list) and detalhes:
        extras.setdefault("reasoning_details", []).extend(detalhes)
