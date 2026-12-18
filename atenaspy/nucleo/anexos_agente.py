"""Anexos do chat vistos pelo agente: onde ficam, o que cada modo abre e como
entram na mensagem.

Não importa `agente.py` (evita ciclo): quem chama passa o que falta.
"""

import json
import os
import posixpath

from atenaspy.nucleo import caminhos

PASTA = "anexos"
LIMITE_TEXTO_DIRETO = 100 * 1024  # texto até aqui já entra na própria mensagem
TRECHO_LER = 7000  # caracteres por chamada da ferramenta `ler`


def em_anexos(caminho):
    """True quando o caminho está dentro de anexos/ (sem escapar por `..`)."""
    texto = posixpath.normpath(str(caminho or "").strip().lstrip("/") or ".")
    return texto == PASTA or texto.startswith(PASTA + "/")


def liberado(caminho, so_anexos, dentro_de_projetos):
    """Leitura: anexos/ é de todos os agentes; no modo mínimo é a única pasta."""
    return em_anexos(caminho) or (not so_anexos and bool(dentro_de_projetos))


def trecho(resultado, inicio, limite):
    """Só um pedaço do texto lido, com `proximo` para continuar a leitura."""
    texto = resultado.get("conteudo") or ""
    total = len(texto)
    try:
        inicio = max(0, int(inicio or 0))
    except (TypeError, ValueError):
        inicio = 0
    fim = min(total, inicio + TRECHO_LER)
    while True:
        dados = {"caminho": resultado.get("caminho"), "tamanho": resultado.get("tamanho")}
        if inicio or fim < total:
            dados["inicio"] = inicio
            dados["total"] = total
        if fim < total:
            dados["proximo"] = fim
        dados["conteudo"] = texto[inicio:fim]
        if fim - inicio <= 200 or len(json.dumps(dados, ensure_ascii=False)) <= limite - 100:
            return dados
        fim = inicio + (fim - inicio) * 9 // 10


def _tamanho_legivel(valor):
    try:
        valor = int(valor)
    except (TypeError, ValueError):
        return ""
    if valor >= 1048576:
        return "{:.1f} MB".format(valor / 1048576)
    return "{} KB".format(max(1, valor // 1024))


def linha(anexo, reduzida=False):
    """Linha que avisa o modelo do anexo e de onde abri-lo."""
    nome = str(anexo.get("nome") or "")
    caminho = str(anexo.get("caminho") or "")
    if not caminho or not em_anexos(caminho):
        return "📌 Anexo: " + nome
    tam = _tamanho_legivel(anexo.get("tamanho"))
    texto = "📌 Anexo: {} → {}{}".format(nome, caminho, " ({})".format(tam) if tam else "")
    if reduzida:
        return texto + " — a imagem enviada é uma cópia reduzida; o original está nesse caminho (ver_imagem)"
    return texto + " — abra com ler (texto) ou ver_imagem (imagem)"


def texto_pequeno(anexo):
    """Texto de até 100 KB que já entra na mensagem (poupa uma chamada de ler)."""
    caminho = str(anexo.get("caminho") or "")
    if not caminho or not em_anexos(caminho):
        return ""
    try:
        alvo = caminhos.resolver(caminho)
        if os.path.getsize(alvo) > LIMITE_TEXTO_DIRETO:
            return ""
        with open(alvo, "rb") as arquivo:
            return arquivo.read().decode("utf-8")
    except (OSError, ValueError, UnicodeDecodeError):
        return ""


def linhas_do_turno(anexos, eh_imagem):
    """Linhas de texto dos anexos da mensagem que está sendo enviada."""
    linhas = [linha(a, eh_imagem(a)) for a in anexos
              if str(a.get("nome") or "") and (not eh_imagem(a) or a.get("caminho"))]
    for anexo in anexos:
        if not eh_imagem(anexo):
            conteudo = texto_pequeno(anexo)
            if conteudo:
                linhas.append("--- conteúdo de {} ---\n{}\n--- fim ---".format(
                    anexo.get("nome"), conteudo))
    return linhas


def acrescentar_historico(item, anexos):
    """Nos turnos seguintes o modelo só recebe o caminho, para reabrir o arquivo."""
    linhas = [linha(a) for a in (anexos or ()) if isinstance(a, dict) and a.get("caminho")]
    if linhas and item.get("role") == "user" and isinstance(item.get("content"), str):
        item["content"] = (item["content"] + "\n" if item["content"] else "") + "\n".join(linhas)


def registro(anexo):
    """O que a sessão guarda de cada anexo (a imagem em si nunca é gravada)."""
    dados = {"nome": str(anexo.get("nome") or ""), "tipo": str(anexo.get("tipo") or "")}
    caminho = str(anexo.get("caminho") or "")
    if caminho and em_anexos(caminho):
        dados["caminho"] = caminho[:300]
        try:
            dados["tamanho"] = int(anexo.get("tamanho") or 0)
        except (TypeError, ValueError):
            pass
    return dados
