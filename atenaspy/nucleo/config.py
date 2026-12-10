"""Configuração e provedores de API.

`dados/config.json`   → provedores (id, nome, base_url, modelo) e o ativo
`dados/segredos.json` → chave de cada provedor, arquivo 600, nunca devolvido

Mesmo princípio do UruChat: cada provedor traz o próprio endereço, modelo e
chave. Nada de modelo fixo no código — cadastrar é decisão da interface.
"""

import copy
import json
import os
import re

CFG_PADRAO = {"ativo": "", "provedores": [], "agente": {}}
AGENTE_PADRAO = {"instrucoes": "", "max_rodadas": 6}


def _ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else copy.deepcopy(padrao)
    except (OSError, ValueError):
        return copy.deepcopy(padrao)


def _gravar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = caminho + ".tmp"
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        arquivo.write("\n")
    os.replace(temporario, caminho)


def id_de(nome):
    """Id de provedor a partir do nome, como no UruChat."""
    return re.sub(r"[^a-z0-9]+", "-", str(nome or "").lower()).strip("-")[:30] or "provedor"


def ler(pasta_dados):
    cfg = _ler_json(os.path.join(pasta_dados, "config.json"), CFG_PADRAO)
    cfg.setdefault("provedores", [])
    cfg.setdefault("ativo", "")
    return cfg


def gravar(pasta_dados, cfg):
    _gravar_json(os.path.join(pasta_dados, "config.json"), cfg)


def ler_segredos(pasta_dados):
    return _ler_json(os.path.join(pasta_dados, "segredos.json"), {})


def gravar_segredos(pasta_dados, segredos):
    _gravar_json(os.path.join(pasta_dados, "segredos.json"), segredos)


def mascarar(chave):
    """Mostra o suficiente para reconhecer a chave, nunca ela inteira."""
    texto = str(chave or "")
    if not texto:
        return ""
    if len(texto) <= 8:
        return "•" * len(texto)
    return "%s%s%s" % (texto[:3], "•" * (len(texto) - 7), texto[-4:])


def publico(pasta_dados, cfg=None, segredos=None):
    cfg = cfg or ler(pasta_dados)
    segredos = segredos if segredos is not None else ler_segredos(pasta_dados)
    itens = []
    for provedor in cfg.get("provedores", []):
        chave = segredos.get(provedor.get("id"), "")
        itens.append({
            "id": provedor.get("id"),
            "nome": provedor.get("nome", ""),
            "base_url": provedor.get("base_url", ""),
            "modelo": provedor.get("modelo", ""),
            "tem_chave": bool(chave),
            "chave": mascarar(chave),
        })
    agente = dict(AGENTE_PADRAO)
    agente.update(cfg.get("agente") or {})
    return {"ativo": cfg.get("ativo", ""), "provedores": itens, "agente": agente}


def achar(pasta_dados, ident):
    for provedor in ler(pasta_dados).get("provedores", []):
        if provedor.get("id") == ident:
            return provedor
    return None


def salvar_provedor(pasta_dados, corpo):
    """Cria ou atualiza um provedor. Devolve o id."""
    nome = str(corpo.get("nome") or "").strip()
    base_url = str(corpo.get("base_url") or "").strip().rstrip("/")
    modelo = str(corpo.get("modelo") or "").strip()
    if not nome:
        raise ValueError("de um nome ao provedor")
    if not base_url.startswith(("http://", "https://")):
        raise ValueError("base_url deve comecar com http:// ou https://")

    cfg = ler(pasta_dados)
    segredos = ler_segredos(pasta_dados)
    ident = str(corpo.get("id") or "").strip() or id_de(nome)
    lista = cfg["provedores"]
    existente = next((p for p in lista if p.get("id") == ident), None)
    registro = {"id": ident, "nome": nome, "base_url": base_url, "modelo": modelo}
    if existente is None:
        lista.append(registro)
    else:
        existente.update(registro)

    chave = corpo.get("chave")
    if isinstance(chave, str) and chave.strip():
        segredos[ident] = chave.strip()
        gravar_segredos(pasta_dados, segredos)
    if not cfg.get("ativo"):
        cfg["ativo"] = ident
    gravar(pasta_dados, cfg)
    return ident


def remover_provedor(pasta_dados, ident):
    cfg = ler(pasta_dados)
    antes = len(cfg["provedores"])
    cfg["provedores"] = [p for p in cfg["provedores"] if p.get("id") != ident]
    if len(cfg["provedores"]) == antes:
        raise FileNotFoundError("provedor nao encontrado: " + str(ident))
    if cfg.get("ativo") == ident:
        cfg["ativo"] = cfg["provedores"][0]["id"] if cfg["provedores"] else ""
    gravar(pasta_dados, cfg)
    segredos = ler_segredos(pasta_dados)
    if ident in segredos:
        segredos.pop(ident)
        gravar_segredos(pasta_dados, segredos)
    return cfg.get("ativo", "")


def definir_ativo(pasta_dados, ident):
    if achar(pasta_dados, ident) is None:
        raise FileNotFoundError("provedor nao encontrado: " + str(ident))
    cfg = ler(pasta_dados)
    cfg["ativo"] = ident
    gravar(pasta_dados, cfg)
    return ident


def chave(pasta_dados, ident):
    return ler_segredos(pasta_dados).get(ident, "")


def salvar_agente(pasta_dados, corpo):
    """Instruções extras e limite de rodadas do agente."""
    cfg = ler(pasta_dados)
    atual = dict(AGENTE_PADRAO)
    atual.update(cfg.get("agente") or {})
    if "instrucoes" in corpo:
        atual["instrucoes"] = str(corpo.get("instrucoes") or "")[:4000]
    if "max_rodadas" in corpo:
        try:
            atual["max_rodadas"] = max(1, min(12, int(corpo.get("max_rodadas"))))
        except (TypeError, ValueError):
            raise ValueError("max_rodadas deve ser um numero de 1 a 12")
    cfg["agente"] = atual
    gravar(pasta_dados, cfg)
    return atual
