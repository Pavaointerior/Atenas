"""Token de acesso ao servidor local.

`127.0.0.1` no Android é alcançável por qualquer app do aparelho (o namespace
de rede é compartilhado), então toda rota exige token. Ele nasce aleatório no
primeiro boot e fica em dados/token, com permissão 600.
"""

import os
import secrets

TAMANHO_TOKEN = 24


def ler_ou_criar_token(caminho):
    """Devolve o token existente ou cria um novo (permissão 600)."""
    try:
        with open(caminho, encoding="utf-8") as f:
            existente = f.read().strip()
        if existente:
            return existente
    except OSError:
        pass
    token = secrets.token_urlsafe(TAMANHO_TOKEN)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(token)
    try:
        os.chmod(caminho, 0o600)
    except OSError:
        pass
    return token


def token_confere(recebido, esperado):
    """Comparação em tempo constante; token vazio nunca confere."""
    if not recebido or not esperado:
        return False
    return secrets.compare_digest(str(recebido), str(esperado))
