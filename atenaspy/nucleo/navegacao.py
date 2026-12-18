"""Navegação do agente: ver a página, clicar, digitar, rolar e tirar print.

Usa a mesma WebView nativa da tela do navegador (nucleo/navegador.py): o que o
agente faz é o que você vê ao abrir a tela. Cada ação devolve a página já
atualizada (texto + lista numerada do que dá para clicar), para o agente não
gastar um passo só para olhar.

Quem manda: com a tela do navegador aberta e no modo "usuario", as ações do
agente são recusadas. Com a tela fechada, o agente assume sozinho. Só ler
(ver e print) nunca é recusado.
"""

import base64
import json
import threading
import time

from atenaspy.nucleo import navegador

MAX_ITENS = 50
MAX_TEXTO = 2000
LARGURA_PRINT = 900
PRAZO_JS = 6.0
DIRECOES = ("baixo", "cima", "topo", "fim")

_retorno = {"classe": None}

# ---------------- JavaScript que roda dentro da página ----------------

_VER = r"""
var MAX = __MAX__, LIM = __TEXTO__;
var SEL = 'a[href],button,input,textarea,select,summary,[role="button"],[role="link"],[role="tab"],[role="menuitem"],[role="checkbox"],[role="switch"],[role="option"],[onclick],[contenteditable=""],[contenteditable="true"]';
var velhos = document.querySelectorAll('[data-atn]');
for (var i = 0; i < velhos.length; i++) { velhos[i].removeAttribute('data-atn'); }
var vw = window.innerWidth, vh = window.innerHeight, itens = [];
function tipo(e) {
  var t = e.tagName.toLowerCase(), r = e.getAttribute('role');
  if (t === 'a' || r === 'link') { return 'link'; }
  if (t === 'textarea' || e.isContentEditable) { return 'campo'; }
  if (t === 'select') { return 'lista'; }
  if (t === 'input') {
    var k = (e.type || 'text').toLowerCase();
    if (k === 'checkbox') { return 'caixa'; }
    if (k === 'radio') { return 'opção'; }
    if (k === 'submit' || k === 'button' || k === 'image' || k === 'reset') { return 'botão'; }
    return 'campo';
  }
  return 'botão';
}
function rotulo(e) {
  var campo = e.tagName === 'INPUT' || e.tagName === 'TEXTAREA' || e.tagName === 'SELECT';
  var s = e.getAttribute('aria-label') || (campo ? '' : e.innerText) || e.placeholder || e.title || e.alt || (e.type === 'submit' || e.type === 'button' ? e.value : '') || e.name || '';
  if (!s && e.querySelector) { var img = e.querySelector('img[alt]'); if (img) { s = img.alt; } }
  if (!s && e.id) { var l = document.querySelector('label[for="' + e.id + '"]'); if (l) { s = l.innerText; } }
  return String(s).replace(/\s+/g, ' ').trim().slice(0, 60);
}
var nos = document.querySelectorAll(SEL);
for (var j = 0; j < nos.length && itens.length < MAX; j++) {
  var e = nos[j], r = e.getBoundingClientRect();
  if (r.width < 2 || r.height < 2 || r.bottom <= 0 || r.top >= vh || r.right <= 0 || r.left >= vw) { continue; }
  var cs = getComputedStyle(e);
  if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) === 0) { continue; }
  var t = tipo(e), n = itens.length + 1, item = { n: n, t: t, r: rotulo(e) };
  if (t === 'campo' || t === 'lista') {
    if (e.type === 'password') { item.v = '••••'; }
    else {
      var v = e.isContentEditable ? e.innerText : e.value;
      if (v) { item.v = String(v).slice(0, 40); }
    }
  }
  if (t === 'caixa' || t === 'opção') { item.m = !!e.checked; }
  if (e.disabled) { item.d = true; }
  e.setAttribute('data-atn', n);
  itens.push(item);
}
var texto = (document.body ? document.body.innerText : '').replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
var total = Math.max(document.documentElement.scrollHeight, 1);
return JSON.stringify({ url: location.href, titulo: document.title, texto: texto.slice(0, LIM),
  cortado: texto.length > LIM, y: Math.round(window.scrollY), altura: vh, total: total, itens: itens });
"""

_ACHAR = r"""
var e = document.querySelector('[data-atn="__N__"]');
if (!e) { return JSON.stringify({ erro: 'o elemento __N__ não existe mais; chame nav_ver para renovar a lista' }); }
e.scrollIntoView({ block: 'center', inline: 'center' });
if (e.focus) { e.focus(); }
"""

_CLICAR = _ACHAR + r"""
e.click();
return JSON.stringify({ ok: true });
"""

_DIGITAR = _ACHAR + r"""
var texto = __TEXTO__;
var tag = e.tagName.toLowerCase();
if (tag === 'select') {
  var achou = false;
  for (var i = 0; i < e.options.length; i++) {
    var o = e.options[i];
    if (o.value === texto || o.text.trim().toLowerCase() === texto.toLowerCase()) { e.value = o.value; achou = true; break; }
  }
  if (!achou) { return JSON.stringify({ erro: 'a lista não tem a opção "' + texto + '"' }); }
  e.dispatchEvent(new Event('input', { bubbles: true }));
  e.dispatchEvent(new Event('change', { bubbles: true }));
} else if (e.isContentEditable) {
  e.textContent = texto;
  e.dispatchEvent(new InputEvent('input', { bubbles: true, data: texto, inputType: 'insertText' }));
} else if (tag === 'input' || tag === 'textarea') {
  var proto = tag === 'textarea' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, 'value').set.call(e, texto);
  e.dispatchEvent(new Event('input', { bubbles: true }));
  e.dispatchEvent(new Event('change', { bubbles: true }));
} else {
  return JSON.stringify({ erro: 'o elemento __N__ não aceita texto' });
}
if (__ENVIAR__) {
  var tecla = { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true };
  var livre = e.dispatchEvent(new KeyboardEvent('keydown', tecla));
  e.dispatchEvent(new KeyboardEvent('keypress', tecla));
  e.dispatchEvent(new KeyboardEvent('keyup', tecla));
  if (livre && e.form) { try { e.form.requestSubmit(); } catch (x) { e.form.submit(); } }
}
return JSON.stringify({ ok: true });
"""

_ROLAR = r"""
var d = '__D__', h = window.innerHeight;
if (d === 'baixo') { window.scrollBy(0, h * 0.8); }
else if (d === 'cima') { window.scrollBy(0, -h * 0.8); }
else if (d === 'topo') { window.scrollTo(0, 0); }
else { window.scrollTo(0, document.documentElement.scrollHeight); }
return JSON.stringify({ ok: true });
"""


# ---------------- ponte Python <-> JavaScript ----------------

def _classe_retorno():
    """Ouvinte que recebe o resultado do JavaScript (criado uma vez)."""
    if _retorno["classe"] is None:
        from jnius import PythonJavaClass, java_method

        class Retorno(PythonJavaClass):
            __javainterfaces__ = ["android/webkit/ValueCallback"]
            __javacontext__ = "app"

            def __init__(self, resposta, pronto):
                super().__init__()
                self.resposta = resposta
                self.pronto = pronto

            @java_method("(Ljava/lang/Object;)V")
            def onReceiveValue(self, valor):
                self.resposta["bruto"] = None if valor is None else str(valor)
                self.pronto.set()

        _retorno["classe"] = Retorno
    return _retorno["classe"]


def _js(corpo, prazo=PRAZO_JS):
    """Roda o corpo na página atual e devolve o dicionário que ele retornou."""
    if navegador._g["view"] is None:
        raise ValueError("o navegador ainda não foi aberto: use nav_abrir")
    script = "(function(){try{" + corpo + "}catch(e){return JSON.stringify({erro:String(e)});}})()"
    resposta, pronto = {}, threading.Event()

    def alvo(caixa):
        retorno = _classe_retorno()(resposta, pronto)
        resposta["retorno"] = retorno  # mantém vivo até o Android chamar
        navegador._g["view"].evaluateJavascript(script, retorno)
        caixa["ok"] = True

    navegador._ui(alvo)
    if not pronto.wait(prazo):
        raise OSError("a página não respondeu ao comando")
    bruto = resposta.get("bruto")
    if not bruto or bruto == "null":
        raise OSError("a página não devolveu nada (ainda carregando?)")
    dados = json.loads(json.loads(bruto))
    if dados.get("erro"):
        raise ValueError(dados["erro"])
    return dados


def _controle():
    """O agente só mexe quando você não está mexendo."""
    if not navegador.disponivel():
        raise ValueError("o navegador do agente só existe dentro do APK")
    atual = navegador.estado()
    if atual["modo"] == "usuario" and atual["visivel"]:
        raise ValueError(
            "o usuário está usando o navegador agora. Avise que ele precisa tocar em "
            "'Você' para passar o controle ao agente e espere.")
    if atual["modo"] != "agente":
        navegador.definir_modo("agente")


def _assentar(prazo=8.0):
    """Espera a página terminar de carregar e se acomodar."""
    time.sleep(0.5)
    fim = time.monotonic() + prazo
    while time.monotonic() < fim:
        if navegador.estado()["progresso"] >= 100:
            break
        time.sleep(0.3)
    time.sleep(0.4)


def _inteiro(valor):
    try:
        n = int(valor)
    except (TypeError, ValueError):
        raise ValueError("n deve ser o número de um elemento da lista de nav_ver") from None
    if n < 1:
        raise ValueError("n deve ser o número de um elemento da lista de nav_ver")
    return n


# ---------------- a página, em texto ----------------

def _formatar(d):
    total = max(int(d.get("total") or 1), 1)
    topo = round(100 * int(d.get("y") or 0) / total)
    base = min(100, topo + round(100 * int(d.get("altura") or 0) / total))
    linhas = [
        "Página: {} <{}>".format(d.get("titulo") or "(sem título)", d.get("url")),
        "A tela mostra de {}% a {}% da página.".format(topo, base),
    ]
    itens = d.get("itens") or []
    if itens:
        linhas.append("Elementos da tela (número · tipo · nome):")
        for i in itens:
            linha = "{} · {} · {}".format(i["n"], i["t"], i.get("r") or "(sem nome)")
            if "v" in i:
                linha += ' = "{}"'.format(i["v"])
            if "m" in i:
                linha += " [marcado]" if i["m"] else " [desmarcado]"
            if i.get("d"):
                linha += " [desativado]"
            linhas.append(linha)
    else:
        linhas.append("Nenhum elemento clicável na tela: use nav_rolar ou nav_print.")
    texto = d.get("texto") or ""
    if texto:
        linhas.append("Texto da página" + (" (começo)" if d.get("cortado") else "") + ":")
        linhas.append(texto)
    return "\n".join(linhas)


def _pagina():
    corpo = _VER.replace("__MAX__", str(MAX_ITENS)).replace("__TEXTO__", str(MAX_TEXTO))
    return {"ok": True, "pagina": _formatar(_js(corpo))}


# ---------------- ferramentas do agente ----------------

def abrir(url):
    _controle()
    navegador.abrir(url)
    _assentar()
    return _pagina()


def ver():
    return _pagina()


def clicar(n):
    _controle()
    _js(_CLICAR.replace("__N__", str(_inteiro(n))))
    _assentar()
    return _pagina()


def digitar(n, texto, enviar=False):
    _controle()
    corpo = (_DIGITAR.replace("__N__", str(_inteiro(n)))
             .replace("__ENVIAR__", "true" if enviar else "false")
             .replace("__TEXTO__", json.dumps(str(texto or ""))))
    _js(corpo)
    _assentar()
    return _pagina()


def rolar(direcao="baixo"):
    if direcao not in DIRECOES:
        raise ValueError("direcao deve ser: " + ", ".join(DIRECOES))
    _controle()
    _js(_ROLAR.replace("__D__", direcao))
    time.sleep(0.6)
    return _pagina()


def voltar():
    _controle()
    navegador.acao("voltar")
    _assentar()
    return _pagina()


def captura():
    """Screenshot da WebView, no formato que o laço do agente entrega ao modelo."""
    if navegador._g["view"] is None:
        raise ValueError("o navegador ainda não foi aberto: use nav_abrir")

    def alvo(caixa):
        from jnius import autoclass

        Bitmap = autoclass("android.graphics.Bitmap")
        Config = autoclass("android.graphics.Bitmap$Config")
        Canvas = autoclass("android.graphics.Canvas")
        Formato = autoclass("android.graphics.Bitmap$CompressFormat")
        Saida = autoclass("java.io.ByteArrayOutputStream")

        view = navegador._g["view"]
        largura, altura = view.getWidth(), view.getHeight()
        if largura <= 0 or altura <= 0:
            raise ValueError("a tela do navegador ainda não tem tamanho")
        imagem = Bitmap.createBitmap(largura, altura, Config.ARGB_8888)
        view.draw(Canvas(imagem))
        if largura > LARGURA_PRINT:
            imagem = Bitmap.createScaledBitmap(
                imagem, LARGURA_PRINT, max(1, altura * LARGURA_PRINT // largura), True)
        saida = Saida()
        imagem.compress(Formato.JPEG, 70, saida)
        dados = saida.toByteArray()
        if not isinstance(dados, (bytes, bytearray)):
            dados = bytes(b & 0xFF for b in dados)
        caixa["jpeg"] = bytes(dados)
        caixa["ok"] = True

    jpeg = navegador._ui(alvo)["jpeg"]
    return {"ok": True, "imagem": True, "tipo": "image/jpeg", "tamanho": len(jpeg),
            "caminho": "navegador",
            "_dataUrl": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode("ascii")}
