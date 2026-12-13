"""Agentes: nome, identidade, modelo, modo e projetos vinculados.

Espelha o UruChat: cada agente é uma pasta com `agente.json`; a identidade é
texto curto que entra em toda mensagem. O modo decide quais ferramentas o
agente pode usar:

    minimo → nenhuma (só conversa)
    medio  → listar, ler
    total  → listar, ler, gravar, executar
"""

import json
import os
import re
import shutil
import time

from atenaspy.nucleo import config, projetos

MODOS = ("minimo", "medio", "total")
FERRAMENTAS_POR_MODO = {
    "minimo": (),
    "medio": ("listar", "ler", "ver_imagem"),
    "total": ("listar", "ler", "ver_imagem", "gravar", "executar"),
}
PADRAO_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,29}$")
LIMITE_IDENTIDADE = 8000


def _raiz(pasta_dados):
    return os.path.join(pasta_dados, "agentes")


def _id_de(nome):
    return re.sub(r"[^a-z0-9]+", "-", str(nome or "").lower()).strip("-")[:30] or "agente"


def _pasta(pasta_dados, ident):
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de agente invalido: " + str(ident))
    return os.path.join(_raiz(pasta_dados), ident)


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        arquivo.write("\n")
    os.replace(temporario, caminho)


def normalizar(registro):
    return {
        "id": registro.get("id", ""),
        "nome": registro.get("nome", ""),
        "identidade": registro.get("identidade", ""),
        "modelo": registro.get("modelo", ""),
        "modo": registro.get("modo") if registro.get("modo") in MODOS else "minimo",
        "projetos": [p for p in (registro.get("projetos") or []) if isinstance(p, str)],
    }


def listar(pasta_dados):
    raiz = _raiz(pasta_dados)
    if not os.path.isdir(raiz):
        return []
    itens = []
    for nome in sorted(os.listdir(raiz)):
        if nome.startswith(".") or not PADRAO_ID.match(nome):
            continue
        registro = normalizar(_ler(os.path.join(raiz, nome, "agente.json")))
        if not registro["id"]:
            registro["id"] = nome
        itens.append(registro)
    return sorted(itens, key=lambda item: item["nome"].lower())


def obter(pasta_dados, ident):
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de agente invalido: " + str(ident))
    caminho = os.path.join(_pasta(pasta_dados, ident), "agente.json")
    if not os.path.isfile(caminho):
        raise FileNotFoundError("agente nao encontrado: " + str(ident))
    registro = normalizar(_ler(caminho))
    registro["id"] = ident
    return registro


def salvar(pasta_dados, corpo):
    nome = str(corpo.get("nome") or "").strip()
    if not nome:
        raise ValueError("de um nome ao agente")
    modo = str(corpo.get("modo") or "minimo")
    if modo not in MODOS:
        raise ValueError("modo invalido: use minimo, medio ou total")
    identidade = str(corpo.get("identidade") or "")[:LIMITE_IDENTIDADE]

    modelo = str(corpo.get("modelo") or "").strip()
    disponiveis = {item["valor"] for item in config.modelos_disponiveis(pasta_dados)}
    if not disponiveis:
        raise ValueError("nenhum modelo cadastrado: salve um provedor primeiro")
    if not modelo:
        raise ValueError("escolha um modelo para o agente")
    if modelo not in disponiveis:
        raise ValueError("modelo nao cadastrado no provedor: " + modelo)

    vinculados = corpo.get("projetos") or []
    if isinstance(vinculados, str):
        vinculados = [p for p in re.split(r"[,\n]+", vinculados) if p.strip()]
    existentes = set(projetos.listar())
    limpos = []
    for projeto in vinculados:
        projeto = str(projeto).strip()
        if projeto and projeto not in existentes:
            raise ValueError("projeto nao existe no Workspace: " + projeto)
        if projeto and projeto not in limpos:
            limpos.append(projeto)

    ident_atual = str(corpo.get("id") or "").strip().lower()
    registros = listar(pasta_dados)
    repetido = [r for r in registros
                if r["id"] != ident_atual and r["nome"].lower() == nome.lower()]
    if repetido:
        raise ValueError("ja existe um agente com esse nome")

    if ident_atual:
        atual = obter(pasta_dados, ident_atual)
        ident = ident_atual
    else:
        atual = None
        ident = _id_de(nome)
    usados = {r["id"] for r in registros if r["id"] != ident_atual}
    base, n = ident, 2
    while ident in usados:
        ident, n = f"{base}-{n}", n + 1

    registro = normalizar({
        "id": ident, "nome": nome, "identidade": identidade,
        "modelo": modelo, "modo": modo, "projetos": limpos,
    })
    _gravar(os.path.join(_pasta(pasta_dados, ident), "agente.json"), registro)
    if atual and atual["id"] != ident:
        shutil.rmtree(_pasta(pasta_dados, atual["id"]), ignore_errors=True)
    return registro


def _projeto_existente(nome):
    limpo = str(nome or "").strip()
    if limpo and not projetos.existe(limpo):
        raise ValueError("projeto nao existe no Workspace: " + limpo)
    return limpo


def _gravar_projetos(pasta_dados, registro, lista):
    registro["projetos"] = [item for item in lista if item]
    _gravar(os.path.join(_pasta(pasta_dados, registro["id"]), "agente.json"), registro)
    return registro


def vincular_projeto(pasta_dados, ident, projeto):
    """Acrescenta um projeto do Workspace à lista do agente.

    É o caminho do painel: mexe só na lista de projetos, sem passar pela
    validação de modelo e provedor do `salvar` completo.
    """
    registro = obter(pasta_dados, ident)
    limpo = _projeto_existente(projeto)
    lista = list(registro["projetos"])
    if limpo and limpo not in lista:
        lista.append(limpo)
    return _gravar_projetos(pasta_dados, registro, lista)


def desvincular_projeto(pasta_dados, ident, projeto, para=""):
    """Tira o projeto da lista do agente; `para` renomeia a entrada."""
    registro = obter(pasta_dados, ident)
    velho = str(projeto or "").strip()
    novo = _projeto_existente(para)
    lista = []
    for item in registro["projetos"]:
        seguinte = novo if item == velho else item
        if seguinte and seguinte not in lista:
            lista.append(seguinte)
    return _gravar_projetos(pasta_dados, registro, lista)


def apagar(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    if not os.path.isdir(pasta):
        raise FileNotFoundError("agente nao encontrado: " + str(ident))
    lixeira = os.path.join(_raiz(pasta_dados), ".lixeira")
    os.makedirs(lixeira, exist_ok=True)
    destino = os.path.join(lixeira, f"{ident}-{int(time.time() * 1000)}")
    shutil.move(pasta, destino)
    return {"apagado": ident}


def ferramentas_do_modo(modo):
    return FERRAMENTAS_POR_MODO.get(modo if modo in MODOS else "minimo", ())
