"""Catálogo de módulos do Atenas: descobre ferramentas e tipos de regra.

Ferramenta = um arquivo em atenaspy/modulos/ferramentas/ que define:
    NOME, CATEGORIA, DESCRICAO, PARAMETROS (JSON Schema), PARALELA (bool),
    RISCO ("leitura" | "escrita" | "acao") e executar(args, ctx) -> dict

Tipo de regra = um arquivo em atenaspy/modulos/regras/ que define:
    TIPO, ROTULO, AJUDA, CAMPOS (campos que a tela mostra) e frase(params) -> str

O catálogo só lê esses arquivos: não conhece nenhuma ferramenta nem regra pelo
nome. Arquivo novo na pasta entra sozinho; arquivo incompleto é recusado.
"""

import importlib
import pkgutil
from functools import lru_cache

from atenaspy.modulos import ferramentas, regras

CAMPOS_FERRAMENTA = ("NOME", "CATEGORIA", "DESCRICAO", "PARAMETROS",
                     "PARALELA", "RISCO", "executar")
CAMPOS_REGRA = ("TIPO", "ROTULO", "AJUDA", "CAMPOS", "frase")
RISCOS = ("leitura", "escrita", "acao")


def _carregar(pacote, obrigatorios):
    itens = {}
    for info in pkgutil.iter_modules(pacote.__path__):
        if info.name.startswith("_"):
            continue
        modulo = importlib.import_module(pacote.__name__ + "." + info.name)
        faltam = [campo for campo in obrigatorios if not hasattr(modulo, campo)]
        if faltam:
            raise ValueError("modulo %s sem: %s" % (modulo.__name__, ", ".join(faltam)))
        chave = getattr(modulo, obrigatorios[0])
        if chave in itens:
            raise ValueError("nome repetido: " + str(chave))
        itens[chave] = modulo
    return itens


@lru_cache(maxsize=None)
def catalogo_ferramentas():
    """{nome: módulo} de todas as ferramentas cadastradas."""
    itens = _carregar(ferramentas, CAMPOS_FERRAMENTA)
    for nome, modulo in itens.items():
        if modulo.RISCO not in RISCOS:
            raise ValueError("ferramenta %s: RISCO invalido: %s" % (nome, modulo.RISCO))
    return itens


@lru_cache(maxsize=None)
def catalogo_regras():
    """{tipo: módulo} de todos os tipos de regra cadastrados."""
    return _carregar(regras, CAMPOS_REGRA)


def normalizar_params(modulo, bruto):
    """Valida os parametros de uma regra pelos CAMPOS dela (erro claro se invalido)."""
    bruto = bruto if isinstance(bruto, dict) else {}
    saida = {}
    for campo in modulo.CAMPOS:
        nome, rotulo = campo["nome"], campo["rotulo"]
        valor = bruto.get(nome)
        if campo["tipo"] == "inteiro":
            try:
                valor = int(valor)
            except (TypeError, ValueError):
                raise ValueError(rotulo + ": informe um numero inteiro")
            if not campo["min"] <= valor <= campo["max"]:
                raise ValueError("%s: use um valor entre %d e %d"
                                 % (rotulo, campo["min"], campo["max"]))
        elif campo["tipo"] == "escolha":
            if valor not in campo["opcoes"]:
                raise ValueError(rotulo + ": escolha uma das opcoes")
        else:
            raise ValueError("tipo de campo desconhecido: " + str(campo["tipo"]))
        saida[nome] = valor
    return saida


def esquema_ferramenta(modulo):
    """Formato que a API do modelo recebe para declarar a ferramenta."""
    return {"type": "function", "function": {
        "name": modulo.NOME, "description": modulo.DESCRICAO,
        "parameters": modulo.PARAMETROS}}
