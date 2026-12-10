"""Contexto TLS com certificados que existem de fato no Android.

O Python embutido no APK não traz CA bundle: sem isto, toda chamada HTTPS
falha com CERTIFICATE_VERIFY_FAILED. Aqui se tenta, nesta ordem:

1. `certifi` (se instalado — é o caso do Termux);
2. `/system/etc/security/cacerts` (o repositório do Android, presente desde
   sempre e com os PEMs no formato que o OpenSSL aceita);
3. o padrão da plataforma.
"""

import os
import ssl

CACERTS_ANDROID = "/system/etc/security/cacerts"


def contexto():
    """Devolve um ssl.SSLContext com as raízes disponíveis."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except (ImportError, OSError):
        pass
    if os.path.isdir(CACERTS_ANDROID):
        try:
            return ssl.create_default_context(capath=CACERTS_ANDROID)
        except (ssl.SSLError, OSError):
            pass
    return ssl.create_default_context()


def configurar_ambiente():
    """Aponta SSL_CERT_FILE/SSL_CERT_DIR para o que existir (antes do 1º TLS)."""
    try:
        import certifi
        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
        return "certifi"
    except (ImportError, OSError):
        pass
    if os.path.isdir(CACERTS_ANDROID):
        os.environ.setdefault("SSL_CERT_DIR", CACERTS_ANDROID)
        return CACERTS_ANDROID
    return "padrao"
