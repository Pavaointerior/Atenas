"""Servidor do Atenas: `www/` estático, `/api/*` e token em toda rota.

O token pode chegar por três vias:
  - query `?t=...` (a WebView recebe isso ao abrir) → também deixa um cookie
    HttpOnly para as requisições seguintes;
  - cabeçalho `X-Atenas-Token` (scripts e curl);
  - cookie `atenas_token` (o caso normal depois do primeiro acesso).

Rotas: ver ROTAS_GET/ROTAS_POST abaixo. Uma rota devolve dicionário (vira
JSON) ou a tupla (codigo, bytes, tipo) quando o corpo não é JSON — é o caso
de /api/baixar.
"""

import json
import logging

logger = logging.getLogger(__name__)
import mimetypes
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar

from atenaspy import __version__
from atenaspy.nucleo import caminhos
from atenaspy.nucleo.seguranca import token_confere
from atenaspy.rotas import (
    anexos,
    arquivos,
    arvore,
    cadastro,
    chat,
    editortexto,
    escuta,
    memoria,
    navegador,
    previa,
    projetos,
    provedores,
    sistema,
    terminal,
    ditado,
    voz,
    voz_agente_cfg,
)

NOME_COOKIE = "atenas_token"
# 12 MB de arquivo em base64 viram ~16 MB de texto; 17 MB deixa folga.
LIMITE_CORPO = 17 * 1024 * 1024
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

    ROTAS_GET: ClassVar[dict] = {
        "/api/arquivos": arquivos.listar,
        "/api/ed/lista": editortexto.listar,
        "/api/ed/ler": editortexto.ler,
        "/api/ed/recentes": editortexto.recentes,
        "/api/ed/formatos": editortexto.formatos,
        "/api/fs/lista": arvore.listar,
        "/api/fs/ler": arvore.ler,
        "/api/fs/baixar": arvore.baixar,
        "/api/previa/atual": previa.atual,
        "/api/arquivo": arquivos.ler,
        "/api/backups": arquivos.backups,
        "/api/baixar": arquivos.baixar,
        "/api/sistema": sistema.sistema,
        "/api/log": sistema.log,
        "/api/recursos": sistema.recursos,
        "/api/provedores": provedores.listar,
        "/api/agentes": cadastro.listar,
        "/api/agentes/obter": cadastro.obter,
        "/api/agentes/catalogo": cadastro.ver_catalogo,
        "/api/projetos": projetos.listar_projetos,
        "/api/ws/projetos": projetos.listar_projetos,
        "/api/sessoes": chat.listar_sessoes,
        "/api/sessao": chat.abrir_sessao,
        "/api/job": chat.ler_job,
        "/api/jobs/ativos": chat.jobs_ativos,
        "/api/modelos": provedores.modelos,
        "/api/nav/estado": navegador.estado,
        "/api/anexo/ver": anexos.ver,
        "/api/memoria": memoria.listar,
        "/api/voz": voz.listar,
        "/api/ditado/estado": ditado.estado,
        "/api/voz/live/estado": voz.live_estado,
        "/api/escuta": escuta.ver,
        "/api/voz-agente": voz_agente_cfg.ver,
    }
    ROTAS_POST: ClassVar[dict] = {
        "/api/arquivo": arquivos.gravar,
        "/api/ed/gravar": editortexto.gravar,
        "/api/ed/apagar": editortexto.excluir,
        "/api/fs/apagar": arvore.apagar,
        "/api/fs/gravar": arvore.gravar,
        "/api/fs/enviar": arvore.enviar,
        "/api/previa": previa.montar,
        "/api/previa/guardar": previa.guardar,
        "/api/apagar": arquivos.apagar,
        "/api/renomear": arquivos.renomear,
        "/api/pasta": arquivos.criar_pasta,
        "/api/enviar": arquivos.enviar,
        "/api/restaurar": arquivos.restaurar,
        "/api/exec": terminal.executar_shell_http,
        "/api/python": terminal.executar_python_http,
        "/api/reiniciar": sistema.reiniciar,
        "/api/limpar-pyc": sistema.limpar_pyc,
        "/api/nav/abrir": navegador.abrir,
        "/api/nav/acao": navegador.acao,
        "/api/nav/modo": navegador.modo,
        "/api/nav/mostrar": navegador.mostrar,
        "/api/nav/esconder": navegador.esconder,
        "/api/subir": sistema.subir,
        "/api/provedores": provedores.salvar,
        "/api/provedores/descobrir": provedores.descobrir,
        "/api/provedores/testar": provedores.testar,
        "/api/provedores/usar": provedores.usar,
        "/api/provedores/esforco": provedores.esforco,
        "/api/agentes/salvar": cadastro.salvar,
        "/api/agentes/apagar": cadastro.apagar,
        "/api/agentes/avisos": cadastro.avisos,
        "/api/agentes/vincular": cadastro.vincular,
        "/api/agentes/desvincular": cadastro.desvincular,
        "/api/projetos/criar": projetos.criar_projeto,
        "/api/projetos/renomear": projetos.renomear_projeto,
        "/api/projetos/apagar": projetos.apagar_projeto,
        "/api/sessoes": chat.criar_sessao,
        "/api/sessao": chat.editar_sessao,
        "/api/sessao/apagar": chat.apagar_sessao,
        "/api/chat": chat.iniciar_conversa,
        "/api/job/parar": chat.parar_job,
        "/api/job/mensagem": chat.enviar_mensagem,
        "/api/job/aprovar": chat.aprovar_job,
        "/api/memoria/salvar": memoria.salvar,
        "/api/voz": voz.salvar,
        "/api/ditado/iniciar": ditado.iniciar,
        "/api/ditado/audio": ditado.audio,
        "/api/ditado/parar": ditado.parar,
        "/api/voz/testar": voz.testar,
        "/api/voz/chave/apagar": voz.apagar_chave,
        "/api/voz/amostra": voz.amostra,
        "/api/voz/live/iniciar": voz.live_iniciar,
        "/api/voz/live/audio": voz.live_audio,
        "/api/voz/live/parar": voz.live_parar,
        "/api/escuta": escuta.mudar,
        "/api/voz-agente": voz_agente_cfg.salvar,
        "/api/escuta/pedido": escuta.pedido,
        "/api/voz/live/saudar": escuta.saudar,
    }

    def log_message(self, formato, *args):
        logger.info(formato, *args)

    # ---------- token ----------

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

    def _autoriza(self, consulta):
        recebido, por_query = self._token_recebido(consulta)
        if not token_confere(recebido, self.token):
            self._texto(403, "403 token invalido")
            return None
        return por_query

    def _extras(self, por_query):
        if not por_query:
            return ()
        return ((
            "Set-Cookie",
            f"{NOME_COOKIE}={self.token}; HttpOnly; SameSite=Lax; Path=/",
        ),)

    # ---------- respostas ----------

    def _responder(self, codigo, corpo, tipo, extras=()):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        for chave, valor in extras:
            self.send_header(chave, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _texto(self, codigo, texto):
        self._responder(codigo, texto.encode("utf-8"), "text/plain; charset=utf-8")

    def _json(self, codigo, dados, extras=()):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self._responder(codigo, corpo, "application/json; charset=utf-8", extras)

    def _api(self, acao, extras=()):
        """Executa uma rota convertendo exceção em resposta (JSON ou bytes)."""
        try:
            resultado = acao()
            codigo = 200
        except chat.Ocupada as erro:
            codigo, resultado = 409, {"erro": str(erro), "job": erro.job}
        except caminhos.CaminhoInvalido as erro:
            codigo, resultado = 400, {"erro": str(erro)}
        except FileNotFoundError as erro:
            codigo, resultado = 404, {"erro": str(erro)}
        except PermissionError as erro:
            codigo, resultado = 403, {"erro": str(erro)}
        except (IsADirectoryError, NotADirectoryError, ValueError) as erro:
            codigo, resultado = 400, {"erro": str(erro)}
        except OSError as erro:
            codigo, resultado = 500, {"erro": str(erro)}

        if isinstance(resultado, tuple) and len(resultado) == 3:
            self._responder(codigo, resultado[1], resultado[2], extras)
        else:
            self._json(codigo, resultado, extras)

    # ---------- corpo ----------

    def _descartar_corpo(self):
        """Consome o corpo sem interpretar: necessário antes de responder cedo
        (keep-alive), senão o próximo pedido na mesma conexão lê lixo."""
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return
        if 0 < tamanho <= LIMITE_CORPO:
            self.rfile.read(tamanho)

    def _corpo_json(self):
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ValueError("Content-Length invalido")
        if tamanho <= 0:
            raise ValueError("corpo vazio")
        if tamanho > LIMITE_CORPO:
            raise ValueError("corpo grande demais")
        bruto = self.rfile.read(tamanho)
        try:
            dados = json.loads(bruto.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as erro:
            raise ValueError(f"JSON invalido: {erro}")
        if not isinstance(dados, dict):
            raise TypeError("JSON deve ser um objeto")
        return dados

    def _anexo(self, consulta, extras):
        """Upload cru (sem JSON): o corpo são os bytes do arquivo."""
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        if tamanho <= 0:
            self._json(400, {"erro": "arquivo vazio"}, extras)
            return
        if tamanho > anexos.LIMITE_ANEXO:
            self.close_connection = True
            self._json(413, {"erro": "arquivo grande demais (máx. 12 MB)"}, extras)
            return
        bruto = self.rfile.read(tamanho)
        self._api(lambda: anexos.salvar(consulta, bruto), extras)

    # ---------- métodos ----------

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        partes = urllib.parse.urlsplit(self.path)
        consulta = urllib.parse.parse_qs(partes.query)
        por_query = self._autoriza(consulta)
        if por_query is None:
            return
        extras = self._extras(por_query)
        rota = partes.path

        if rota == "/api/ping":
            self._json(200, {
                "ok": True,
                "app": "atenas",
                "versao": __version__,
                "porta": self.server.server_address[1],
            }, extras)
            return

        if rota == "/previa.html":
            # página da prévia do Editor HTML: o código colado na tela,
            # servido com CSP restritiva dentro do iframe com sandbox
            codigo, corpo, tipo = previa.pagina()
            self._responder(codigo, corpo, tipo,
                            tuple(extras) + (("Content-Security-Policy", previa.CSP),))
            return

        if rota in self.ROTAS_GET:
            self._api(lambda: self.ROTAS_GET[rota](consulta), extras)
            return

        self._estatico(rota, extras)

    def do_POST(self):
        partes = urllib.parse.urlsplit(self.path)
        consulta = urllib.parse.parse_qs(partes.query)
        por_query = self._autoriza(consulta)
        if por_query is None:
            return
        extras = self._extras(por_query)
        rota = partes.path

        if rota == "/api/anexo":
            self._anexo(consulta, extras)
            return
        if rota not in self.ROTAS_POST:
            self._texto(405, "405 metodo nao permitido")
            return
        if rota == "/api/reiniciar":
            if not sistema.pode_reiniciar():
                self._json(400, {"erro": "reiniciar so faz sentido dentro do APK "
                                        "(aqui: feche e abra o app)"}, extras)
                return
            try:
                dados = self._corpo_json()
            except ValueError:
                dados = {}
            # responde antes de encerrar/recriar, senão a conexão morre
            self._json(200, {"ok": True, "acao": "reiniciar"}, extras)
            try:
                self.ROTAS_POST[rota](consulta, dados)
            except Exception:
                logger.exception("reiniciar falhou: %s")
            return
        try:
            dados = self._corpo_json()
        except ValueError as erro:
            self._json(400, {"erro": str(erro)}, extras)
            return
        self._api(lambda: self.ROTAS_POST[rota](consulta, dados), extras)

    def _estatico(self, rota, extras):
        if rota in ("", "/"):
            rota = "/index.html"
        raiz = os.path.realpath(self.raiz_www)
        pedido = urllib.parse.unquote(rota).lstrip("/")
        alvo = os.path.realpath(os.path.join(raiz, pedido))
        if alvo != raiz and not alvo.startswith(raiz + os.sep):
            self._texto(404, "404")
            return
        if not os.path.isfile(alvo):
            self._texto(404, "404")
            return
        extensao = os.path.splitext(alvo)[1].lower()
        tipo = TIPOS.get(extensao) or mimetypes.guess_type(alvo)[0] or "application/octet-stream"
        with open(alvo, "rb") as arquivo:
            corpo = arquivo.read()
        self._responder(200, corpo, tipo, extras)


def criar_servidor(host, porta, raiz_www, token):
    """ThreadingHTTPServer com o handler já ligado a www/ e ao token."""
    classe = type("HandlerAtenas", (Handler,), {"raiz_www": raiz_www, "token": token})
    servidor = ThreadingHTTPServer((host, porta), classe)
    servidor.daemon_threads = True
    return servidor
