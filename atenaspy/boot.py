"""Servidor mínimo da tela de boot (só existe no APK).

No APK o servidor principal não sobe junto com o processo: primeiro a WebView
carrega `_boot.html`, que é servida por este HTTP mínimo. Quando o usuário
aperta "Subir servidor", `/api/subir` sobe o servidor principal e manda a
WebView carregar a URL com token.

Por que um servidor e não `file://`: a página precisa de uma origem HTTP para
falar com o Python. Sem isso o `fetch` é bloqueado pelo WebView.
"""

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

logger = logging.getLogger(__name__)

HOST = "127.0.0.1"
# Mesma porta do `p4a.port` do buildozer.spec: o bootstrap webview carrega a
# `_load.html` e so troca de pagina quando alguem responde nessa porta.
# Servindo a tela de boot aqui, ela entra sozinha — sem depender do
# `PythonActivity.loadUrl`, que na segunda abertura do app nao surtia efeito
# e deixava a tela de carregamento (verde e vazia) presa na frente.
PORTA_BOOT = 5002
NOME_PAGINA = "_boot.html"


class HandlerBoot(BaseHTTPRequestHandler):
    """Serve apenas a tela de boot e a rota que sobe o servidor principal."""

    pagina = b""
    ao_subir = None
    server_version = "AtenasBoot"

    def log_message(self, formato, *args):
        logger.info(formato, *args)

    def _responder(self, codigo, corpo, tipo):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path == "/api/voz-pedido":
            from atenaspy.nucleo import escuta

            corpo = json.dumps({"pedido": escuta.tem_pedido()}).encode("utf-8")
            self._responder(200, corpo, "application/json; charset=utf-8")
            return
        if self.path in ("/", "/" + NOME_PAGINA):
            self._responder(200, self.pagina, "text/html; charset=utf-8")
            return
        self._responder(404, b"404", "text/plain; charset=utf-8")

    def do_POST(self):
        if self.path != "/api/subir":
            self._responder(404, b"404", "text/plain; charset=utf-8")
            return
        try:
            url = self.ao_subir()
        except Exception as erro:  # borda do sistema: devolve o erro à tela
            logger.exception("nao consegui subir o servidor")
            corpo = json.dumps({"erro": str(erro)}).encode("utf-8")
            self._responder(500, corpo, "application/json; charset=utf-8")
            return
        corpo = json.dumps({"ok": True, "url": url}).encode("utf-8")
        self._responder(200, corpo, "application/json; charset=utf-8")


def pagina(caminho):
    """Lê a tela de boot do disco (asset do APK)."""
    with open(caminho, "rb") as arquivo:
        return arquivo.read()


def criar(caminho_pagina, ao_subir, porta=PORTA_BOOT, host=HOST):
    """Monta o servidor de boot; `ao_subir()` devolve a URL do app."""
    classe = type("HandlerAtenasBoot", (HandlerBoot,), {
        "pagina": pagina(caminho_pagina),
        "ao_subir": staticmethod(ao_subir),
    })
    servidor = ThreadingHTTPServer((host, porta), classe)
    servidor.daemon_threads = True
    return servidor


def subir_em_thread(servidor):
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor
