"""Árvores da gaveta do painel direito do chat.

São três camadas, cada uma presa a uma base fixa:
- "atenas": a raiz do app inteira (código, telas, configs), para achar as coisas;
- "workspace": a Área de Trabalho;
- "agentes": <raiz>/workspace/agentes, onde ficam as pastas dos agentes.

Aqui se lista, se lê texto, se envia, se baixa (arquivo solto ou pasta em .zip)
e se apaga. Tudo preso à base da camada por _resolver(): nem "..", nem link
simbólico escapam.
"""

import io
import os
import shutil
import time
import zipfile

from atenaspy.nucleo import backup, caminhos

# Nada é oculto por decisão do dono do app: a aba raiz mostra tudo, inclusive
# .git, caches e os backups de dados. O que não se abre é o segredo (token e
# chaves de API), e isso é barrado na leitura, não escondido da lista.
OCULTOS = frozenset()
SEGREDOS = ("token", "segredos.json")
LIMITE_LISTA = 500
LIMITE_LEITURA = 12 * 1024 * 1024
LIMITE_ENVIO = 12 * 1024 * 1024
LIMITE_LEITURA_BIN = 40 * 1024 * 1024
LIMITE_ZIP = 200 * 1024 * 1024
LIMITE_BAIXA = 50
LIMITE_ESCRITA = 12 * 1024 * 1024

BASES = {
    "atenas": lambda: caminhos.raiz(),
    "workspace": lambda: os.path.join(caminhos.raiz(), "workspace"),
    "agentes": lambda: os.path.join(caminhos.raiz(), "workspace", "agentes"),
}


def base(nome):
    """Caminho absoluto da camada, ou None se o nome não existe."""
    funcao = BASES.get(str(nome or "").strip())
    return funcao() if funcao else None


def _resolver(nome, rel, precisa_existir=True):
    """Caminho relativo -> absoluto, preso à base da camada."""
    raiz = base(nome)
    if not raiz:
        return None, "Camada desconhecida."
    base_abs = os.path.realpath(raiz)
    bruto = str(rel or "").strip().strip("/")
    alvo = os.path.realpath(os.path.join(base_abs, bruto)) if bruto else base_abs

    if alvo != base_abs and not alvo.startswith(base_abs + os.sep):
        return None, "Fora desta camada."
    if alvo != base_abs and any(p in OCULTOS for p in alvo[len(base_abs):].split(os.sep)):
        return None, "Pasta oculta."
    # O segredo do app (token e chaves de API) aparece na lista, mas não se
    # abre nem se regrava pela tela: é a única exceção à regra de mostrar tudo.
    protegidos = {os.path.realpath(os.path.join(caminhos.dados(), nome))
                  for nome in SEGREDOS}
    if os.path.realpath(alvo) in protegidos:
        return None, "Segredo do app: não se abre pela tela."
    if precisa_existir and not os.path.exists(alvo):
        return None, "Não existe."
    return alvo, None


def _relativo(nome, absoluto):
    return os.path.relpath(absoluto, os.path.realpath(base(nome))).replace(os.sep, "/")


def _texto(consulta, chave):
    valores = consulta.get(chave) or [""]
    return valores[0] if isinstance(valores, list) else str(valores)


def listar(consulta):
    """Lista uma pasta da camada: subpastas primeiro, depois arquivos."""
    nome = _texto(consulta, "raiz") or "atenas"
    alvo, erro = _resolver(nome, _texto(consulta, "caminho"))
    if erro:
        return {"erro": erro}
    if not os.path.isdir(alvo):
        return {"erro": "Não é uma pasta."}

    pastas, arquivos = [], []
    try:
        with os.scandir(alvo) as it:
            for entrada in it:
                if entrada.name in OCULTOS or entrada.name.endswith(".atenas-tmp"):
                    continue
                try:
                    info = entrada.stat()
                except OSError:
                    continue
                item = {"nome": entrada.name, "caminho": _relativo(nome, entrada.path)}
                if entrada.is_dir():
                    pastas.append(dict(item, tipo="pasta"))
                else:
                    arquivos.append(dict(item, tipo="arquivo", tamanho=info.st_size))
                if len(pastas) + len(arquivos) >= LIMITE_LISTA:
                    break
    except OSError as exc:
        return {"erro": f"Não foi possível ler a pasta: {exc}"}

    pastas.sort(key=lambda x: x["nome"].lower())
    arquivos.sort(key=lambda x: x["nome"].lower())
    itens = pastas + arquivos
    return {
        "raiz": nome,
        "caminho": "" if os.path.realpath(alvo) == os.path.realpath(base(nome))
                   else _relativo(nome, alvo),
        "itens": itens,
        "truncado": len(itens) >= LIMITE_LISTA,
    }


def ler(consulta):
    """Texto de um arquivo da camada. Binário é recusado, não lido errado."""
    nome = _texto(consulta, "raiz") or "atenas"
    alvo, erro = _resolver(nome, _texto(consulta, "caminho"))
    if erro:
        return {"erro": erro}
    if not os.path.isfile(alvo):
        return {"erro": "Não é um arquivo."}

    tamanho = os.path.getsize(alvo)
    if tamanho > LIMITE_LEITURA:
        return {f"erroArquivo grande demais para abrir aqui ({tamanho // 1024} KB)."}

    with open(alvo, "rb") as arquivo:
        bruto = arquivo.read()
    if b"\x00" in bruto[:8000]:
        return {"erro": "Parece binário; a tela só abre texto."}
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    return {"caminho": _relativo(nome, alvo), "conteudo": texto, "tamanho": tamanho}


def _zipar(achados):
    """Monta um .zip em memória a partir de [(caminho, bytes)]."""
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as pacote:
        for rel, dados in achados:
            pacote.writestr(rel, dados)
    return memoria.getvalue()


def baixar(consulta):
    """Devolve (codigo, bytes, tipo) — não é JSON.

    Um arquivo devolve ele mesmo, com o nome do disco; uma pasta ou vários
    itens devolvem um .zip preservando a estrutura.
    """
    nome = _texto(consulta, "raiz") or "atenas"
    itens = consulta.get("caminho") or []
    if isinstance(itens, str):
        itens = [itens]
    limpos = [str(x or "").strip() for x in itens if str(x or "").strip()]
    if not limpos:
        raise ValueError("Nenhum arquivo escolhido.")
    if len(limpos) > LIMITE_BAIXA:
        raise ValueError(f"Escolha até {LIMITE_BAIXA} itens de uma vez.")

    achados, tem_pasta, total = [], False, 0
    for rel in limpos:
        alvo, erro = _resolver(nome, rel)
        if erro:
            raise ValueError(f"{rel}: {erro}")
        if os.path.isdir(alvo):
            tem_pasta = True
            for pasta, pastas, nomes in os.walk(alvo):
                pastas[:] = sorted(p for p in pastas if p not in OCULTOS)
                for arquivo in sorted(nomes):
                    cheio = os.path.join(pasta, arquivo)
                    try:
                        tamanho = os.path.getsize(cheio)
                        if tamanho > LIMITE_LEITURA_BIN:
                            continue
                        total += tamanho
                        if total > LIMITE_ZIP:
                            raise ValueError(f"Pasta grande demais para baixar (limite {LIMITE_ZIP // 1024 // 1024} MB).")
                        with open(cheio, "rb") as f:
                            achados.append((_relativo(nome, cheio), f.read()))
                    except OSError:
                        continue
            continue
        try:
            tamanho = os.path.getsize(alvo)
            if tamanho > LIMITE_LEITURA_BIN:
                raise ValueError(f"Arquivo grande demais para baixar ({tamanho // 1024} KB).")
            total += tamanho
            if total > LIMITE_ZIP:
                raise ValueError(f"Grande demais para baixar (limite {LIMITE_ZIP // 1024 // 1024} MB).")
            with open(alvo, "rb") as arquivo:
                achados.append((_relativo(nome, alvo), arquivo.read()))
        except OSError as exc:
            raise ValueError(f"Não foi possível ler: {exc}")

    if not achados:
        raise ValueError("Nada para baixar.")
    if len(achados) == 1 and not tem_pasta:
        rel, dados = achados[0]
        return 200, dados, "application/octet-stream"
    return 200, _zipar(achados), "application/zip"


def gravar(consulta, corpo):
    """Grava texto num arquivo da camada. Backup antes, troca atômica."""
    nome = str(corpo.get("raiz") or "atenas")
    rel = str(corpo.get("caminho") or "").strip().strip("/")
    if not rel:
        return {"erro": "Escolha um nome para o arquivo."}
    conteudo = corpo.get("conteudo")
    if not isinstance(conteudo, str):
        return {"erro": "campo 'conteudo' deve ser texto"}
    bruto = conteudo.encode("utf-8")
    if len(bruto) > LIMITE_ESCRITA:
        return {"erro": f"Conteúdo grande demais (limite {LIMITE_ESCRITA // 1024} KB)."}

    alvo, erro = _resolver(nome, rel)
    if erro:
        # arquivo novo: o pai precisa existir e o caminho tem de ser válido
        if erro != "Não existe.":
            return {"erro": erro}
        alvo, erro = _resolver(nome, rel, precisa_existir=False)
        if erro:
            return {"erro": erro}
    if os.path.isdir(alvo):
        return {"erro": "É uma pasta."}

    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    if os.path.exists(alvo):
        backup.guardar(alvo, caminhos.raiz(), caminhos.backups())
    try:
        temporario = alvo + ".atenas-tmp"
        with open(temporario, "wb") as arquivo:
            arquivo.write(bruto)
        os.replace(temporario, alvo)
    except OSError as exc:
        return {"erro": f"Não foi possível gravar: {exc}"}
    return {"ok": True, "caminho": _relativo(nome, alvo), "tamanho": len(bruto)}


def apagar(consulta, corpo):
    """Apaga arquivo ou pasta de uma camada, sempre com cópia antes."""
    nome = str(corpo.get("raiz") or "atenas")
    alvo, erro = _resolver(nome, str(corpo.get("caminho") or ""))
    if erro:
        return {"erro": erro}
    raiz_abs = os.path.realpath(base(nome))
    if alvo == raiz_abs:
        return {"erro": "Não dá para apagar a raiz desta camada."}
    if os.path.isdir(alvo):
        if not corpo.get("recursivo"):
            return {"erro": "É uma pasta: envie 'recursivo': true para apagar."}
        destino = os.path.join(caminhos.backups(),
                               f"{nome}_pasta_{os.path.basename(alvo)}_{int(time.time() * 1000)}")
        try:
            shutil.copytree(alvo, destino)
        except OSError as exc:
            return {"erro": f"Não foi possível fazer a cópia: {exc}"}
        shutil.rmtree(alvo, ignore_errors=True)
    else:
        backup.guardar(alvo, caminhos.raiz(), caminhos.backups())
        try:
            os.remove(alvo)
        except OSError as exc:
            return {"erro": f"Não foi possível apagar: {exc}"}
    return {"ok": True}


def enviar(consulta, corpo):
    """Grava bytes numa pasta da camada. Nunca sobrescreve."""
    nome = _texto(consulta, "raiz") or "atenas"
    rel_pasta = _texto(consulta, "caminho")
    nome_arquivo = str(corpo.get("nome") or "").strip()
    dados = corpo.get("dados_base64") or ""
    if not nome_arquivo or "/" in nome_arquivo or "\\" in nome_arquivo or nome_arquivo in (".", ".."):
        return {"erro": "Nome de arquivo inválido."}
    if not dados:
        return {"erro": "Arquivo vazio."}
    import base64
    try:
        bruto = base64.b64decode(dados, validate=True)
    except (ValueError, base64.binascii.Error):
        return {"erro": "dados_base64 inválido."}
    if len(bruto) > LIMITE_ENVIO:
        return {"erro": f"Arquivo grande demais (limite {LIMITE_ENVIO // 1024 // 1024} MB)."}

    alvo, erro = _resolver(nome, rel_pasta)
    if erro:
        return {"erro": erro}
    if not os.path.isdir(alvo):
        return {"erro": "A pasta de destino não existe."}
    destino = os.path.join(alvo, nome_arquivo)
    if os.path.exists(destino):
        return {"erro": f"Já existe um arquivo chamado \"{nome_arquivo}\" nesta pasta."}
    try:
        with open(destino, "wb") as arquivo:
            arquivo.write(bruto)
    except OSError as exc:
        return {"erro": f"Não foi possível gravar: {exc}"}
    return {"ok": True, "caminho": _relativo(nome, destino), "tamanho": len(bruto)}
