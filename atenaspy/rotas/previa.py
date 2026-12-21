"""Prévia do Editor HTML do painel direito.

O código colado na tela é gravado em dados/previa.json e servido em
/previa.html dentro de um iframe com sandbox. Assim o que o agente vê é
exatamente o que está na tela, e o código não roda no documento do app.

Rotas:
    GET  /api/previa/atual   devolve o código guardado
    POST /api/previa         monta a prévia e devolve a url
    POST /api/previa/guardar grava o código (autosave da tela)
"""

import base64
import json
import os
import time

from atenaspy.nucleo import caminhos

LIMITE_CODIGO = 12 * 1024 * 1024

# CSP da prévia: nada de rede, nada de acessar o app. Só o próprio documento.
CSP = ("default-src 'none'; img-src data: blob:; media-src data: blob:; "
       "style-src 'unsafe-inline' data:; script-src 'unsafe-inline'; "
       "font-src data:; form-action 'none'; base-uri 'none'")


def _arquivo():
    return os.path.join(caminhos.dados(), "previa.json")


def _ler():
    try:
        with open(_arquivo(), encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return {"codigo": "", "carimbo": 0}
    if not isinstance(dados, dict):
        return {"codigo": "", "carimbo": 0}
    return {"codigo": str(dados.get("codigo") or ""),
            "carimbo": int(dados.get("carimbo") or 0)}


def _gravar(codigo):
    carimbo = int(time.time() * 1000)
    os.makedirs(caminhos.dados(), exist_ok=True)
    temporario = _arquivo() + ".atenas-tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump({"codigo": codigo, "carimbo": carimbo}, arquivo, ensure_ascii=False)
    os.replace(temporario, _arquivo())
    return carimbo


_FONTES = None
_FONTES_CSS = {
    "literata-normal-latin.woff2": ("Literata", "normal", "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"),
    "literata-normal-latin-ext.woff2": ("Literata", "normal", "U+0100-02BA, U+02BD-02C5, U+1E00-1E9F, U+2C60-2C7F, U+A720-A7FF"),
    "literata-italic-latin.woff2": ("Literata", "italic", "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"),
    "literata-italic-latin-ext.woff2": ("Literata", "italic", "U+0100-02BA, U+02BD-02C5, U+1E00-1E9F, U+2C60-2C7F, U+A720-A7FF"),
    "instrument-sans-normal-latin.woff2": ("Instrument Sans", "normal", "U+0000-00FF, U+0131, U+0152-0153, U+02C6, U+2000-206F, U+20AC, U+2122, U+2212, U+FEFF, U+FFFD"),
    "instrument-sans-normal-latin-ext.woff2": ("Instrument Sans", "normal", "U+0100-02BA, U+02BD-02C5, U+1E00-1E9F, U+2C60-2C7F, U+A720-A7FF"),
    "jetbrains-mono-normal-latin.woff2": ("JetBrains Mono", "normal", "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"),
    "jetbrains-mono-normal-latin-ext.woff2": ("JetBrains Mono", "normal", "U+0100-02BA, U+02BD-02C5, U+1E00-1E9F, U+2C60-2C7F, U+A720-A7FF"),
}


def _estilo_fontes():
    """As fontes locais viram data URI: a CSP da previa so aceita data:."""
    global _FONTES
    if _FONTES is not None:
        return _FONTES
    pasta = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "www", "fontes")
    regras = []
    for arq, (familia, estilo, faixa) in sorted(_FONTES_CSS.items()):
        caminho = os.path.join(pasta, arq)
        try:
            with open(caminho, "rb") as fonte:
                cru = fonte.read()
        except OSError:
            continue
        texto = base64.b64encode(cru).decode("ascii")
        regras.append(
            "@font-face{font-family:'%s';font-style:%s;font-weight:400 700;"
            "font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2');"
            "unicode-range:%s}" % (familia, estilo, texto, faixa))
    _FONTES = "<style data-atenas-fontes>" + "".join(regras) + "</style>"
    return _FONTES


def _com_fontes(corpo):
    """Encaixa o estilo das fontes logo depois de <head>, sem quebrar o doctype."""
    estilo = _estilo_fontes()
    baixo = corpo.lower()
    for marca in ("<head>", "<head "):
        pos = baixo.find(marca)
        if pos >= 0:
            fim = corpo.find(">", pos)
            if fim >= 0:
                return corpo[:fim + 1] + estilo + corpo[fim + 1:]
    return estilo + corpo

def atual(consulta):
    """GET /api/previa/atual — o código guardado, para a tela reabrir igual."""
    dados = _ler()
    return {"codigo": dados["codigo"], "carimbo": dados["carimbo"]}


def guardar(consulta, corpo):
    """POST /api/previa/guardar — autosave do editor."""
    codigo = corpo.get("codigo")
    if not isinstance(codigo, str):
        return {"erro": "campo 'codigo' deve ser texto"}
    if len(codigo.encode("utf-8")) > LIMITE_CODIGO:
        return {"erro": "código grande demais"}
    return {"ok": True, "carimbo": _gravar(codigo)}


def montar(consulta, corpo):
    """POST /api/previa — grava e devolve a url da prévia."""
    codigo = corpo.get("codigo")
    if not isinstance(codigo, str):
        codigo = _ler()["codigo"]
    if len(codigo.encode("utf-8")) > LIMITE_CODIGO:
        return {"erro": "código grande demais"}
    carimbo = _gravar(codigo)
    return {"ok": True, "carimbo": carimbo, "url": f"/previa.html?v={carimbo}"}


def pagina():
    """HTML da prévia, com a CSP junto. Devolve (codigo, bytes, tipo)."""
    dados = _ler()
    corpo = dados["codigo"] or "<!doctype html><p>Nada para mostrar.</p>"
    corpo = _com_fontes(corpo)
    return 200, corpo.encode("utf-8"), "text/html; charset=utf-8"
