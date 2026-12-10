"""Sessões de conversa, no mesmo espírito do UruChat.

dados/sessoes/<id>/meta.json      id, titulo, criada, atualizada, provedor, modelo
dados/sessoes/<id>/mensagens.jsonl uma mensagem JSON por linha

O id é `s_<milissegundos>` e é validado antes de virar caminho, para que a
interface não consiga apontar para fora de dados/sessoes.
"""

import json
import os
import re
import shutil
import time

PADRAO_ID = re.compile(r"^s_[0-9]{10,20}$")
TITULO_MAX = 60


def _raiz(pasta_dados):
    return os.path.join(pasta_dados, "sessoes")


def _pasta(pasta_dados, ident):
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de sessao invalido: " + str(ident))
    return os.path.join(_raiz(pasta_dados), ident)


def _ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else dict(padrao)
    except (OSError, ValueError):
        return dict(padrao)


def _gravar_json(caminho, dados):
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
    os.replace(temporario, caminho)


def novo_id():
    return "s_%d" % int(time.time() * 1000)


def criar(pasta_dados, titulo=""):
    raiz = _raiz(pasta_dados)
    os.makedirs(raiz, exist_ok=True)
    ident = novo_id()
    while os.path.isdir(os.path.join(raiz, ident)):
        time.sleep(0.002)
        ident = novo_id()
    os.makedirs(os.path.join(raiz, ident))
    agora = time.time()
    meta = {
        "id": ident,
        "titulo": (titulo or "nova conversa").strip()[:TITULO_MAX],
        "criada": agora,
        "atualizada": agora,
        "provedor": "",
        "modelo": "",
    }
    _gravar_json(os.path.join(raiz, ident, "meta.json"), meta)
    return meta


def listar(pasta_dados):
    raiz = _raiz(pasta_dados)
    if not os.path.isdir(raiz):
        return []
    itens = []
    for nome in os.listdir(raiz):
        if not PADRAO_ID.match(nome):
            continue
        meta = _ler_json(os.path.join(raiz, nome, "meta.json"), {"id": nome})
        meta.setdefault("id", nome)
        itens.append({
            "id": meta["id"],
            "titulo": meta.get("titulo", ""),
            "atualizada": meta.get("atualizada", 0),
            "provedor": meta.get("provedor", ""),
            "modelo": meta.get("modelo", ""),
        })
    itens.sort(key=lambda item: item["atualizada"] or 0, reverse=True)
    return itens


def meta(pasta_dados, ident):
    caminho = os.path.join(_pasta(pasta_dados, ident), "meta.json")
    if not os.path.isfile(caminho):
        raise FileNotFoundError("sessao nao encontrada: " + str(ident))
    return _ler_json(caminho, {"id": ident})


def atualizar_meta(pasta_dados, ident, **campos):
    caminho = os.path.join(_pasta(pasta_dados, ident), "meta.json")
    dados = meta(pasta_dados, ident)
    for chave, valor in campos.items():
        dados[chave] = valor
    dados["atualizada"] = time.time()
    _gravar_json(caminho, dados)
    return dados


def ler(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    dados = meta(pasta_dados, ident)
    mensagens = []
    caminho = os.path.join(pasta, "mensagens.jsonl")
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            for linha in arquivo:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    mensagens.append(json.loads(linha))
                except ValueError:
                    continue
    except OSError:
        pass
    return {"meta": dados, "mensagens": mensagens}


def anexar(pasta_dados, ident, mensagem):
    if not isinstance(mensagem, dict) or not mensagem.get("role"):
        raise ValueError("mensagem precisa de 'role'")
    pasta = _pasta(pasta_dados, ident)
    dados = meta(pasta_dados, ident)
    with open(os.path.join(pasta, "mensagens.jsonl"), "a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(mensagem, ensure_ascii=False) + "\n")
    campos = {"atualizada": time.time()}
    if dados.get("titulo") in ("", "nova conversa") and mensagem.get("role") == "user":
        texto = str(mensagem.get("content") or "").strip().replace("\n", " ")
        if texto:
            campos["titulo"] = texto[:TITULO_MAX]
    return atualizar_meta(pasta_dados, ident, **campos)


def limpar(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    mensagens = os.path.join(pasta, "mensagens.jsonl")
    if os.path.isfile(mensagens):
        os.remove(mensagens)
    return atualizar_meta(pasta_dados, ident, titulo="nova conversa")


def renomear(pasta_dados, ident, titulo):
    limpo = str(titulo or "").strip()[:TITULO_MAX]
    if not limpo:
        raise ValueError("titulo vazio")
    return atualizar_meta(pasta_dados, ident, titulo=limpo)


def apagar(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    if not os.path.isdir(pasta):
        raise FileNotFoundError("sessao nao encontrada: " + str(ident))
    shutil.rmtree(pasta)
    return {"apagada": ident}
