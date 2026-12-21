"""Classificação e reconexão de falhas de rede.

Toda falha de conexão (DNS, rota, recusa, timeout) vira `ErroDeConexao`, que
carrega o host do provedor daquele turno. O turno então espera: até 20
tentativas, uma a cada 10 segundos, enquanto a interface mostra a janela de
reconexão. Se reconectar, o fluxo continua de onde parou.
"""

import http.client
import logging
import socket
import time
import urllib.error

logger = logging.getLogger(__name__)

TENTATIVAS = 20
ESPERA = 10.0


class ErroDeConexao(Exception):
    """Falha de rede ao falar com o provedor. `host` identifica o destino."""

    def __init__(self, host, motivo):
        self.host = host or ""
        self.motivo = str(motivo)
        super().__init__(f"nao consegui conectar: {self.motivo}")


def host_de(url):
    """'https://api.exemplo.com/v1' -> 'api.exemplo.com'."""
    if not isinstance(url, str):
        return ""
    try:
        from urllib.parse import urlparse

        return urlparse(url).hostname or ""
    except Exception:  # noqa: BLE001 - host e apenas informativo para a tela
        return ""


def _motivo(erro):
    """Texto curto e acionável para a janela de reconexão."""
    alvo = erro
    if isinstance(erro, urllib.error.URLError):
        alvo = erro.reason if erro.reason is not None else erro
    if isinstance(alvo, socket.gaierror):
        return "o DNS nao encontrou o endereco do servidor (%s)" % (alvo.strerror or "sem resposta")
    if isinstance(alvo, ConnectionRefusedError):
        return "o servidor recusou a conexao"
    if isinstance(alvo, (socket.timeout, TimeoutError)):
        return "o servidor nao respondeu a tempo"
    if isinstance(alvo, OSError) and alvo.errno == 101:
        return "a rede esta inacessivel (sem rota)"
    return str(alvo) or "falha de rede"


def classificar(erro):
    """Devolve um `ErroDeConexao` se for falha de rede; senão, None.

    HTTPError (401, 429, 500...) é resposta do servidor, não falha de conexão,
    e continua sendo tratado como erro comum por quem chamou.
    """
    if isinstance(erro, urllib.error.HTTPError):
        return None
    if isinstance(erro, (urllib.error.URLError, socket.gaierror, ConnectionError,
                         socket.timeout, TimeoutError)):
        return ErroDeConexao("", _motivo(erro))
    if isinstance(erro, OSError) and erro.errno in (7, 101, 104, 110, 111, 113):
        return ErroDeConexao("", _motivo(erro))
    return None


import http.client


class _ConexaoV4(http.client.HTTPSConnection):
    """HTTPS que conecta por IPv4 antes do padrao do sistema.

    Nesta rede o IPv6 do openrouter.ai (Cloudflare) derruba a conexao com
    "Connection reset by peer" e o IPv4 responde normal.
    """

    def connect(self):
        ultimo = None
        try:
            infos = socket.getaddrinfo(self.host, self.port, socket.AF_INET,
                                       socket.SOCK_STREAM)
        except OSError as erro:
            infos, ultimo = [], erro
        for info in infos:
            sock = socket.socket(info[0], info[1], info[2])
            if self.timeout is not None:
                sock.settimeout(self.timeout)
            try:
                sock.connect(info[4])
                self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
                return
            except OSError as erro:
                ultimo = erro
                sock.close()
        logger.info("IPv4 falhou para %s (%s); tentando o padrao", self.host, ultimo)
        return super().connect()


class _HandlerV4(urllib.request.HTTPSHandler):
    """Entrega o pedido ao _ConexaoV4 com o TLS do app."""

    def __init__(self, contexto=None):
        super().__init__(context=contexto)
        self._ctx = contexto

    def https_open(self, req):
        return self.do_open(_ConexaoV4, req, context=self._ctx)


def urlopen(pedido, prazo, contexto=None):
    """urlopen com IPv4 primeiro e o TLS do app."""
    if contexto is None:
        from atenaspy.nucleo import tls
        contexto = tls.contexto()
    return urllib.request.build_opener(_HandlerV4(contexto)).open(pedido, timeout=prazo)


def abrir(pedido, host, prazo, ao_evento=None, cancelado=None,
          tentativas=TENTATIVAS, espera=ESPERA):
    """urlopen com reconexão automática.

    `ao_evento` recebe {"tipo": "reconectando", "tentativa": n, "total": 20,
    "espera": 10, "host": ..., "motivo": ...} a cada nova tentativa e
    {"tipo": "reconectado", "tentativa": n} ao voltar. `cancelado()`, quando
    devolve True, encerra a espera (o botão "Encerrar turno").
    """
    import urllib.request

    from atenaspy.nucleo import tls

    ultimo = None
    for tentativa in range(1, tentativas + 1):
        if cancelado and cancelado():
            raise ErroDeConexao(host, "interrompido pelo usuario")
        try:
            return urlopen(pedido, prazo, tls.contexto())
        except urllib.error.HTTPError:
            raise
        except Exception as erro:  # noqa: BLE001 - borda de rede: classifica e decide
            falha = classificar(erro)
            if falha is None:
                raise
            falha.host = host
            ultimo = falha
            if tentativa >= tentativas:
                break
            if ao_evento:
                ao_evento({"tipo": "reconectando", "tentativa": tentativa,
                           "total": tentativas, "espera": espera,
                           "host": host, "motivo": falha.motivo})
            logger.info("reconexao %s/%s para %s: %s", tentativa, tentativas,
                        host, falha.motivo)
            for _ in range(int(espera)):
                if cancelado and cancelado():
                    raise ErroDeConexao(host, "interrompido pelo usuario")
                time.sleep(1)
    if ao_evento:
        ao_evento({"tipo": "reconexao_esgotada", "tentativa": tentativas,
                   "total": tentativas, "host": host,
                   "motivo": ultimo.motivo if ultimo else "falha de rede"})
    raise ultimo if ultimo else ErroDeConexao(host, "falha de rede")