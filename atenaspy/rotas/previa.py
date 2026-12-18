"""Prévia do Editor HTML do painel direito.

O código colado na tela é gravado em dados/previa.json e servido em
/previa.html dentro de um iframe com sandbox. Assim o que o agente vê é
exatamente o que está na tela, e o código não roda no documento do app.

Rotas:
    GET  /api/previa/atual   devolve o código guardado
    POST /api/previa         monta a prévia e devolve a url
    POST /api/previa/guardar grava o código (autosave da tela)
"""

import json
import os
import time

from atenaspy.nucleo import caminhos

LIMITE_CODIGO = 12 * 1024 * 1024

# CSP da prévia: nada de rede, nada de acessar o app. Só o próprio documento.
CSP = ("default-src 'none'; img-src data: blob:; media-src data: blob:; "
       "style-src 'unsafe-inline' data:; script-src 'unsafe-inline'; "
       "font-src data:; form-action 'none'; base-uri 'none'")


def _arquivo():
    return os.path.join(caminhos.dados(), "previa.json")


def _ler():
    try:
        with open(_arquivo(), encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return {"codigo": "", "carimbo": 0}
    if not isinstance(dados, dict):
        return {"codigo": "", "carimbo": 0}
    return {"codigo": str(dados.get("codigo") or ""),
            "carimbo": int(dados.get("carimbo") or 0)}


def _gravar(codigo):
    carimbo = int(time.time() * 1000)
    os.makedirs(caminhos.dados(), exist_ok=True)
    temporario = _arquivo() + ".atenas-tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump({"codigo": codigo, "carimbo": carimbo}, arquivo, ensure_ascii=False)
    os.replace(temporario, _arquivo())
    return carimbo


def atual(consulta):
    """GET /api/previa/atual — o código guardado, para a tela reabrir igual."""
    dados = _ler()
    return {"codigo": dados["codigo"], "carimbo": dados["carimbo"]}


def guardar(consulta, corpo):
    """POST /api/previa/guardar — autosave do editor."""
    codigo = corpo.get("codigo")
    if not isinstance(codigo, str):
        return {"erro": "campo 'codigo' deve ser texto"}
    if len(codigo.encode("utf-8")) > LIMITE_CODIGO:
        return {"erro": "código grande demais"}
    return {"ok": True, "carimbo": _gravar(codigo)}


def montar(consulta, corpo):
    """POST /api/previa — grava e devolve a url da prévia."""
    codigo = corpo.get("codigo")
    if not isinstance(codigo, str):
        codigo = _ler()["codigo"]
    if len(codigo.encode("utf-8")) > LIMITE_CODIGO:
        return {"erro": "código grande demais"}
    carimbo = _gravar(codigo)
    return {"ok": True, "carimbo": carimbo, "url": f"/previa.html?v={carimbo}"}


def pagina():
    """HTML da prévia, com a CSP junto. Devolve (codigo, bytes, tipo)."""
    dados = _ler()
    corpo = dados["codigo"] or "<!doctype html><p>Nada para mostrar.</p>"
    return 200, corpo.encode("utf-8"), "text/html; charset=utf-8"
