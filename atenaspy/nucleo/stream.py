"""Streaming da API do provedor (SSE), no formato do UruChat.

O texto chega picotado; as tool_calls também, identificadas por `index` e
remontadas aqui. O consumidor recebe eventos:
    {"tipo": "delta", "texto": ...}
    {"tipo": "fim", "mensagem": {...}, "uso": {...}}
"""

import json
import urllib.error
import urllib.request

from atenaspy.nucleo import tls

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


def _corpo(alvo, mensagens, ferramentas):
    """Corpo da requisição, com os campos do cartão do provedor."""
    provedor = alvo["provedor"]
    corpo = {
        "model": alvo["modelo"],
        "messages": mensagens,
        "stream": True if provedor.get("stream") is not False else False,
        "max_tokens": provedor.get("max_tokens") or 8192,
    }
    if not corpo["stream"]:
        corpo.pop("stream")
    temperatura = provedor.get("temperatura")
    if temperatura is not None:
        corpo["temperature"] = temperatura
    if provedor.get("pensamento") and provedor.get("formato_pensamento") == "deepseek":
        corpo["thinking"] = {"type": "enabled"}
    if provedor.get("pensamento") and provedor.get("formato_pensamento") == "openrouter":
        corpo["reasoning"] = {"enabled": True}
    if ferramentas:
        corpo["tools"] = ferramentas
        corpo["tool_choice"] = "auto"
    return corpo


def conversar(alvo, mensagens, ferramentas=None, prazo=PRAZO):
    """Gerador de eventos. `alvo` vem de config.resolver_modelo()."""
    provedor = alvo["provedor"]
    if provedor.get("tipo") == "anthropic":
        raise ValueError("conversa com a Anthropic ainda nao implementada neste app")
    corpo = _corpo(alvo, mensagens, ferramentas)
    pedido = urllib.request.Request(
        provedor["url"].rstrip("/") + "/chat/completions",
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + alvo["chave"],
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
    )
    try:
        resposta = urllib.request.urlopen(pedido, timeout=prazo, context=tls.contexto())
    except urllib.error.HTTPError as erro:
        raise ValueError(_erro_http(erro))
    except urllib.error.URLError as erro:
        raise ValueError("nao consegui conectar: %s" % erro.reason)

    conteudo = ""
    uso = {}
    chamadas = {}
    motivo = ""
    sem_stream = not corpo.get("stream")
    with resposta:
        if sem_stream:
            bruto = json.loads(resposta.read().decode("utf-8", "replace") or "{}")
            escolha = (bruto.get("choices") or [{}])[0] or {}
            mensagem = escolha.get("message") or {}
            conteudo = mensagem.get("content") or ""
            if conteudo:
                yield {"tipo": "delta", "texto": conteudo}
            if mensagem.get("tool_calls"):
                chamadas = {i: c for i, c in enumerate(mensagem["tool_calls"])}
            motivo = escolha.get("finish_reason") or ""
            uso = bruto.get("usage") or {}
        else:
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
                    alvo_chamada = chamadas.setdefault(
                        indice, {"id": "", "type": "function",
                                 "function": {"name": "", "arguments": ""}})
                    if chamada.get("id"):
                        alvo_chamada["id"] = chamada["id"]
                    funcao = chamada.get("function") or {}
                    if funcao.get("name"):
                        alvo_chamada["function"]["name"] += funcao["name"]
                    if funcao.get("arguments"):
                        alvo_chamada["function"]["arguments"] += funcao["arguments"]

    mensagem = {"role": "assistant", "content": conteudo}
    if chamadas:
        mensagem["tool_calls"] = [chamadas[i] for i in sorted(chamadas)]
    yield {"tipo": "fim", "mensagem": mensagem, "uso": uso, "motivo": motivo}
