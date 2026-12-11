"""Contexto TLS com certificados que existem de fato no Android.

O Python embutido no APK não traz CA bundle. Além disso, apontar `capath`
para `/system/etc/security/cacerts` **não funciona**: o contexto é criado com
zero raízes (o OpenSSL do p4a não monta o hash por lá). O caminho que funciona
é concatenar os PEMs do Android num arquivo único e usá-lo como `cafile`.

Ordem: certifi → PEMs do Android concatenados (cache em dados/ca-android.pem)
→ capath → padrão. Todo candidato só é aceito se tiver raízes de verdade.
"""

import os
import ssl

CACERTS_ANDROID = "/system/etc/security/cacerts"
NOME_CACHE = "ca-android.pem"


def _raizes(contexto):
    try:
        return len(contexto.get_ca_certs() or [])
    except (ssl.SSLError, ValueError):
        return 0


def ca_android(pasta_dados=None):
    """Concatena os PEMs do Android em dados/ca-android.pem e devolve o caminho."""
    if not os.path.isdir(CACERTS_ANDROID):
        return None
    try:
        from atenaspy.nucleo import caminhos

        pasta = pasta_dados or caminhos.dados()
        os.makedirs(pasta, exist_ok=True)
        destino = os.path.join(pasta, NOME_CACHE)
        if os.path.isfile(destino) and os.path.getsize(destino) > 0:
            return destino
        pedacos = []
        for nome in sorted(os.listdir(CACERTS_ANDROID)):
            try:
                with open(os.path.join(CACERTS_ANDROID, nome), "rb") as arquivo:
                    dados = arquivo.read()
            except OSError:
                continue
            if b"BEGIN CERTIFICATE" in dados:
                pedacos.append(dados)
        if not pedacos:
            return None
        temporario = destino + ".tmp"
        with open(temporario, "wb") as arquivo:
            arquivo.write(b"\n".join(pedacos))
        os.replace(temporario, destino)
        return destino
    except (OSError, ImportError):
        return None


def contexto(pasta_dados=None):
    """SSLContext com raízes válidas; nunca devolve contexto vazio em silêncio."""
    try:
        import certifi

        candidato = ssl.create_default_context(cafile=certifi.where())
        if _raizes(candidato):
            return candidato
    except (ImportError, OSError, ssl.SSLError):
        pass

    caminho = ca_android(pasta_dados)
    if caminho:
        try:
            candidato = ssl.create_default_context(cafile=caminho)
            if _raizes(candidato):
                return candidato
        except (OSError, ssl.SSLError):
            pass

    if os.path.isdir(CACERTS_ANDROID):
        try:
            candidato = ssl.create_default_context(capath=CACERTS_ANDROID)
            if _raizes(candidato):
                return candidato
        except (OSError, ssl.SSLError):
            pass

    padrao = ssl.create_default_context()
    if _raizes(padrao):
        return padrao
    raise ValueError("nenhuma autoridade certificadora encontrada no aparelho")


def configurar_ambiente(pasta_dados=None):
    """Aponta SSL_CERT_FILE/SSL_CERT_DIR para uma fonte com raízes."""
    try:
        import certifi

        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
        return "certifi"
    except (ImportError, OSError):
        pass
    caminho = ca_android(pasta_dados)
    if caminho:
        os.environ.setdefault("SSL_CERT_FILE", caminho)
        return caminho
    if os.path.isdir(CACERTS_ANDROID):
        os.environ.setdefault("SSL_CERT_DIR", CACERTS_ANDROID)
        return CACERTS_ANDROID
    return "padrao"


def diagnostico(pasta_dados=None):
    """Fonte usada e quantas raízes — aparece em /api/sistema."""
    try:
        ctx = contexto(pasta_dados)
        return {"fonte": configurar_ambiente(pasta_dados), "raizes": _raizes(ctx)}
    except ValueError as erro:
        return {"fonte": "nenhuma", "raizes": 0, "erro": str(erro)}
