"""Descobrir os modelos de um provedor (GET {url}/models, tipo OpenAI)."""

import json
import socket
import urllib.error
import urllib.request

from atenaspy.nucleo import config, conexao, tls

PRAZO = 15


def _requisitar(url, chave, caminho="/models", prazo=PRAZO):
    pedido = urllib.request.Request(
        url.rstrip("/") + caminho,
        headers={
            "Authorization": "Bearer " + chave,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(pedido, timeout=prazo, context=tls.contexto()) as resposta:
        bruto = resposta.read()
        return json.loads(bruto.decode("utf-8", "replace") or "{}")


def modelos(pasta_dados, ident):
    """Devolve (ok, lista_de_ids, mensagem). Não altera o cartão."""
    provedor = config.achar(pasta_dados, ident)
    if provedor is None:
        return False, [], "provedor nao encontrado: " + str(ident)
    if provedor.get("tipo") == "anthropic":
        return False, [], ("a API da Anthropic nao lista modelos: "
                           "cadastre os modelos no cartao")
    chave = config.chave(pasta_dados, ident)
    if not chave:
        return False, [], "provedor sem chave cadastrada"
    try:
        dados = _requisitar(provedor["url"], chave)
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", "replace")[:300]
        if erro.code in (401, 403):
            return False, [], f"chave recusada (HTTP {erro.code}): {detalhe}"
        return False, [], f"HTTP {erro.code}: {detalhe}"
    except (urllib.error.URLError, socket.gaierror, ConnectionError,
            TimeoutError, OSError) as erro:
        falha = conexao.classificar(erro)
        if falha is None:
            return False, [], f"falha de rede: {erro}"
        falha.host = conexao.host_de(provedor["url"])
        return False, [], str(falha)
    except ValueError:
        return False, [], "a resposta nao e JSON valido"
    itens = dados.get("data") if isinstance(dados, dict) else None
    if not isinstance(itens, list):
        return False, [], "resposta sem campo 'data' (nao parece /models)"
    ids = [i.get("id") for i in itens if isinstance(i, dict) and i.get("id")]
    return True, sorted(ids), ""


def testar(pasta_dados, ident, modelo=""):
    """Testa o provedor de verdade e devolve o que falhou, etapa por etapa.

    Etapa 1: GET /models (valida URL e chave).
    Etapa 2: POST /chat/completions com "ping" e 1 token (valida o modelo).
    """
    from atenaspy.nucleo import stream

    provedor = config.achar(pasta_dados, ident)
    if provedor is None:
        raise ValueError("provedor nao encontrado: " + str(ident))
    if not config.chave(pasta_dados, ident):
        raise ValueError("provedor sem chave cadastrada")

    etapas = []
    ok_models, lista, mensagem = modelos(pasta_dados, ident)
    etapas.append({
        "etapa": "GET /models",
        "ok": ok_models,
        "detalhe": mensagem if not ok_models else "%d modelos" % len(lista),
    })

    nome_modelo = str(modelo or "").strip()
    if "/" in nome_modelo:
        nome_modelo = nome_modelo.split("/", 1)[1]
    if not nome_modelo:
        nome_modelo = (provedor.get("modelos") or [""])[0]
    if not nome_modelo:
        etapas.append({"etapa": "POST /chat/completions", "ok": False,
                       "detalhe": "nenhum modelo cadastrado no cartao"})
        return {"ok": False, "etapas": etapas,
                "sugestao": "cadastre ao menos um modelo e salve"}

    alvo = {"provedor": provedor, "modelo": nome_modelo,
            "chave": config.chave(pasta_dados, ident),
            "canonico": ident + "/" + nome_modelo}
    try:
        eventos = list(stream.conversar(
            alvo, [{"role": "user", "content": "ping"}], None, prazo=30))
        final = eventos[-1]
        texto = (final["mensagem"].get("content") or "").strip()
        etapas.append({
            "etapa": "POST /chat/completions",
            "ok": True,
            "detalhe": ("resposta: " + texto[:80]) if texto else "respondeu sem texto",
        })
    except Exception as erro:  # a mensagem é o diagnóstico que faltava  # noqa: BLE001 - borda do sistema: falha isolada nao deve derrubar o processo
        etapas.append({"etapa": "POST /chat/completions", "ok": False,
                       "detalhe": str(erro)})

    falhou = [e for e in etapas if not e["ok"]]
    sugestao = ""
    if falhou:
        detalhe = " ".join(e["detalhe"] for e in falhou)
        if "401" in detalhe or "403" in detalhe or "chave recusada" in detalhe.lower():
            sugestao = "a chave foi recusada: confira se ela e do provedor certo e se tem saldo"
        elif "404" in detalhe:
            sugestao = "endereco ou modelo inexistente: confira a URL base (termina em /v1?) e o nome do modelo"
        elif "certificate" in detalhe.lower() or "certifi" in detalhe.lower():
            sugestao = "falha de certificado TLS: instale esta versao que usa os CA do Android"
        elif "429" in detalhe:
            sugestao = "limite de uso do provedor: espere um pouco"
        elif "model" in detalhe.lower():
            sugestao = "o modelo nao foi aceito: use Descobrir modelos e escolha um da lista"
        else:
            sugestao = "veja o detalhe acima e o log no Backend"
    return {"ok": not falhou, "etapas": etapas, "sugestao": sugestao,
            "modelo": nome_modelo}
