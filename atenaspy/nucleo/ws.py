"""WebSocket mínimo (RFC 6455) em cima do `socket` da stdlib.

Só o que o modo voz precisa: abrir (wss:// com TLS), mandar texto, ler texto,
fechar. Sem dependência nova — no bundle do APK não há biblioteca de WebSocket.

Limites: sem compressão (permessage-deflate não é negociada) e sem extensões.
"""

import base64
import hashlib
import json
import os
import socket
import struct
import threading
import urllib.parse

from atenaspy.nucleo import tls

MAGICO = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
PRAZO_PADRAO = 20.0
LIMITE_QUADRO = 4 * 1024 * 1024


class ErroWs(Exception):
    """Falha do WebSocket: conexão, TLS, moldura ou fechamento do servidor."""


def _chave():
    return base64.b64encode(os.urandom(16)).decode("ascii")


def _aceite(chave):
    return base64.b64encode(
        hashlib.sha1((chave + MAGICO).encode("ascii")).digest()).decode("ascii")


def _mascara(dados, chave):
    return bytes(b ^ chave[i % 4] for i, b in enumerate(dados))


def _quadro(opcao, dados):
    """Moldura de cliente: sempre mascarada."""
    chave = os.urandom(4)
    tamanho = len(dados)
    if tamanho < 126:
        cabecalho = struct.pack("!BB", 0x80 | opcao, 0x80 | tamanho)
    elif tamanho < 65536:
        cabecalho = struct.pack("!BBH", 0x80 | opcao, 0x80 | 126, tamanho)
    else:
        cabecalho = struct.pack("!BBQ", 0x80 | opcao, 0x80 | 127, tamanho)
    return cabecalho + chave + _mascara(dados, chave)


class Socket:
    """Ligação WebSocket aberta. Use como gerenciador de contexto."""

    def __init__(self, endereco, cabecalhos=(), prazo=PRAZO_PADRAO):
        partes = urllib.parse.urlsplit(endereco)
        if partes.scheme not in ("ws", "wss"):
            raise ErroWs("so ws:// ou wss://")
        if not partes.hostname:
            raise ErroWs("endereco sem host: " + endereco)
        porta = partes.port or (443 if partes.scheme == "wss" else 80)
        caminho = partes.path or "/"
        if partes.query:
            caminho += "?" + partes.query
        try:
            cru = socket.create_connection((partes.hostname, porta), prazo)
        except OSError as erro:
            raise ErroWs("nao consegui conectar em %s:%d (%s)" % (partes.hostname, porta, erro))
        if partes.scheme == "wss":
            try:
                cru = tls.contexto().wrap_socket(cru, server_hostname=partes.hostname)
            except (OSError, ValueError) as erro:
                cru.close()
                raise ErroWs("TLS falhou: %s" % erro)
        self._sock = cru
        # áudio, ferramentas e pong escrevem de threads diferentes
        self._escrita = threading.Lock()
        self.motivo_fechamento = ""
        self._sock.settimeout(prazo)
        chave = _chave()
        linhas = ["GET %s HTTP/1.1" % caminho,
                  "Host: %s%s" % (partes.hostname,
                                  "" if porta in (80, 443) else ":" + str(porta)),
                  "Upgrade: websocket", "Connection: Upgrade",
                  "Sec-WebSocket-Key: " + chave, "Sec-WebSocket-Version: 13"]
        for nome, valor in cabecalhos:
            linhas.append("%s: %s" % (nome, valor))
        try:
            self._sock.sendall(("\r\n".join(linhas) + "\r\n\r\n").encode("utf-8"))
            resposta = self._ler_cabecalhos()
        except OSError as erro:
            self._sock.close()
            raise ErroWs("falha no handshake: %s" % erro)
        if b" 101 " not in resposta.split(b"\r\n", 1)[0]:
            self._sock.close()
            raise ErroWs("servidor recusou o upgrade: " + resposta.split(b"\r\n", 1)[0]
                         .decode("utf-8", "replace")[:200])
        if _aceite(chave).encode() not in resposta:
            self._sock.close()
            raise ErroWs("handshake invalido: Sec-WebSocket-Accept nao confere")

    def _ler_cabecalhos(self):
        bruto = b""
        while b"\r\n\r\n" not in bruto:
            pedaco = self._sock.recv(4096)
            if not pedaco:
                raise ErroWs("conexao fechada durante o handshake")
            bruto += pedaco
            if len(bruto) > 65536:
                raise ErroWs("cabecalhos grandes demais")
        cabeca, _, resto = bruto.partition(b"\r\n\r\n")
        self._sobra = resto
        return cabeca

    def _receber(self, quantos):
        dados = self._sobra[:quantos]
        self._sobra = self._sobra[quantos:]
        while len(dados) < quantos:
            pedaco = self._sock.recv(min(65536, quantos - len(dados)))
            if not pedaco:
                raise ErroWs("conexao fechada pelo servidor")
            dados += pedaco
        return dados

    def _enviar(self, opcao, dados):
        with self._escrita:
            self._sock.sendall(_quadro(opcao, dados))

    def prazo(self, segundos):
        self._sock.settimeout(segundos)

    def enviar_texto(self, texto):
        self._enviar(0x1, texto.encode("utf-8"))

    def enviar_json(self, dados):
        self.enviar_texto(json.dumps(dados, ensure_ascii=False))

    def fechar(self, codigo=1000):
        try:
            self._enviar(0x8, struct.pack("!H", codigo))
        except OSError:
            pass
        try:
            self._sock.shutdown(socket.SHUT_RDWR)  # solta quem está lendo
        except OSError:
            pass
        try:
            self._sock.close()
        except OSError:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.fechar()

    def receber(self):
        """Próximo texto do servidor (str), ou None quando o servidor fechar."""
        while True:
            cabeca = self._receber(2)
            opcao = cabeca[0] & 0x0F
            mascarado = bool(cabeca[1] & 0x80)
            tamanho = cabeca[1] & 0x7F
            if tamanho == 126:
                tamanho = struct.unpack("!H", self._receber(2))[0]
            elif tamanho == 127:
                tamanho = struct.unpack("!Q", self._receber(8))[0]
            if tamanho > LIMITE_QUADRO:
                raise ErroWs("quadro grande demais: %d bytes" % tamanho)
            mascara = self._receber(4) if mascarado else b""
            dados = self._receber(tamanho) if tamanho else b""
            if mascarado:
                dados = _mascara(dados, mascara)
            if opcao == 0x8:
                # 2 bytes = código, o resto é o texto do servidor
                self.motivo_fechamento = dados[2:].decode("utf-8", "replace")
                return None
            if opcao == 0x9:
                self._enviar(0xA, dados)
                continue
            if opcao == 0xA:
                continue
            if opcao in (0x1, 0x0):
                return dados.decode("utf-8", "replace")
            if opcao == 0x2:
                return dados
