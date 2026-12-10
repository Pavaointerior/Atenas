"""Conversa com o provedor de API cadastrado (OpenAI-compatível).

Só o necessário para a interface: descobrir modelos e testar a chave. A
chamada de chat fica no F3, em cima destas mesmas funções.
"""

import json
import urllib.error
import urllib.request

from atenaspy.nucleo import config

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
    with urllib.request.urlopen(pedido, timeout=prazo) as resposta:
        bruto = resposta.read()
        return json.loads(bruto.decode("utf-8", "replace") or "{}")


def modelos(pasta_dados, ident):
    """GET {base_url}/models. Devolve (ok, lista_de_ids, mensagem)."""
    provedor = config.achar(pasta_dados, ident)
    if provedor is None:
        return False, [], "provedor nao encontrado: " + str(ident)
    chave = config.chave(pasta_dados, ident)
    if not chave:
        return False, [], "provedor sem chave cadastrada"
    try:
        dados = _requisitar(provedor["base_url"], chave)
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", "replace")[:300]
        if erro.code in (401, 403):
            return False, [], "chave recusada (HTTP %d): %s" % (erro.code, detalhe)
        return False, [], "HTTP %d: %s" % (erro.code, detalhe)
    except urllib.error.URLError as erro:
        return False, [], "nao consegui conectar: %s" % erro.reason
    except (TimeoutError, OSError) as erro:
        return False, [], "falha de rede: %s" % erro
    except ValueError:
        return False, [], "a resposta nao e JSON valido"
    itens = dados.get("data") if isinstance(dados, dict) else None
    if not isinstance(itens, list):
        return False, [], "resposta sem campo 'data' (nao parece /models)"
    ids = [i.get("id") for i in itens if isinstance(i, dict) and i.get("id")]
    return True, sorted(ids), ""
