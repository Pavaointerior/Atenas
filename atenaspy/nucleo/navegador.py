"""Navegador do Atenas: uma WebView nativa do Android que vive em segundo plano.

A tela navegador.html só desenha a barra; o site aparece numa segunda WebView
do Android, posta logo abaixo dela, na mesma tela. Essa WebView:

- nasce na primeira vez que alguém abre um endereço (você ou o agente) e
  continua viva quando você fecha a tela: o X só a esconde;
- é descartada pelo botão de página em branco (os logins continuam);
- tem dois modos: "usuario" (seus toques passam) e "agente" (seus toques são
  consumidos; as ações do agente entram por JavaScript e não são afetadas);
- guarda cookies, então logins continuam valendo.

Fora do APK não existe WebView nativa: disponivel() é False e a tela usa um
quadro (iframe).
"""

import logging
from urllib.parse import urlsplit

from atenaspy.nucleo import barras

logger = logging.getLogger(__name__)

MODOS = ("usuario", "agente")
ACOES = ("voltar", "avancar", "recarregar", "parar", "limpar")
PRAZO_UI = 3.0

_g = {"view": None, "modo": "usuario", "visivel": False, "ultimo": {}, "bloqueio": None}


def disponivel():
    return barras.no_android()


def normalizar(texto):
    """Só http/https; sem esquema, assume https."""
    url = (texto or "").strip()
    if not url:
        raise ValueError("informe o endereço")
    if "://" not in url:
        url = "https://" + url
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https"):
        raise ValueError("só http:// ou https://")
    if not partes.hostname:
        raise ValueError("informe o endereço")
    if "." not in partes.hostname and partes.hostname != "localhost":
        raise ValueError("endereço inválido: " + texto.strip())
    return url


def _ui(alvo, espera=PRAZO_UI):
    """Roda alvo(caixa) na thread de UI. alvo deve pôr caixa["ok"] ao terminar."""
    if not disponivel():
        raise ValueError("o navegador nativo só existe dentro do APK")
    caixa = barras._na_ui_com_retorno(alvo, espera)
    if not caixa or "erro" in caixa or "ok" not in caixa:
        motivo = (caixa or {}).get("erro", "tempo esgotado")
        raise OSError("a tela do Android não respondeu: " + str(motivo))
    return caixa


def _bloqueio():
    """Ouvinte de toque que consome tudo (modo agente). Criado uma vez."""
    if _g["bloqueio"] is None:
        from jnius import PythonJavaClass, java_method

        class Bloqueio(PythonJavaClass):
            __javainterfaces__ = ["android/view/View$OnTouchListener"]
            __javacontext__ = "app"

            @java_method("(Landroid/view/View;Landroid/view/MotionEvent;)Z")
            def onTouch(self, view, evento):
                return True

        _g["bloqueio"] = Bloqueio()
    return _g["bloqueio"]


def _aplicar_modo():
    """Na thread de UI: liga ou desliga o bloqueio dos toques do usuário."""
    view = _g["view"]
    if view is not None:
        view.setOnTouchListener(_bloqueio() if _g["modo"] == "agente" else None)


def _parametros(view, x, y, largura, altura):
    """Posição absoluta dentro do pai dessa view (um AbsoluteLayout)."""
    from jnius import autoclass, cast

    pai = cast("android.view.ViewGroup", view.getParent())
    if pai.getClass().getName().endswith("AbsoluteLayout"):
        Parametros = autoclass("android.widget.AbsoluteLayout$LayoutParams")
        return Parametros(largura, altura, x, y)
    Parametros = autoclass("android.widget.FrameLayout$LayoutParams")
    parametros = Parametros(largura, altura)
    parametros.leftMargin = x
    parametros.topMargin = y
    return parametros


def _estacionar(view):
    """Tira a WebView de cima da tela sem escondê-la de verdade."""
    largura = view.getWidth() or 1080
    altura = view.getHeight() or 1920
    view.setLayoutParams(_parametros(view, -largura, 0, largura, altura))


def _garantir():
    """Na thread de UI: cria a WebView escondida, ao lado da principal."""
    if _g["view"] is not None:
        return _g["view"]
    from jnius import autoclass, cast

    atividade = autoclass("org.kivy.android.PythonActivity").mActivity
    WebView = autoclass("android.webkit.WebView")
    WebViewClient = autoclass("android.webkit.WebViewClient")
    CookieManager = autoclass("android.webkit.CookieManager")
    Cor = autoclass("android.graphics.Color")

    view = WebView(atividade)
    ajustes = view.getSettings()
    ajustes.setJavaScriptEnabled(True)
    ajustes.setDomStorageEnabled(True)
    ajustes.setSupportZoom(True)
    ajustes.setBuiltInZoomControls(True)
    ajustes.setDisplayZoomControls(False)
    # "wv" no user agent faz Google e outros tratarem a página como app embutido.
    agente = ajustes.getUserAgentString()
    ajustes.setUserAgentString(agente.replace("; wv)", ")").replace(" Version/4.0", ""))
    view.setWebViewClient(WebViewClient())  # links ficam dentro da WebView
    cookies = CookieManager.getInstance()
    cookies.setAcceptCookie(True)
    cookies.setAcceptThirdPartyCookies(view, True)
    view.setBackgroundColor(Cor.WHITE)

    # Nasce estacionada: fora da tela, mas "visível" para o Android, que assim
    # segue executando e desenhando a página enquanto você está no chat.
    principal = atividade.mWebView
    largura = principal.getWidth() or 1080
    altura = principal.getHeight() or 1920
    pai = cast("android.view.ViewGroup", principal.getParent())
    pai.addView(view, _parametros(principal, -largura, 0, largura, altura))
    _g["view"] = view
    _aplicar_modo()
    logger.info("navegador: WebView nativa criada")
    return view


def _descartar():
    """Na thread de UI: destrói a WebView; a próxima abertura cria outra, vazia."""
    view = _g["view"]
    if view is None:
        return
    from jnius import cast

    view.stopLoading()
    cast("android.view.ViewGroup", view.getParent()).removeView(view)
    view.destroy()
    _g.update(view=None, visivel=False, ultimo={})


def mostrar(x, y, largura, altura):
    """Põe a WebView nesse retângulo (pixels do aparelho) e a mostra."""
    def alvo(caixa):
        from jnius import autoclass

        view = _garantir()
        view.setLayoutParams(_parametros(view, x, y, largura, altura))
        view.setVisibility(autoclass("android.view.View").VISIBLE)
        view.bringToFront()
        caixa["ok"] = True

    _ui(alvo)
    _g["visivel"] = True
    return estado()


def esconder():
    """Tira a WebView da tela sem destruí-la: a página segue viva e rodando."""
    _g["visivel"] = False
    if _g["view"] is not None and disponivel():
        def alvo(caixa):
            _estacionar(_g["view"])
            caixa["ok"] = True

        _ui(alvo)
    return estado()


def abrir(texto):
    url = normalizar(texto)

    def alvo(caixa):
        _garantir().loadUrl(url)
        caixa["ok"] = True

    _ui(alvo)
    return dict(estado(), url=url)


def acao(nome):
    if nome not in ACOES:
        raise ValueError("ação desconhecida: " + nome)

    def alvo(caixa):
        view = _g["view"]
        if view is not None:
            if nome == "voltar" and view.canGoBack():
                view.goBack()
            elif nome == "avancar" and view.canGoForward():
                view.goForward()
            elif nome == "recarregar":
                view.reload()
            elif nome == "parar":
                view.stopLoading()
            elif nome == "limpar":
                _descartar()
        caixa["ok"] = True

    _ui(alvo)
    return estado()


def definir_modo(modo):
    if modo not in MODOS:
        raise ValueError("modo inválido: use 'usuario' ou 'agente'")
    _g["modo"] = modo
    if _g["view"] is not None:
        def alvo(caixa):
            _aplicar_modo()
            caixa["ok"] = True

        _ui(alvo)
    return estado()


def estado():
    """O que a tela e o agente precisam saber. Nunca levanta por tela ocupada."""
    base = {
        "disponivel": disponivel(), "modo": _g["modo"], "visivel": _g["visivel"],
        "url": "", "titulo": "", "pode_voltar": False, "pode_avancar": False,
        "progresso": 100,
    }
    base.update(_g["ultimo"])
    if _g["view"] is None:
        return base

    def ler(caixa):
        view = _g["view"]
        caixa["dados"] = {
            "url": view.getUrl() or "",
            "titulo": view.getTitle() or "",
            "pode_voltar": bool(view.canGoBack()),
            "pode_avancar": bool(view.canGoForward()),
            "progresso": int(view.getProgress()),
        }
        caixa["ok"] = True

    try:
        caixa = _ui(ler, 0.8)
    except OSError:
        return base
    _g["ultimo"] = caixa["dados"]
    base.update(caixa["dados"])
    return base
