"""Voz e jeito de falar de cada agente no Live, em `dados/voz_agentes.json`.

Vazio quer dizer "o padrão", o que está salvo na tela de Voz.
"""

import json
import os

from atenaspy.nucleo import caminhos, voz_config

LIMITE_JEITO = 500


def _arquivo(pasta):
    return os.path.join(pasta or caminhos.dados(), "voz_agentes.json")


def _todos(pasta):
    try:
        with open(_arquivo(pasta), encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def _gravar(pasta, todos):
    caminho = _arquivo(pasta)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho + ".tmp", "w", encoding="utf-8") as arquivo:
        json.dump(todos, arquivo, ensure_ascii=False)
    os.replace(caminho + ".tmp", caminho)


def vozes(pasta=None):
    """(vozes do tipo em uso, voz padrão)."""
    cfg = voz_config.ler(pasta or caminhos.dados())
    tipos = {t["nome"]: t for t in voz_config.catalogo()}
    return list((tipos.get(cfg["tipo"]) or {}).get("vozes", [])), cfg.get("voz") or ""


def ler(ident, pasta=None):
    item = _todos(pasta).get(ident) or {}
    return {"voz": item.get("voz") or "", "jeito": item.get("jeito") or "",
            "chamar": item.get("chamar") is not False}


def salvar(ident, voz, jeito, chamar=True, pasta=None):
    voz, jeito = str(voz or ""), str(jeito or "").strip()[:LIMITE_JEITO]
    if not ident:
        raise ValueError("agente ausente")
    if voz and voz not in vozes(pasta)[0]:
        raise ValueError("voz desconhecida: " + voz)
    todos = _todos(pasta)
    todos.pop(ident, None)
    if voz or jeito or chamar is False:
        todos[ident] = {"voz": voz, "jeito": jeito}
        if chamar is False:
            todos[ident]["chamar"] = False
    _gravar(pasta, todos)
    return ler(ident, pasta)


def apagar(ident, pasta=None):
    todos = _todos(pasta)
    if todos.pop(ident, None) is not None:
        _gravar(pasta, todos)


def ajustes(ponte):
    """Ajustes para voz.abrir() conforme o agente da ligação."""
    voz = ler(ponte.ctx.get("agente"), ponte.pasta)["voz"]
    return {"voz": voz} if voz in vozes(ponte.pasta)[0] else {}


def jeito(ponte):
    return ler(ponte.ctx.get("agente"), ponte.pasta)["jeito"]
