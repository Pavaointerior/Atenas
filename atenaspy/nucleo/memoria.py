"""Memória do Atenas: arquivos pequenos por assunto em dados/memoria.

Mora em dados/ porque no APK essa pasta fica fora do app e sobrevive ao build.
"""

import os
import re
import threading
import time
import unicodedata

from atenaspy.nucleo import caminhos

LIMITE = 6000
FIXOS = ("perfil", "preferencias")
GRUPOS = ("areas", "pessoas")
TERMOS_INICIAIS = ("decidi", "prefiro", "gostei", "não quero", "detesto",
                   "a partir de agora", "sempre", "nunca", "lembra", "lembre")
_TRAVA = threading.Lock()


def normalizar(texto):
    """Minúsculas, sem acento e com um espaço só."""
    decomposto = unicodedata.normalize("NFD", str(texto or "").lower())
    sem_acento = "".join(c for c in decomposto if unicodedata.category(c) != "Mn")
    return " ".join(sem_acento.split())


def pasta():
    return os.path.join(caminhos.dados(), "memoria")


def _caminho(nome):
    nome = str(nome or "").strip().lower()
    if nome.endswith(".md"):
        nome = nome[:-3]
    if nome not in FIXOS:
        grupo, _, item = nome.partition("/")
        if grupo not in GRUPOS or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", item):
            raise ValueError("arquivo invalido: use perfil, preferencias, areas/nome ou "
                             "pessoas/nome (minusculas, sem acento, com hifen)")
    return nome, os.path.join(pasta(), *nome.split("/")) + ".md"


def _abrir(alvo):
    try:
        with open(alvo, encoding="utf-8", errors="replace") as arquivo:
            return arquivo.read()
    except FileNotFoundError:
        return ""


def _salvar(alvo, texto):
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    temporario = alvo + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        arquivo.write(texto)
    os.replace(temporario, alvo)


def ler(nome):
    return _abrir(_caminho(nome)[1])


def indice():
    """Uma linha por arquivo que existe: nome e descrição."""
    nomes = list(FIXOS)
    for grupo in GRUPOS:
        try:
            itens = os.listdir(os.path.join(pasta(), grupo))
        except FileNotFoundError:
            continue
        nomes += sorted(grupo + "/" + item[:-3] for item in itens if item.endswith(".md"))
    linhas = []
    for nome in nomes:
        try:
            texto = ler(nome)
        except ValueError:
            continue
        if not texto:
            continue
        primeira = texto.splitlines()[0]
        descricao = primeira[11:] if primeira.startswith("descricao: ") else ""
        linhas.append("- " + nome + (": " + descricao if descricao else ""))
    return "\n".join(linhas)


def gravar(nome, fato="", substitui="", descricao="", agente=""):
    """Acrescenta, corrige (substitui + fato) ou apaga (só substitui) uma linha."""
    nome, alvo = _caminho(nome)
    fato = " ".join(str(fato or "").split())
    descricao = " ".join(str(descricao or "").split())[:120]
    nova = "- [%s %s] %s" % (time.strftime("%Y-%m-%d"), agente or "agente", fato)
    with _TRAVA:
        antigo = _abrir(alvo)
        corpo = antigo.splitlines()
        topo = corpo.pop(0) if corpo and corpo[0].startswith("descricao: ") else ""
        if substitui:
            chave = normalizar(substitui)
            achadas = [i for i, linha in enumerate(corpo) if chave and chave in normalizar(linha)]
            if len(achadas) != 1:
                raise ValueError("o trecho de 'substitui' aparece em %d linhas; precisa ser 1"
                                 % len(achadas))
            if fato:
                corpo[achadas[0]] = nova
            else:
                del corpo[achadas[0]]
        elif fato:
            if any(normalizar(re.sub(r"^- \[[^\]]*\] ", "", linha)) == normalizar(fato)
                   for linha in corpo):
                return {"ok": True, "repetido": True}
            corpo.append(nova)
        elif not descricao:
            raise ValueError("informe 'fato', 'substitui' ou 'descricao'")
        if descricao:
            topo = "descricao: " + descricao
        if not topo and nome not in FIXOS:
            raise ValueError("arquivo novo: informe tambem 'descricao'")
        texto = "\n".join(([topo] if topo else []) + corpo) + "\n"
        if len(texto) > LIMITE and len(texto) > len(antigo):
            raise ValueError("arquivo cheio: junte ou encurte linhas usando 'substitui'")
        _salvar(alvo, texto)
    return {"ok": True, "arquivo": nome, "caracteres": len(texto)}


def termos():
    """Termos que disparam o cutucão (um por linha em termos.txt)."""
    texto = _abrir(os.path.join(pasta(), "termos.txt"))
    if not texto:
        return list(TERMOS_INICIAIS)
    return [linha.strip() for linha in texto.splitlines() if linha.strip()]


def adicionar_termo(termo):
    termo = " ".join(str(termo or "").split())
    if not 3 <= len(termo) <= 40:
        raise ValueError("termo deve ter de 3 a 40 caracteres")
    with _TRAVA:
        atuais = termos()
        if normalizar(termo) not in [normalizar(t) for t in atuais]:
            _salvar(os.path.join(pasta(), "termos.txt"), "\n".join(atuais + [termo]) + "\n")
    return {"ok": True}
