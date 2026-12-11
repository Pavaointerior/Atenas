"""Chat do agente com streaming próprio (SSE) e sessões persistentes.

O corpo do pedido é JSON: {"mensagem": "...", "sessao": "s_...", "provedor": "..."}.
A resposta é `text/event-stream`, um JSON por evento:
    {"tipo": "sessao", "id"}      primeira linha, sempre
    {"tipo": "delta", "texto"}    pedaço de resposta
    {"tipo": "chamada", "nome", "argumentos"}   ferramenta pedida
    {"tipo": "resultado", "nome", "resultado"}  retorno da ferramenta
    {"tipo": "fim", "uso"} | {"tipo": "erro", "mensagem"}
"""

import json
import logging

from atenaspy.nucleo import agente, caminhos, sessoes


def sessao_padrao(pasta_dados):
    itens = sessoes.listar(pasta_dados)
    if itens:
        return itens[0]["id"]
    return sessoes.criar(pasta_dados)["id"]


def responder_stream(handler, corpo):
    """Escreve o SSE direto no wfile. Não devolve resposta JSON."""
    pasta = caminhos.dados()
    ident = str(corpo.get("sessao") or "").strip() or sessao_padrao(pasta)

    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Accel-Buffering", "no")
    handler.send_header("Connection", "close")
    handler.end_headers()

    def enviar(evento):
        try:
            handler.wfile.write(
                ("data: " + json.dumps(evento, ensure_ascii=False) + "\n\n").encode("utf-8"))
            handler.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            raise ValueError("a interface fechou a conexao")

    try:
        enviar({"tipo": "sessao", "id": ident})
        agente.responder(pasta, ident, corpo.get("mensagem"), enviar,
                         corpo.get("agente") or "")
    except Exception as erro:
        logging.exception("chat falhou: %s", erro)
        try:
            enviar({"tipo": "erro", "mensagem": str(erro)})
        except Exception:
            pass
    finally:
        handler.close_connection = True


def listar_sessoes(consulta):
    return {"sessoes": sessoes.listar(caminhos.dados())}


def criar_sessao(consulta, corpo):
    return sessoes.criar(caminhos.dados(), corpo.get("titulo") or "")


def abrir_sessao(consulta):
    valores = consulta.get("id") or [""]
    ident = valores[0] if isinstance(valores, list) else str(valores)
    return sessoes.ler(caminhos.dados(), ident)


def editar_sessao(consulta, corpo):
    pasta = caminhos.dados()
    ident = corpo.get("id")
    acao = str(corpo.get("acao") or "renomear")
    if acao == "limpar":
        return sessoes.limpar(pasta, ident)
    return sessoes.renomear(pasta, ident, corpo.get("titulo"))


def apagar_sessao(consulta, corpo):
    return sessoes.apagar(caminhos.dados(), corpo.get("id"))
