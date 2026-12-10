"""Streaming da API do provedor (SSE), no formato do UruChat.

O texto chega picotado; as tool_calls também, identificadas por `index` e
remontadas aqui. O consumidor recebe eventos:
    {"tipo": "delta", "texto": ...}
    {"tipo": "fim", "mensagem": {...}, "uso": {...}}
"""

import json
import urllib.error
import urllib.request

from atenaspy.nucleo import config

PRAZO = 180


def _erro_http(erro):
    detalhe = ""
    try:
        detalhe = erro.read().decode("utf-8", "replace")[:300]
    except Exception:
        pass
    if erro.code in (401, 403):
        return "chave recusada (HTTP %d): %s" % (erro.code, detalhe)
    if erro.code == 429:
        return "limite de uso do provedor (HTTP 429): %s" % detalhe
    return "HTTP %d: %s" % (erro.code, detalhe)


def conversar(pasta_dados, ident, mensagens, ferramentas=None, prazo=PRAZO):
    """Gerador de eventos de uma conversa com o provedor."""
    provedor = config.achar(pasta_dados, ident)
    if provedor is None:
        raise ValueError("provedor nao encontrado: " + str(ident))
    chave = config.chave(pasta_dados, ident)
    if not chave:
        raise ValueError("provedor sem chave cadastrada")
    modelo = provedor.get("modelo") or ""
    if not modelo:
        raise ValueError("provedor sem modelo definido")

    corpo = {"model": modelo, "messages": mensagens, "stream": True}
    if ferramentas:
        corpo["tools"] = ferramentas
        corpo["tool_choice"] = "auto"

    pedido = urllib.request.Request(
        provedor["base_url"].rstrip("/") + "/chat/completions",
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + chave,
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
    )
    try:
        resposta = urllib.request.urlopen(pedido, timeout=prazo)
    except urllib.error.HTTPError as erro:
        raise ValueError(_erro_http(erro))
    except urllib.error.URLError as erro:
        raise ValueError("nao consegui conectar: %s" % erro.reason)

    conteudo = ""
    uso = {}
    chamadas = {}
    motivo = ""
    with resposta:
        for cru in resposta:
            linha = cru.decode("utf-8", "replace").strip()
            if not linha.startswith("data:"):
                continue
            carga = linha[5:].strip()
            if carga == "[DONE]":
                break
            try:
                evento = json.loads(carga)
            except ValueError:
                continue
            if evento.get("usage"):
                uso = evento["usage"]
            escolhas = evento.get("choices") or []
            if not escolhas:
                continue
            escolha = escolhas[0] or {}
            delta = escolha.get("delta") or {}
            motivo = escolha.get("finish_reason") or motivo
            pedaco = delta.get("content") or ""
            if pedaco:
                conteudo += pedaco
                yield {"tipo": "delta", "texto": pedaco}
            for chamada in delta.get("tool_calls") or []:
                indice = int(chamada.get("index") or 0)
                alvo = chamadas.setdefault(
                    indice, {"id": "", "type": "function",
                             "function": {"name": "", "arguments": ""}})
                if chamada.get("id"):
                    alvo["id"] = chamada["id"]
                funcao = chamada.get("function") or {}
                if funcao.get("name"):
                    alvo["function"]["name"] += funcao["name"]
                if funcao.get("arguments"):
                    alvo["function"]["arguments"] += funcao["arguments"]

    mensagem = {"role": "assistant", "content": conteudo}
    if chamadas:
        mensagem["tool_calls"] = [chamadas[i] for i in sorted(chamadas)]
    yield {"tipo": "fim", "mensagem": mensagem, "uso": uso, "motivo": motivo}
