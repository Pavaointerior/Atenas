"""Prompt geral do Atenas em arquivo editável (`dados/prompts/*.md`).

Cada turno lê o texto daqui, então editar na interface vale já na próxima
mensagem: não precisa de rebuild nem de reiniciar o app.

Regras desta camada:

- a semeadura acontece **só** quando o arquivo não existe — nunca por cima do
  que o usuário escreveu (é o que faz a edição sobreviver a uma atualização);
- o padrão vive em `atenaspy/prompts_padrao.py` e é o fallback quando o
  arquivo falta, está vazio ou não pode ser lido;
- leitura com cache por `mtime`: editar o arquivo na tela recarrega, sem pagar
  I/O em todo turno.
"""

import logging
import os

from atenaspy import prompts_padrao

logger = logging.getLogger(__name__)

NOMES = ("sistema", "economia")

_cache = {}  # caminho absoluto -> (mtime, texto)


def pasta(pasta_dados):
    """Pasta dos prompts editáveis."""
    return os.path.join(str(pasta_dados), "prompts")


def caminho(pasta_dados, nome):
    """Caminho do arquivo de um prompt (`nome` sem extensão)."""
    return os.path.join(pasta(pasta_dados), str(nome) + ".md")


def listar(pasta_dados):
    """Nomes dos arquivos de prompt já existentes na pasta."""
    try:
        arquivos = os.listdir(pasta(pasta_dados))
    except OSError:
        return []
    return sorted(nome[:-3] for nome in arquivos
                  if nome.endswith(".md") and not nome.startswith("."))


def padrao(nome):
    """Texto padrão de um prompt, ou "" quando o nome é desconhecido."""
    return prompts_padrao.PADROES.get(str(nome), "")


def texto(pasta_dados, nome, valor_padrao=None):
    """Texto do prompt: o arquivo do usuário, ou o padrão.

    Semeia o padrão quando o arquivo ainda não existe e devolve o padrão
    sempre que o arquivo estiver vazio ou ilegível — o turno nunca fica sem
    prompt por causa de um arquivo.
    """
    nome = str(nome)
    valor_padrao = padrao(nome) if valor_padrao is None else valor_padrao
    alvo = caminho(pasta_dados, nome)
    try:
        mtime = os.path.getmtime(alvo)
    except OSError:
        _semear(alvo, valor_padrao)
        return valor_padrao

    guardado = _cache.get(alvo)
    if guardado and guardado[0] == mtime:
        return guardado[1]

    try:
        with open(alvo, encoding="utf-8") as arquivo:
            conteudo = arquivo.read().strip()
    except OSError as erro:
        logger.warning("nao consegui ler %s (%s); usando o padrao", alvo, erro)
        return valor_padrao
    if not conteudo:
        return valor_padrao
    _cache[alvo] = (mtime, conteudo)
    return conteudo


def substituir(texto, valores):
    """Troca marcadores `{{nome}}` conhecidos, sem tocar no resto do texto.

    Não usa `str.format` de propósito: o texto vem do usuário e pode ter
    chaves soltas, chaves de JSON, exemplos de código.
    """
    for chave, valor in (valores or {}).items():
        texto = texto.replace("{{" + str(chave) + "}}", str(valor))
    return texto


def _semear(alvo, valor_padrao):
    """Escreve o padrão uma única vez. Falha em silêncio: o texto em memória basta."""
    try:
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        temporario = alvo + ".tmp"
        with open(temporario, "w", encoding="utf-8") as arquivo:
            arquivo.write(str(valor_padrao).strip() + "\n")
        os.replace(temporario, alvo)
        logger.info("prompt semeado: %s", alvo)
    except OSError as erro:
        logger.warning("nao consegui semear %s (%s)", alvo, erro)


def esquecer(alvo=None):
    """Limpa o cache de leitura (usado pelos testes e por reinícios)."""
    if alvo is None:
        _cache.clear()
    else:
        _cache.pop(str(alvo), None)


LIMITE_TEXTO = 20000


def gravar(pasta_dados, nome, texto):
    """Grava o texto de um prompt conhecido. Devolve o que ficou salvo.

    Nome fora da lista e texto vazio são recusados: o arquivo nunca fica sem
    conteúdo (para voltar ao padrão, a tela manda `restaurar`).
    """
    nome = str(nome or "").strip().lower()
    if nome not in NOMES:
        raise ValueError("prompt desconhecido: " + str(nome))
    conteudo = str(texto or "").strip()
    if not conteudo:
        raise ValueError("texto vazio: use restaurar para voltar ao padrao")
    if len(conteudo) > LIMITE_TEXTO:
        raise ValueError("texto grande demais (%d caracteres; limite %d)"
                         % (len(conteudo), LIMITE_TEXTO))
    alvo = caminho(pasta_dados, nome)
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    temporario = alvo + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        arquivo.write(conteudo + "\n")
    os.replace(temporario, alvo)
    esquecer(alvo)
    return conteudo
