"""Regras do agente gravadas em `dados/regras/*.json`.

O conjunto de **tipos** é fechado e mora aqui, no código: criar uma regra na
tela é escolher um destes tipos e preencher os parâmetros. O que o turno
obedece é o tipo + os parâmetros; o texto da regra só explica ao modelo (e o
código escreve esse texto a partir dos números, para não haver desencontro).

Tipos:

    limite_passos   {"passos": 10}          total de rodadas do turno
    limite_chamadas {"chamadas": 20}        teto de chamadas de ferramenta
    bloquear        {"ferramentas": [...]}  remove ferramentas do agente
    permitir        {"ferramentas": [...]}  deixa só estas ferramentas
    limite_resposta {"caracteres": 300}     instrui o tamanho da resposta

Regra nova que não caiba nestes tipos é texto: fica em `dados/prompts/*.md`.
"""

import json
import os
import re
import time

PADRAO_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
# Só usado se o catálogo do agente não puder ser lido (import tardio falhando).
FERRAMENTAS = ("listar", "ler", "ver_imagem", "gravar", "executar")


def ferramentas_disponiveis():
    """As ferramentas que existem no código do agente, com a descrição delas.

    A lista é derivada de `agente.FERRAMENTAS`, não escrita aqui: ferramenta
    nova no código aparece sozinha na tela de regras.
    """
    try:
        from atenaspy.nucleo import agente
        return [{"nome": item["function"]["name"],
                 "descricao": item["function"].get("description", "")}
                for item in agente.FERRAMENTAS]
    except Exception:  # borda: sem agente importável, o fallback mantém a tela viva
        return [{"nome": nome, "descricao": ""} for nome in FERRAMENTAS]
FAIXA_PASSOS = (2, 40)
FAIXA_CHAMADAS = (1, 200)
FAIXA_CARACTERES = (80, 20000)
LIMITE_NOME = 60
LIMITE_REGRAS = 20


def tipos():
    """Catálogo que a tela mostra. Conjunto fechado: só cresce mexendo aqui."""
    return [
        {"tipo": "limite_passos", "rotulo": "Limitar passos do turno",
         "params": {"passos": 8},
         "ajuda": "Depois deste passo as ferramentas desligam e o agente responde."},
        {"tipo": "limite_chamadas", "rotulo": "Limitar chamadas de ferramenta",
         "params": {"chamadas": 40},
         "ajuda": "Teto de chamadas de ferramenta em um turno."},
        {"tipo": "bloquear", "rotulo": "Bloquear ferramentas do agente",
         "params": {"ferramentas": []},
         "ajuda": "O agente não pode usar estas ferramentas."},
        {"tipo": "permitir", "rotulo": "Permitir apenas estas ferramentas",
         "params": {"ferramentas": []},
         "ajuda": "Quando preenchido, o agente só usa as ferramentas listadas."},
        {"tipo": "limite_resposta", "rotulo": "Instruir o tamanho da resposta",
         "params": {"caracteres": 300},
         "ajuda": "Entra no prompt como instrução; não trunca a resposta."},
    ]


TIPOS = {item["tipo"]: item for item in tipos()}


def _raiz(pasta_dados):
    return os.path.join(str(pasta_dados), "regras")


def _pasta(pasta_dados, ident):
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de regra invalido: " + str(ident))
    return os.path.join(_raiz(pasta_dados), ident)


def _inteiro(valor, padrao, faixa):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return padrao
    return numero if faixa[0] <= numero <= faixa[1] else padrao


def _lista_ferramentas(valor):
    if isinstance(valor, str):
        valor = re.split(r"[,\n]+", valor)
    validas = {item["nome"] for item in ferramentas_disponiveis()}
    limpas = []
    for item in valor or []:
        item = str(item).strip().lower()
        if item in validas and item not in limpas:
            limpas.append(item)
    return limpas


def normalizar(corpo):
    """Regra válida a partir do que a tela mandou. Tipo desconhecido é erro."""
    tipo = str(corpo.get("tipo") or "").strip().lower()
    if tipo not in TIPOS:
        raise ValueError("tipo de regra desconhecido: " + tipo)
    nome = str(corpo.get("nome") or "").strip()[:LIMITE_NOME] or TIPOS[tipo]["rotulo"]
    params = TIPOS[tipo]["params"].copy()
    enviados = corpo.get("params") if isinstance(corpo.get("params"), dict) else corpo
    if tipo == "limite_passos":
        params["passos"] = _inteiro(enviados.get("passos"), 8, FAIXA_PASSOS)
    elif tipo == "limite_chamadas":
        params["chamadas"] = _inteiro(enviados.get("chamadas"), 40, FAIXA_CHAMADAS)
    elif tipo in ("bloquear", "permitir"):
        params["ferramentas"] = _lista_ferramentas(enviados.get("ferramentas"))
    elif tipo == "limite_resposta":
        params["caracteres"] = _inteiro(enviados.get("caracteres"), 300, FAIXA_CARACTERES)
    registro = {"id": str(corpo.get("id") or "").strip().lower(),
                "nome": nome, "tipo": tipo, "params": params,
                "texto": str(corpo.get("texto") or "").strip(),
                "ativa": bool(corpo.get("ativa", True)),
                "criada": float(corpo.get("criada") or time.time())}
    if registro["id"] and not PADRAO_ID.match(registro["id"]):
        raise ValueError("id de regra invalido: " + registro["id"])
    return registro


def frase(registro):
    """Texto que entra no prompt, escrito a partir do tipo e dos parâmetros.

    É a peça que impede o texto do usuário de mentir sobre o número: o número
    vem do campo, e a frase vem dele.
    """
    tipo, params = registro["tipo"], registro["params"]
    if tipo == "limite_passos":
        return ("LIMITE DE PASSOS: neste turno você tem no máximo %d passos de trabalho; "
                "no passo seguinte as ferramentas são desligadas e você responde."
                % max(1, params["passos"] - 1))
    if tipo == "limite_chamadas":
        return ("LIMITE DE CHAMADAS: no máximo %d chamadas de ferramenta neste turno."
                % params["chamadas"])
    if tipo == "bloquear" and params["ferramentas"]:
        return "FERRAMENTAS BLOQUEADAS: você não usa " + ", ".join(params["ferramentas"]) + "."
    if tipo == "permitir" and params["ferramentas"]:
        return ("FERRAMENTAS PERMITIDAS: neste agente você só usa "
                + ", ".join(params["ferramentas"]) + ".")
    if tipo == "limite_resposta":
        return ("TAMANHO DA RESPOSTA: responda em no máximo %d caracteres."
                % params["caracteres"])
    return ""


def _gravar(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        arquivo.write("\n")
    os.replace(temporario, caminho)


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def salvar(pasta_dados, corpo):
    """Cria ou atualiza uma regra; devolve o registro salvo."""
    registro = normalizar(corpo)
    if not registro["id"]:
        base = re.sub(r"[^a-z0-9]+", "-", registro["nome"].lower()).strip("-")[:32] or "regra"
        ident, numero = base, 2
        while os.path.exists(_pasta(pasta_dados, ident)):
            ident, numero = "%s-%d" % (base, numero), numero + 1
        registro["id"] = ident
    _gravar(os.path.join(_pasta(pasta_dados, registro["id"]), "regra.json"), registro)
    return registro


def obter(pasta_dados, ident):
    caminho = os.path.join(_pasta(pasta_dados, ident), "regra.json")
    if not os.path.isfile(caminho):
        raise FileNotFoundError("regra nao encontrada: " + str(ident))
    registro = normalizar(_ler(caminho))
    registro["id"] = str(ident)
    return registro


def listar(pasta_dados):
    raiz = _raiz(pasta_dados)
    if not os.path.isdir(raiz):
        return []
    itens = []
    for nome in sorted(os.listdir(raiz)):
        if not PADRAO_ID.match(nome):
            continue
        dados = _ler(os.path.join(raiz, nome, "regra.json"))
        if dados.get("tipo") in TIPOS:
            dados["id"] = nome
            itens.append(normalizar(dados))
    return sorted(itens, key=lambda item: item["nome"].lower())


def remover(pasta_dados, ident):
    caminho = _pasta(pasta_dados, ident)
    if not os.path.isdir(caminho):
        raise FileNotFoundError("regra nao encontrada: " + str(ident))
    for nome in os.listdir(caminho):
        os.remove(os.path.join(caminho, nome))
    os.rmdir(caminho)


def carregar(pasta_dados, ids):
    """Regras ativas referenciadas pelo agente, na ordem em que foram listadas."""
    escolhidas = []
    for ident in list(ids or [])[:LIMITE_REGRAS]:
        try:
            registro = obter(pasta_dados, ident)
        except (FileNotFoundError, ValueError):
            continue
        if registro["ativa"]:
            escolhidas.append(registro)
    return escolhidas


def efetivo(pasta_dados, ids):
    """Parâmetros que o turno obedece e os trechos de prompt das regras."""
    dados = {"passos": None, "chamadas": None, "bloquear": [], "permitir": [],
             "textos": []}
    permitidas = None
    for registro in carregar(pasta_dados, ids):
        tipo, params = registro["tipo"], registro["params"]
        if tipo == "limite_passos":
            dados["passos"] = params["passos"]
        elif tipo == "limite_chamadas":
            dados["chamadas"] = params["chamadas"]
        elif tipo == "bloquear":
            dados["bloquear"] += [f for f in params["ferramentas"]
                                  if f not in dados["bloquear"]]
        elif tipo == "permitir" and params["ferramentas"]:
            permitidas = ([f for f in params["ferramentas"]]
                          if permitidas is None
                          else [f for f in permitidas if f in params["ferramentas"]])
        trecho = frase(registro)
        if trecho:
            dados["textos"].append(trecho)
    if permitidas is not None:
        dados["permitir"] = permitidas
    return dados
