"""Configuração do Atenas: provedores, modelos e o modelo em uso.

Mesmo esquema do UruChat. `dados/config.json` guarda os cartões de provedor
(sem chave); `dados/segredos.json` (600) guarda a chave de cada um.

Um provedor tem: id, nome, tipo (openai|anthropic), url, modelos, max_tokens,
contexto, formato, esforcos ({modelo: nivel}), temperatura e stream. O `stream`
é tri-estado: None herda, True e False forçam.
"""

import copy
import json
import os
import re

from atenaspy import provedores

CFG_PADRAO = {"modelo": "", "provedores": []}

PROVEDOR_PADRAO = {
    "id": "", "nome": "", "tipo": "openai", "url": "", "modelos": [],
    "max_tokens": 8192, "contexto": 128000,
    "formato": "auto", "esforcos": {}, "devolver_raciocinio": False, "temperatura": None, "stream": None,
}
TIPOS = ("openai", "anthropic")


# ---------- arquivos ----------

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


# ---------- normalização ----------

def id_de(nome):
    return re.sub(r"[^a-z0-9]+", "-", str(nome or "").lower()).strip("-")[:30] or "provedor"


def formato_valido(valor):
    texto = str(valor or "").strip().lower()
    return texto if texto in provedores.FORMATOS else "auto"


def temperatura_valida(valor):
    """None = padrão da API; senão 0..2 com duas casas."""
    if valor is None or str(valor).strip() == "":
        return None
    try:
        numero = float(str(valor).replace(",", "."))
    except ValueError:
        return None
    return min(2.0, max(0.0, round(numero, 2)))


def tri_estado(valor):
    """None herda; True liga; False desliga."""
    if valor is None or valor == "" or valor == "herdar":
        return None
    if isinstance(valor, bool):
        return valor
    texto = str(valor).strip().lower()
    if texto in ("1", "true", "ligado", "sim"):
        return True
    if texto in ("0", "false", "desligado", "nao", "não"):
        return False
    return None


def _modelos(valor):
    brutos = valor or []
    if isinstance(brutos, str):
        brutos = re.split(r"[,\n]+", brutos)
    lista = []
    for modelo in brutos:
        modelo = str(modelo).strip()
        if modelo and modelo not in lista:
            lista.append(modelo)
    return lista


def _migrar(provedor):
    """Aceita o formato antigo (base_url/modelo) e completa os padrões."""
    dados = copy.deepcopy(PROVEDOR_PADRAO)
    dados.update({k: v for k, v in provedor.items() if k in PROVEDOR_PADRAO or k == "base_url"})
    if not dados.get("url") and provedor.get("base_url"):
        dados["url"] = str(provedor["base_url"])
    if not dados.get("modelos") and provedor.get("modelo"):
        dados["modelos"] = [str(provedor["modelo"])]
    dados["modelos"] = _modelos(dados.get("modelos"))
    dados["tipo"] = dados.get("tipo") if dados.get("tipo") in TIPOS else "openai"
    dados["id"] = str(dados.get("id") or id_de(dados.get("nome")))
    dados["temperatura"] = temperatura_valida(dados.get("temperatura"))
    dados["stream"] = tri_estado(dados.get("stream"))
    dados["formato"] = formato_valido(dados.get("formato"))
    dados["devolver_raciocinio"] = bool(dados.get("devolver_raciocinio"))
    dados["esforcos"] = dict(dados.get("esforcos") or {})
    dados.pop("base_url", None)
    return dados


# ---------- leitura e gravação ----------

def ler(pasta_dados):
    cfg = _ler_json(os.path.join(pasta_dados, "config.json"), CFG_PADRAO)
    cfg.setdefault("provedores", [])
    cfg.setdefault("modelo", "")
    cfg["provedores"] = [_migrar(p) for p in cfg["provedores"] if isinstance(p, dict)]
    if not cfg.get("modelo"):
        for provedor in cfg["provedores"]:
            if provedor["modelos"]:
                cfg["modelo"] = provedor["id"] + "/" + provedor["modelos"][0]
                break
    return cfg


def gravar(pasta_dados, cfg):
    _gravar_json(os.path.join(pasta_dados, "config.json"), cfg)


def ler_segredos(pasta_dados):
    return _ler_json(os.path.join(pasta_dados, "segredos.json"), {})


def gravar_segredos(pasta_dados, segredos):
    _gravar_json(os.path.join(pasta_dados, "segredos.json"), segredos)


# ---------- chaves ----------

def mascarar(chave):
    texto = str(chave or "")
    if not texto:
        return ""
    if len(texto) <= 8:
        return "•" * len(texto)
    return "{}{}{}".format(texto[:3], "•" * (len(texto) - 7), texto[-4:])


def chave(pasta_dados, ident):
    return ler_segredos(pasta_dados).get(ident, "")


def achar(pasta_dados, ident):
    for provedor in ler(pasta_dados)["provedores"]:
        if provedor["id"] == ident:
            return provedor
    return None


# ---------- visão pública ----------

def publico(pasta_dados, cfg=None, segredos=None):
    cfg = cfg or ler(pasta_dados)
    segredos = segredos if segredos is not None else ler_segredos(pasta_dados)
    itens = []
    for provedor in cfg["provedores"]:
        item = {k: v for k, v in provedor.items()}
        segredo = segredos.get(provedor["id"], "")
        item["formato_usado"] = provedores.de(provedor).NOME
        item["tem_chave"] = bool(segredo)
        item["chave"] = mascarar(segredo)
        itens.append(item)
    return {"modelo": cfg.get("modelo", ""), "provedores": itens}


def modelos_disponiveis(pasta_dados):
    """Pares (valor 'pid/modelo', rótulo 'Nome · modelo') para o select."""
    itens = []
    for provedor in ler(pasta_dados)["provedores"]:
        for modelo in provedor["modelos"]:
            itens.append({
                "valor": provedor["id"] + "/" + modelo,
                "rotulo": provedor["nome"] + " · " + modelo,
            })
    return itens


def resolver_modelo(pasta_dados, alvo=None):
    """Devolve {provedor, modelo, chave} para 'pid/modelo' (ou o padrão)."""
    canonico = str(alvo or ler(pasta_dados).get("modelo") or "").strip()
    if not canonico:
        for provedor in ler(pasta_dados)["provedores"]:
            if provedor["modelos"]:
                canonico = provedor["id"] + "/" + provedor["modelos"][0]
                break
    if not canonico:
        raise ValueError("nenhum modelo em uso: salve um provedor com modelos")
    ident, _, modelo = canonico.partition("/")
    provedor = achar(pasta_dados, ident.strip())
    if provedor is None:
        raise ValueError("provedor do modelo nao existe: " + canonico)
    nome_modelo = modelo.strip() or (provedor["modelos"][0] if provedor["modelos"] else "")
    if not nome_modelo:
        raise ValueError("provedor sem modelos: " + ident)
    if provedor["modelos"] and nome_modelo not in provedor["modelos"]:
        raise ValueError("modelo nao cadastrado no provedor: " + canonico)
    segredo = chave(pasta_dados, ident.strip())
    if not segredo:
        raise ValueError("provedor sem chave cadastrada: " + ident)
    return {"provedor": provedor, "modelo": nome_modelo, "chave": segredo,
            "canonico": ident.strip() + "/" + nome_modelo}


# ---------- esforço por modelo ----------

def definir_esforco(pasta_dados, canonico, nivel):
    """Guarda o esforço do modelo no cartão ("" volta ao padrão da API)."""
    ident, _, modelo = str(canonico or "").partition("/")
    cfg = ler(pasta_dados)
    provedor = next((p for p in cfg["provedores"] if p["id"] == ident), None)
    if provedor is None or modelo not in provedor["modelos"]:
        raise ValueError("modelo nao cadastrado: " + str(canonico))
    nivel = str(nivel or "")
    if nivel and nivel not in provedores.de(provedor).niveis(modelo):
        raise ValueError("este modelo nao aceita o esforco: " + nivel)
    provedor["esforcos"].pop(modelo, None)
    if nivel:
        provedor["esforcos"][modelo] = nivel
    gravar(pasta_dados, cfg)
    return nivel


# ---------- salvar / remover provedor ----------

def _id_livre(lista, base, ignorar=None):
    usados = {p["id"] for p in lista if p is not ignorar}
    ident, n = base, 2
    while ident in usados:
        ident, n = f"{base}-{n}", n + 1
    return ident


def _mover_modelo(modelo, de, para):
    prefixo = de + "/"
    return para + "/" + modelo[len(prefixo):] if str(modelo).startswith(prefixo) else modelo


def salvar_provedor(pasta_dados, corpo):
    """Cria, atualiza ou remove (acao='remover'). Levanta ValueError com o motivo."""
    cfg = ler(pasta_dados)
    segredos = ler_segredos(pasta_dados)
    lista = cfg["provedores"]
    ident = str(corpo.get("id") or "").strip().lower()

    if str(corpo.get("acao") or "salvar") == "remover":
        if not any(p["id"] == ident for p in lista):
            raise FileNotFoundError("provedor nao encontrado: " + ident)
        cfg["provedores"] = [p for p in lista if p["id"] != ident]
        if cfg.get("modelo", "").startswith(ident + "/"):
            cfg["modelo"] = ""
        gravar(pasta_dados, cfg)
        if ident in segredos:
            segredos.pop(ident)
            gravar_segredos(pasta_dados, segredos)
        return {"ok": True, "provedores": publico(pasta_dados)["provedores"]}

    nome = str(corpo.get("nome") or "").strip()
    tipo = "anthropic" if corpo.get("tipo") == "anthropic" else "openai"
    url = str(corpo.get("url") or corpo.get("base_url") or "").strip().rstrip("/")
    modelos = _modelos(corpo.get("modelos"))
    if corpo.get("modelo") and not modelos:
        modelos = _modelos(corpo.get("modelo"))
    if not nome:
        raise ValueError("de um nome ao provedor")
    if tipo == "openai" and not url:
        raise ValueError("informe o endereco (URL) da API")
    if not url.startswith(("http://", "https://")):
        raise ValueError("a URL deve comecar com http:// ou https://")
    if not modelos:
        raise ValueError("informe ao menos um modelo")
    try:
        max_tokens = max(0, int(corpo.get("max_tokens") or 8192))
        contexto = max(1000, int(corpo.get("contexto") or 128000))
    except (TypeError, ValueError):
        raise ValueError("maximo de tokens e contexto precisam ser numeros")

    atual = next((p for p in lista if p["id"] == ident), None) if ident else None
    id_velho = ""
    if atual is None:
        novo_id = _id_livre(lista, id_de(nome))
        atual = {"id": novo_id}
        lista.append(atual)
    else:
        novo_id = _id_livre(lista, id_de(nome), ignorar=atual)
        if novo_id != atual["id"]:
            id_velho = atual["id"]
            atual["id"] = novo_id

    atual.update({
        "nome": nome, "tipo": tipo, "url": url, "modelos": modelos,
        "max_tokens": max_tokens, "contexto": contexto,
        "formato": formato_valido(corpo.get("formato")),
        "devolver_raciocinio": bool(corpo.get("devolver_raciocinio")),
        "esforcos": {m: n for m, n in (atual.get("esforcos") or {}).items() if m in modelos},
        "temperatura": temperatura_valida(corpo.get("temperatura")),
        "stream": tri_estado(corpo.get("stream")),
    })

    nova_chave = str(corpo.get("chave") or "").strip()
    if nova_chave:
        segredos[atual["id"]] = nova_chave
        gravar_segredos(pasta_dados, segredos)
    if id_velho and nova_chave == "" and id_velho in segredos:
        segredos[atual["id"]] = segredos.pop(id_velho)
        gravar_segredos(pasta_dados, segredos)

    if id_velho and cfg.get("modelo", "").startswith(id_velho + "/"):
        cfg["modelo"] = _mover_modelo(cfg["modelo"], id_velho, atual["id"])
    if not cfg.get("modelo") and modelos:
        cfg["modelo"] = atual["id"] + "/" + modelos[0]
    gravar(pasta_dados, cfg)
    return {"ok": True, "provedores": publico(pasta_dados)["provedores"]}


def remover_provedor(pasta_dados, ident):
    return salvar_provedor(pasta_dados, {"acao": "remover", "id": ident})


def definir_modelo(pasta_dados, canonico):
    """Troca o modelo em uso, validando que ele existe."""
    alvo = str(canonico or "").strip()
    if not alvo:
        raise ValueError("informe o modelo")
    resolver_modelo(pasta_dados, alvo)
    cfg = ler(pasta_dados)
    cfg["modelo"] = alvo
    gravar(pasta_dados, cfg)
    return alvo
