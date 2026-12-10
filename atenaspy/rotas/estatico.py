"""Rotas do F0: serve www/ e /api/ping, sempre atrás do token.

O token pode chegar por três vias:
  - query `?t=...` (é o que a WebView recebe ao abrir), que também deixa um
    cookie HttpOnly para as requisições seguintes;
  - cabeçalho `X-Atenas-Token` (scripts e curl);
  - cookie `atenas_token` (o caso normal depois do primeiro acesso).
"""

import json
import mimetypes
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from atenaspy import __version__
from atenaspy.nucleo.seguranca import token_confere

NOME_COOKIE = "atenas_token"
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
}


class Handler(BaseHTTPRequestHandler):
    raiz_www = ""
    token = ""
    server_version = "Atenas/" + __version__

    def log_message(self, formato, *args):
        print("[atenas] " + (formato % args))

    def _token_recebido(self, consulta):
        """Devolve (token, veio_por_query)."""
        if consulta.get("t"):
            return consulta["t"][0], True
        cabecalho = self.headers.get("X-Atenas-Token")
        if cabecalho:
            return cabecalho, False
        for parte in (self.headers.get("Cookie") or "").split(";"):
            chave, _, valor = parte.strip().partition("=")
            if chave == NOME_COOKIE:
                return valor, False
        return "", False

    def _responder(self, codigo, corpo, tipo, extras=()):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for chave, valor in extras:
            self.send_header(chave, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        partes = urllib.parse.urlsplit(self.path)
        consulta = urllib.parse.parse_qs(partes.query)
        recebido, por_query = self._token_recebido(consulta)
        if not token_confere(recebido, self.token):
            self._responder(403, b"403 token invalido", "text/plain; charset=utf-8")
            return
        extras = []
        if por_query:
            extras.append((
                "Set-Cookie",
                "%s=%s; HttpOnly; SameSite=Lax; Path=/" % (NOME_COOKIE, self.token),
            ))

        rota = partes.path
        if rota == "/api/ping":
            corpo = json.dumps({
                "ok": True,
                "app": "atenas",
                "versao": __version__,
                "porta": self.server.server_address[1],
            }).encode("utf-8")
            self._responder(200, corpo, "application/json; charset=utf-8", extras)
            return

        if rota in ("", "/"):
            rota = "/index.html"
        raiz = os.path.realpath(self.raiz_www)
        pedido = urllib.parse.unquote(rota).lstrip("/")
        alvo = os.path.realpath(os.path.join(raiz, pedido))
        if alvo != raiz and not alvo.startswith(raiz + os.sep):
            self._responder(404, b"404", "text/plain; charset=utf-8")
            return
        if not os.path.isfile(alvo):
            self._responder(404, b"404", "text/plain; charset=utf-8")
            return

        ext = os.path.splitext(alvo)[1].lower()
        tipo = TIPOS.get(ext) or mimetypes.guess_type(alvo)[0] or "application/octet-stream"
        with open(alvo, "rb") as f:
            corpo = f.read()
        self._responder(200, corpo, tipo, extras)


def criar_servidor(host, porta, raiz_www, token):
    """ThreadingHTTPServer com o handler já ligado a www/ e ao token."""
    classe = type("HandlerAtenas", (Handler,), {"raiz_www": raiz_www, "token": token})
    servidor = ThreadingHTTPServer((host, porta), classe)
    servidor.daemon_threads = True
    return servidor
