import logging

logger = logging.getLogger(__name__)
"""Streaming da API do provedor (SSE), no formato do UruChat.

O texto chega picotado; as tool_calls também, identificadas por `index` e
remontadas aqui. O consumidor recebe eventos:
    {"tipo": "delta", "texto": ...}
    {"tipo": "raciocinio", "texto": ...}   só quando o provedor manda
    {"tipo": "fim", "mensagem": {...}, "uso": {...}}
"""

import json
import urllib.error
import urllib.request

from atenaspy.nucleo import conexao, tls

PRAZO = 180
# Esforço de raciocínio da regra Raciocínio -> nome que o OpenRouter entende.
ESFORCO = {"baixo": "low"}


def _erro_http(erro):
    detalhe = ""
    try:
        detalhe = erro.read().decode("utf-8", "replace")[:300]
    except Exception as exc:  # noqa: BLE001 - leitura de stderr e best-effort
        logger.debug("falha ao ler stderr: %s", exc)
    if erro.code in (401, 403):
        return f"chave recusada (HTTP {erro.code}): {detalhe}"
    if erro.code == 429:
        return f"limite de uso do provedor (HTTP 429): {detalhe}"
    return f"HTTP {erro.code}: {detalhe}"


def _quer_pensamento(provedor, pensamento=None):
    """Raciocínio ligado? A intenção do agente (regra Raciocínio) vale sobre o botão do provedor."""
    if pensamento and "ligado" in pensamento:
        return bool(pensamento["ligado"])
    return provedor.get("pensamento") is not False


def _corpo(alvo, mensagens, ferramentas, escolha="auto", pensamento=None):
    """Corpo da requisição, com os campos do cartão do provedor."""
    provedor = alvo["provedor"]
    corpo = {
        "model": alvo["modelo"],
        "messages": mensagens,
        "stream": provedor.get("stream") is not False,
        "max_tokens": provedor.get("max_tokens") or 8192,
    }
    if not corpo["stream"]:
        corpo.pop("stream")
    temperatura = provedor.get("temperatura")
    if temperatura is not None:
        corpo["temperature"] = temperatura
    # O botão Raciocínio das Configurações vale para a requisição, nos dois
    # sentidos. Na DeepSeek, omitir `thinking` não desliga um modelo que pensa
    # por padrão, então o desligado vai explícito. Sem formato no cartão,
    # nada é enviado: ali o botão só esconde o raciocínio na tela.
    quer_pensamento = _quer_pensamento(provedor, pensamento)
    formato = provedor.get("formato_pensamento")
    if formato == "deepseek":
        corpo["thinking"] = {"type": "enabled" if quer_pensamento else "disabled"}
    elif formato == "openrouter":
        esforco = ESFORCO.get((pensamento or {}).get("esforco")) if quer_pensamento else None
        corpo["reasoning"] = {"effort": esforco} if esforco else {"enabled": quer_pensamento}
    if ferramentas:
        corpo["tools"] = ferramentas
        corpo["tool_choice"] = escolha
    return corpo


def _raciocinio(bloco):
    """Raciocínio que alguns provedores mandam junto do texto.

    A DeepSeek usa `reasoning_content`; o OpenRouter usa `reasoning`.
    Isto não entra no histórico: é mostrado na tela e descartado.
    """
    if not isinstance(bloco, dict):
        return ""
    pedaco = bloco.get("reasoning_content") or bloco.get("reasoning") or ""
    return pedaco if isinstance(pedaco, str) else ""


def conversar(alvo, mensagens, ferramentas=None, prazo=PRAZO, escolha="auto",
              ao_evento=None, cancelado=None, pensamento=None):
    """Gerador de eventos. `alvo` vem de config.resolver_modelo().

    `pensamento` ({"ligado", "esforco"}) vem da regra Raciocínio do agente e vale
    sobre o botão do provedor, só neste agente.

    Falha de conexao nao encerra o turno: emite eventos de reconexao para a
    tela (ver conexao.abrir) e so levanta ErroDeConexao depois das tentativas.
    """
    provedor = alvo["provedor"]
    host = conexao.host_de(provedor.get("url", ""))
    if provedor.get("tipo") == "anthropic":
        raise ValueError("conversa com a Anthropic ainda nao implementada neste app")
    corpo = _corpo(alvo, mensagens, ferramentas, escolha, pensamento)
    # Mesmo que o provedor mande raciocínio sem ter sido pedido, com o botão
    # desligado ele não vira evento: nada aparece na tela.
    quer_pensamento = _quer_pensamento(provedor, pensamento)
    pedido = urllib.request.Request(
        provedor["url"].rstrip("/") + "/chat/completions",
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + alvo["chave"],
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
    )
    # Falha de rede aqui abre a janela de reconexao na tela: 20 tentativas,
    # uma a cada 10s, com o host do provedor deste turno. HTTPError nao entra
    # (e resposta do servidor, nao falta de conexao).
    try:
        resposta = conexao.abrir(pedido, host, prazo,
                                 ao_evento=ao_evento, cancelado=cancelado)
    except urllib.error.HTTPError as erro:
        raise ValueError(_erro_http(erro))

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
            pensamento = _raciocinio(mensagem) if quer_pensamento else ""
            if pensamento:
                yield {"tipo": "raciocinio", "texto": pensamento}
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
                pensamento = _raciocinio(delta) if quer_pensamento else ""
                if pensamento:
                    yield {"tipo": "raciocinio", "texto": pensamento}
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
