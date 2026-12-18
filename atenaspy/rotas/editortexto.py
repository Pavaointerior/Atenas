"""Editor de texto do painel direito do chat.

Duas raízes, e só duas:

- PASTA DO EDITOR: <raiz>/Editor de texto. É onde os arquivos nascem e onde
  o botão Salvar grava. Criada na primeira vez.
- SDCARD: /sdcard (ou /storage/emulated/0). SÓ LEITURA, para abrir arquivo de
  fora. Nada é gravado aqui.

O acesso ao sdcard é um "abrir", não um "navegar": lista pasta, mas não aceita
que o caminho saia da raiz escolhida, nem por "..", nem por link simbólico.
Toda gravação faz backup antes, como no resto do Atenas.
"""

import os

from atenaspy.nucleo import backup, caminhos

# Nome que aparece na tela e vira pasta dentro da raiz do app.
NOME = "Editor de texto"

# Raiz de leitura do sdcard. O primeiro que existir vale.
_CANDIDATOS_SDCARD = ("/sdcard", "/storage/emulated/0")

LIMITE_LISTA = 500
LIMITE_LEITURA = 12 * 1024 * 1024
LIMITE_ESCRITA = 12 * 1024 * 1024

OCULTOS = {".git", "node_modules", "__pycache__", ".thumbnails", ".thumbdata"}

# Extensões que o editor abre como texto. O resto é recusado com aviso.
TEXTO = {
    ".txt", ".md", ".markdown", ".json", ".js", ".mjs", ".ts", ".jsx", ".tsx",
    ".css", ".scss", ".html", ".htm", ".xml", ".svg", ".csv", ".tsv", ".log",
    ".py", ".sh", ".bash", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf",
    ".sql", ".java", ".c", ".h", ".cpp", ".rs", ".go", ".rb", ".php", ".lua",
    ".env", ".bat", ".ps1", ".vtt", ".srt",
}


# ---------------------------------------------------------------- raízes

def pasta():
    """Caminho absoluto de <raiz>/Editor de texto, criada se faltar."""
    alvo = os.path.join(caminhos.raiz(), NOME)
    os.makedirs(alvo, exist_ok=True)
    return alvo


def sdcard():
    """Raiz do sdcard, ou None se o aparelho não expõe nenhuma."""
    for candidato in _CANDIDATOS_SDCARD:
        if os.path.isdir(candidato):
            return os.path.realpath(candidato)
    return None


def raizes():
    """As duas raízes que a tela pode pedir, por nome."""
    return {"editor": pasta(), "sdcard": sdcard()}


# ------------------------------------------------------- caminho seguro

def _resolver(onde, rel, precisa_existir=True):
    """Converte o caminho relativo da tela em absoluto, preso à raiz.

    Devolve (caminho, erro). O realpath é o que impede a fuga: ".." e link
    simbólico resolvem para fora da base e caem no erro.
    """
    bases = raizes()
    if onde not in bases:
        return None, "Origem desconhecida."
    base = bases[onde]
    if not base:
        return None, "O sdcard não está acessível neste aparelho."

    bruto = str(rel or "").strip().strip("/")
    alvo = os.path.realpath(os.path.join(base, bruto)) if bruto else base

    if alvo != base and not alvo.startswith(base + os.sep):
        return None, "Fora desta pasta."
    if alvo != base and any(p in OCULTOS for p in alvo[len(base):].split(os.sep)):
        return None, "Pasta oculta."
    if precisa_existir and not os.path.exists(alvo):
        return None, "Não existe."
    return alvo, None


def _relativo(onde, absoluto):
    base = raizes()[onde]
    return os.path.relpath(absoluto, base).replace(os.sep, "/")


def _eh_texto(nome):
    ext = os.path.splitext(nome)[1].lower()
    return ext in TEXTO or not ext


# ------------------------------------------------------------------ ações

def listar(consulta):
    """Lista uma pasta: subpastas primeiro, depois os arquivos de texto."""
    onde = _texto(consulta, "raiz") or "editor"
    rel = _texto(consulta, "caminho")
    alvo, erro = _resolver(onde, rel)
    if erro:
        return {"erro": erro}
    if not os.path.isdir(alvo):
        return {"erro": "Não é uma pasta."}

    pastas, arquivos = [], []
    try:
        with os.scandir(alvo) as it:
            for entrada in it:
                if entrada.name in OCULTOS:
                    continue
                try:
                    eh_dir = entrada.is_dir()
                except OSError:
                    continue
                if eh_dir:
                    pastas.append({"nome": entrada.name, "tipo": "pasta"})
                else:
                    arquivos.append({
                        "nome": entrada.name,
                        "tipo": "arquivo",
                        "texto": _eh_texto(entrada.name),
                        "bytes": entrada.stat().st_size,
                    })
    except PermissionError:
        return {"erro": "Sem permissão para ler esta pasta."}
    except OSError as erro_os:
        return {"erro": f"Falha ao ler: {erro_os}"}

    pastas.sort(key=lambda x: x["nome"].lower())
    arquivos.sort(key=lambda x: x["nome"].lower())
    itens = (pastas + arquivos)[:LIMITE_LISTA]
    return {
        "raiz": onde,
        "caminho": _relativo(onde, alvo) if alvo != raizes()[onde] else "",
        "itens": itens,
        "gravavel": onde == "editor",
    }


def ler(consulta):
    """Devolve o texto de um arquivo. Só texto, só dentro da raiz."""
    onde = _texto(consulta, "raiz") or "editor"
    rel = _texto(consulta, "caminho")
    alvo, erro = _resolver(onde, rel)
    if erro:
        return {"erro": erro}
    if os.path.isdir(alvo):
        return {"erro": "É uma pasta."}

    nome = os.path.basename(alvo)
    tamanho = os.path.getsize(alvo)
    if not _eh_texto(nome):
        return {"erro": "Este arquivo não é texto. O editor não abre."}
    if tamanho > LIMITE_LEITURA:
        return {"erro": f"Grande demais ({tamanho // 1024} KB). O limite é {LIMITE_LEITURA // 1024} KB."}

    try:
        with open(alvo, encoding="utf-8", errors="replace") as arquivo:
            texto = arquivo.read()
    except PermissionError:
        return {"erro": "Sem permissão para abrir este arquivo."}
    except OSError as erro_os:
        return {"erro": f"Falha ao abrir: {erro_os}"}

    return {
        "raiz": onde,
        "caminho": _relativo(onde, alvo),
        "nome": nome,
        "texto": texto,
        "bytes": tamanho,
        "gravavel": onde == "editor",
    }


def gravar(consulta, corpo):
    """Grava o texto em <raiz>/Editor de texto. Sempre aqui, nunca fora.

    O sdcard é recusado de propósito: o editor abre de lá, mas salva na pasta
    dele. Assim não há como sobrescrever arquivo do aparelho sem querer.
    """
    onde = str(corpo.get("raiz") or "editor")
    if onde != "editor":
        return {"erro": "O editor só grava na pasta Editor de texto."}

    bruto = str(corpo.get("caminho") or "").strip().strip("/")
    if not bruto:
        return {"erro": "Escolha um nome para o arquivo."}

    alvo, erro = _resolver("editor", bruto, precisa_existir=False)
    if erro:
        return {"erro": erro}
    if os.path.isdir(alvo):
        return {"erro": "Este nome é de uma pasta."}

    conteudo = corpo.get("conteudo")
    texto = "" if conteudo is None else str(conteudo)
    if len(texto.encode("utf-8")) > LIMITE_ESCRITA:
        return {"erro": f"Texto grande demais. O limite é {LIMITE_ESCRITA // 1024} KB."}

    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    if os.path.exists(alvo):
        backup.guardar(alvo, caminhos.raiz(), caminhos.backups())

    try:
        temporario = alvo + ".atenas-tmp"
        with open(temporario, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)
        os.replace(temporario, alvo)   # troca atômica: nunca fica meio arquivo
    except PermissionError:
        return {"erro": "Sem permissão para gravar aqui."}
    except OSError as erro_os:
        return {"erro": f"Falha ao gravar: {erro_os}"}

    return {
        "ok": True,
        "raiz": "editor",
        "caminho": _relativo("editor", alvo),
        "nome": os.path.basename(alvo),
        "bytes": len(texto.encode("utf-8")),
    }


def excluir(consulta, corpo):
    """Apaga um arquivo da pasta do editor (com backup antes)."""
    onde = str(corpo.get("raiz") or "editor")
    if onde != "editor":
        return {"erro": "Do sdcard o editor não apaga nada."}
    alvo, erro = _resolver("editor", str(corpo.get("caminho") or ""))
    if erro:
        return {"erro": erro}
    if os.path.isdir(alvo):
        return {"erro": "É uma pasta. Apagar pasta não é por aqui."}
    backup.guardar(alvo, caminhos.raiz(), caminhos.backups())
    try:
        os.remove(alvo)
    except OSError as erro_os:
        return {"erro": f"Falha ao apagar: {erro_os}"}
    return {"ok": True}


def recentes(consulta):
    """Os arquivos mais novos da pasta do editor, para abrir rápido."""
    base = pasta()
    achados = []
    for raiz, pastas, arquivos in os.walk(base):
        pastas[:] = [p for p in pastas if p not in OCULTOS]
        for nome in arquivos:
            if not _eh_texto(nome):
                continue
            caminho = os.path.join(raiz, nome)
            try:
                achados.append((os.path.getmtime(caminho), _relativo("editor", caminho)))
            except OSError:
                continue
    achados.sort(reverse=True)
    return {"itens": [{"caminho": c, "nome": os.path.basename(c)} for _, c in achados[:20]]}


def formatos(consulta):
    """A lista de extensões que o editor abre, para a tela poder mostrar.

    Fica aqui, e não escrita na tela: assim o que o editor aceita e o que a
    tela diz são a mesma lista, e não duas que se separam com o tempo.
    """
    return {
        "extensoes": sorted(TEXTO),
        "arquivo_sem_extensao": True,
        "limite_kb": LIMITE_LEITURA // 1024,
        "pastas": [NOME, "sdcard (só leitura)"],
    }


def _texto(consulta, chave):
    valores = consulta.get(chave) or [""]
    return valores[0] if isinstance(valores, list) else str(valores)
