"""Agentes do Atenas: cada um tem uma casa em workspace/agentes/<id>/.

    agente.json    nome, projetos, ferramentas (nomes) e regras ({tipo: parametros})
    identidade.md  o prompt do agente, em texto que se edita direto no painel
    notas.md       o que a ferramenta `anotar` escreve

Nada vem pronto: sem agente cadastrado, não existe agente. O agente só tem o
que foi marcado nele; sem regra, sem limite. Salvar valida tudo e recusa com
mensagem clara; carregar perdoa um JSON editado à mão (descarta o item ruim).
"""

import json
import os
import re
import shutil

from atenaspy.modulos import catalogo
from atenaspy.nucleo import caminhos, projetos

PASTA = "agentes"
PADRAO_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,29}$")
LIMITE_IDENTIDADE = 8000


def _raiz():
    return os.path.join(caminhos.workspace(), PASTA)


def _id_de(nome):
    return re.sub(r"[^a-z0-9]+", "-", str(nome or "").lower()).strip("-")[:30] or "agente"


def casa(ident):
    """Pasta absoluta da casa do agente."""
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de agente invalido: " + str(ident))
    return os.path.join(_raiz(), ident)


def _escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        arquivo.write(texto)
    os.replace(temporario, caminho)


def _ler_texto(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            return arquivo.read()
    except OSError:
        return ""


def normalizar(bruto, estrito=False):
    """Registro limpo. Estrito (salvar): erro claro. Frouxo (carregar): descarta o ruim."""
    bruto = bruto if isinstance(bruto, dict) else {}
    nome = str(bruto.get("nome") or "").strip()
    if estrito and not nome:
        raise ValueError("de um nome ao agente")

    existentes = catalogo.catalogo_ferramentas()
    ferramentas = []
    for item in bruto.get("ferramentas") or []:
        item = str(item)
        if item not in existentes:
            if estrito:
                raise ValueError("ferramenta desconhecida: " + item)
            continue
        if item not in ferramentas:
            ferramentas.append(item)

    tipos = catalogo.catalogo_regras()
    brutas = bruto.get("regras")
    if brutas is not None and not isinstance(brutas, dict):
        if estrito:
            raise ValueError("regras: use {tipo: parametros}")
        brutas = {}
    regras = {}
    for tipo, params in (brutas or {}).items():
        if tipo not in tipos:
            if estrito:
                raise ValueError("regra desconhecida: " + str(tipo))
            continue
        try:
            regras[tipo] = catalogo.normalizar_params(tipos[tipo], params)
        except ValueError as erro:
            if estrito:
                raise ValueError("%s: %s" % (tipos[tipo].ROTULO, erro))

    existe = set(projetos.listar())
    vinculados = []
    for projeto in bruto.get("projetos") or []:
        projeto = str(projeto).strip()
        if not projeto or projeto in vinculados:
            continue
        if projeto not in existe:
            if estrito:
                raise ValueError("projeto nao existe no Workspace: " + projeto)
            continue
        vinculados.append(projeto)

    return {"nome": nome, "projetos": vinculados, "ferramentas": ferramentas, "regras": regras}


def obter(ident, com_identidade=True):
    pasta = casa(ident)
    arquivo = os.path.join(pasta, "agente.json")
    if not os.path.isfile(arquivo):
        raise FileNotFoundError("agente nao encontrado: " + str(ident))
    try:
        with open(arquivo, encoding="utf-8") as aberto:
            bruto = json.load(aberto)
    except (OSError, ValueError):
        bruto = {}
    registro = normalizar(bruto)
    registro["id"] = ident
    registro["nome"] = registro["nome"] or ident
    registro["casa"] = pasta
    if com_identidade:
        registro["identidade"] = _ler_texto(os.path.join(pasta, "identidade.md"))
    return registro


def listar():
    raiz = _raiz()
    if not os.path.isdir(raiz):
        return []
    itens = []
    for nome in sorted(os.listdir(raiz)):
        if PADRAO_ID.match(nome) and os.path.isfile(os.path.join(raiz, nome, "agente.json")):
            itens.append(obter(nome, com_identidade=False))
    return sorted(itens, key=lambda item: item["nome"].lower())


def salvar(corpo):
    """Cria (sem `id`) ou atualiza (com `id`). `identidade` ausente preserva o texto."""
    corpo = corpo if isinstance(corpo, dict) else {}
    registro = normalizar(corpo, estrito=True)
    identidade = corpo.get("identidade")
    if identidade is not None:
        identidade = str(identidade)
        if len(identidade) > LIMITE_IDENTIDADE:
            raise ValueError("identidade grande demais (%d de %d caracteres)"
                             % (len(identidade), LIMITE_IDENTIDADE))

    atuais = {item["id"]: item for item in listar()}
    ident = str(corpo.get("id") or "").strip().lower()
    if ident:
        if ident not in atuais:
            raise FileNotFoundError("agente nao encontrado: " + ident)
    else:
        base, n = _id_de(registro["nome"]), 2
        ident = base
        while ident in atuais:
            ident, n = "%s-%d" % (base[:26], n), n + 1
    if any(item["id"] != ident and item["nome"].lower() == registro["nome"].lower()
           for item in atuais.values()):
        raise ValueError("ja existe um agente com esse nome")

    pasta = casa(ident)
    _escrever(os.path.join(pasta, "agente.json"),
              json.dumps(registro, ensure_ascii=False, indent=2) + "\n")
    arquivo_identidade = os.path.join(pasta, "identidade.md")
    if identidade is not None:
        _escrever(arquivo_identidade, identidade)
    elif not os.path.exists(arquivo_identidade):
        _escrever(arquivo_identidade, "")
    return obter(ident)


def apagar(ident):
    """Remove a casa inteira, sem lixeira nem cópia."""
    pasta = casa(ident)
    if not os.path.isdir(pasta):
        raise FileNotFoundError("agente nao encontrado: " + str(ident))
    shutil.rmtree(pasta)
    return {"apagado": ident}


def _bruto(ident):
    """agente.json cru (para trocar projetos sem perder o que o carregar descarta)."""
    arquivo = os.path.join(casa(ident), "agente.json")
    try:
        with open(arquivo, encoding="utf-8") as aberto:
            return json.load(aberto), arquivo
    except FileNotFoundError:
        raise FileNotFoundError("agente nao encontrado: " + str(ident))
    except ValueError:
        return {}, arquivo


def _gravar_projetos(ident, novos):
    bruto, arquivo = _bruto(ident)
    registro = normalizar(dict(bruto, projetos=novos))
    _escrever(arquivo, json.dumps(registro, ensure_ascii=False, indent=2) + "\n")
    return obter(ident)


def vincular_projeto(ident, projeto):
    projeto = str(projeto or "").strip()
    if projeto not in set(projetos.listar()):
        raise ValueError("projeto nao existe no Workspace: " + projeto)
    bruto, _ = _bruto(ident)
    atuais = [str(item) for item in bruto.get("projetos") or []]
    return _gravar_projetos(ident, atuais if projeto in atuais else atuais + [projeto])


def desvincular_projeto(ident, projeto, para=""):
    """Tira o projeto do agente; com `para` (projeto renomeado) troca pelo novo nome."""
    projeto, para = str(projeto or "").strip(), str(para or "").strip()
    bruto, _ = _bruto(ident)
    novos = []
    for item in (str(valor) for valor in bruto.get("projetos") or []):
        if item != projeto:
            novos.append(item)
        elif para and para not in novos:
            novos.append(para)
    return _gravar_projetos(ident, novos)


def avisos(bruto):
    """Avisos de combinação arriscada ou que briga consigo mesma. Não bloqueiam salvar."""
    registro = normalizar(bruto)
    ferramentas = catalogo.catalogo_ferramentas()
    tipos = catalogo.catalogo_regras()
    lista = []
    agem = [nome for nome in registro["ferramentas"] if ferramentas[nome].RISCO != "leitura"]
    tetos = sorted(m.ROTULO for m in tipos.values() if getattr(m, "TETO", False))
    com_teto = [tipo for tipo in registro["regras"] if getattr(tipos[tipo], "TETO", False)]
    if agem and not com_teto:
        lista.append("Este agente pode alterar arquivos ou agir (%s) e não tem nenhum teto (%s): "
                     "só o botão parar o interrompe."
                     % (", ".join(agem[:4]) + ("…" if len(agem) > 4 else ""), ", ".join(tetos)))
    for tipo in registro["regras"]:
        gancho = getattr(tipos[tipo], "avisos", None)
        if gancho:
            lista.extend(gancho(registro["regras"]))
    return lista


def trocar_projeto(de, para=""):
    """Troca (ou tira, com `para` vazio) um projeto em TODOS os agentes.

    Serve para projeto renomeado ou apagado. Devolve os ids dos agentes alterados.
    """
    alterados = []
    raiz = _raiz()
    if not os.path.isdir(raiz):
        return alterados
    for ident in sorted(os.listdir(raiz)):
        if not PADRAO_ID.match(ident) or not os.path.isfile(os.path.join(raiz, ident, "agente.json")):
            continue
        bruto, _ = _bruto(ident)
        if de in [str(item) for item in bruto.get("projetos") or []]:
            desvincular_projeto(ident, de, para)
            alterados.append(ident)
    return alterados
