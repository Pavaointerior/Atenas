"""Barras do sistema (status e navegação) dentro do APK.

As duas barras ficam transparentes: quem aparece atrás é o próprio fundo da
tela (o body do app), como nos apps que usam barra transparente. O Android
não desenha cor de barra nenhuma; ele só desenha os ícones (hora, bateria,
gesto, botões), e a cor deles segue o contraste do fundo:

- chat: fundo escuro (#0e1214) -> ícones claros;
- as outras cinco telas: fundo claro (#f6f7f9) -> ícones escuros.

A tela atual vem da URL da WebView (mWebView.getUrl, lida na thread de UI) e
as barras só são repintadas quando a cor de fundo muda de verdade: pintar de
novo a cada segundo faz a janela se reencaixar e a tela pisca.

O que o Android aplicou de verdade é lido de volta por diagnostico() (cores
reais da janela, contraste do sistema, aparência dos ícones) e resumido por
resumo(), que o main grava em dados/atenas.log.

Fora do APK (Termux/desktop) nada acontece: as funções devolvem False/None.

Ponto de atenção: no Android 15, com targetSdk 35, o sistema ignora as cores
pedidas e força o edge-to-edge. O buildozer.spec fixa android.api = 34, então
o comportamento abaixo continua valendo.
"""

import logging
import os
import threading
import time

logger = logging.getLogger(__name__)

# As duas cores de fundo do app (www/css/base.css e www/css/tema.css).
FUNDO_CLARO = "#f6f7f9"  # index, config, navegador, raiz, terminal
FUNDO_CHAT = "#0e1214"  # body.tela-chat

# A partir de que luminosidade o fundo passa a contar como claro (0..1).
LIMIAR_CLARO = 0.6

# Transparente de verdade: nenhuma cor de barra.
TRANSPARENTE = 0

# Appearance/bandeiras de "ícones escuros" (WindowInsetsController e View).
APARENCIA_ESCURA = 8 | 16  # LIGHT_STATUS_BARS | LIGHT_NAVIGATION_BARS

# O que já foi aplicado, para não repetir chamadas que reencaixam a janela.
# "encaixa": o Java do APK (tools/corrige_webview.py) ja deixou a janela de ponta
# a ponta em onCreate; refazer isto aqui reencaixaria a tela no meio do boot.
_APLICADO = {"cor": None, "encaixa": True}


def no_android():
    """Verdadeiro quando roda dentro do APK (espelha main.no_android)."""
    return bool(os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_PRIVATE"))


def rgb(hexadecimal):
    digitos = hexadecimal.lstrip("#")
    return tuple(int(digitos[i:i + 2], 16) for i in (0, 2, 4))


def clara(hexadecimal):
    """Fundo claro (ícones escuros) ou escuro (ícones claros)? YIQ."""
    r, g, b = rgb(hexadecimal)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > LIMIAR_CLARO


def fundo_da_tela(caminho):
    """Cor de fundo da tela: entre as páginas do app, só o chat é escuro."""
    return FUNDO_CHAT if (caminho or "").startswith("/chat") else FUNDO_CLARO


def caminho_da_url(url):
    """'/chat' a partir de 'http://127.0.0.1:5002/chat?token=...'."""
    if not url:
        return "/"
    limpa = url.split("?", 1)[0].split("#", 1)[0]
    if "://" in limpa:
        limpa = limpa.split("://", 1)[1]
        limpa = limpa[limpa.find("/"):] if "/" in limpa else "/"
    return limpa or "/"


def fundo_da_url(url):
    """Fundo da tela que a WebView mostra agora.

    O boot (asset do APK e a tela da porta de boot) e o chat sao escuros; so as
    telas dos cards sao claras. Sem URL, vale o escuro do boot.
    """
    if not url or url.startswith("file:"):
        return FUNDO_CHAT
    from urllib.parse import urlsplit

    from atenaspy.boot import PORTA_BOOT

    try:
        porta = urlsplit(url).port
    except ValueError:
        porta = None
    if porta == PORTA_BOOT:
        return FUNDO_CHAT
    return fundo_da_tela(caminho_da_url(url))


def _na_ui_thread(funcao):
    """Decorador do p4a quando existe; identidade fora do APK."""
    try:
        from android.runnable import run_on_ui_thread
    except ImportError:
        return funcao
    return run_on_ui_thread(funcao)


def _na_ui_com_retorno(alvo, espera):
    """Roda alvo(caixa) na thread de UI e espera o resultado (None se falhou)."""
    caixa = {}
    pronto = threading.Event()

    @_na_ui_thread
    def rodar():
        try:
            alvo(caixa)
        except Exception as erro:  # borda do sistema: devolve o erro, não quebra
            caixa["erro"] = str(erro)
        finally:
            pronto.set()

    try:
        rodar()
    except Exception as erro:  # noqa: BLE001 - borda do sistema
        logger.warning("nao consegui falar com a thread de UI: %s", erro)
        return None
    if not pronto.wait(espera):
        logger.warning("a thread de UI nao respondeu em %.1fs", espera)
    return caixa


def _aplicar(cor):
    """Corre na thread de UI: barras transparentes + ícones pelo contraste."""
    from jnius import autoclass

    View = autoclass("android.view.View")
    LayoutParams = autoclass("android.view.WindowManager$LayoutParams")
    Versao = autoclass("android.os.Build$VERSION")

    janela = autoclass("org.kivy.android.PythonActivity").mActivity.getWindow()
    api = Versao.SDK_INT
    fundo_claro = clara(cor)

    janela.addFlags(LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS)
    janela.clearFlags(LayoutParams.FLAG_TRANSLUCENT_STATUS)
    janela.clearFlags(LayoutParams.FLAG_TRANSLUCENT_NAVIGATION)

    if api >= 30:
        # Só na primeira vez: repetir isto reencaixa a janela e a tela pisca.
        # (No APK o Java ja fez isto em onCreate; aqui so roda sem o conserto.)
        if not _APLICADO["encaixa"]:
            janela.setDecorFitsSystemWindows(False)
            _APLICADO["encaixa"] = True
        Controlador = autoclass("android.view.WindowInsetsController")
        clarear = (Controlador.APPEARANCE_LIGHT_STATUS_BARS
                   | Controlador.APPEARANCE_LIGHT_NAVIGATION_BARS)
        janela.getInsetsController().setSystemBarsAppearance(clarear if fundo_claro else 0, clarear)
    else:
        bandeiras = (View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                     | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                     | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION)
        if fundo_claro:
            bandeiras |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
            if api >= 26:
                bandeiras |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        janela.getDecorView().setSystemUiVisibility(bandeiras)

    # Barras transparentes: quem aparece atrás é o fundo da tela do app.
    janela.setStatusBarColor(TRANSPARENTE)
    janela.setNavigationBarColor(TRANSPARENTE)
    if api >= 29:
        janela.setNavigationBarContrastEnforced(False)
        janela.setStatusBarContrastEnforced(False)
    return True


def pintar(cor=FUNDO_CLARO):
    """Pinta as barras para um fundo desta cor. True no APK, False fora."""
    if not no_android():
        return False
    if _APLICADO["cor"] == cor:
        return True  # já está assim: pintar de novo só faria a tela piscar
    try:
        _na_ui_thread(_aplicar)(cor)
    except Exception as erro:  # borda do sistema: nunca derruba o processo  # noqa: BLE001
        logger.warning("nao consegui pintar as barras do sistema: %s", erro)
        return False
    _APLICADO["cor"] = cor
    return True


def pintar_webview(cor, espera=0.5):
    """Pinta o fundo da WebView antes de qualquer página carregar.

    Sem isso a WebView mostra o branco padrão do Android enquanto o Python
    sobe e a primeira URL não chega — é a "tela branca" do boot.
    """
    if not no_android():
        return False

    def alvo(caixa):
        from jnius import autoclass

        atividade = autoclass("org.kivy.android.PythonActivity").mActivity
        atividade.mWebView.setBackgroundColor(cor)

    caixa = _na_ui_com_retorno(alvo, espera)
    return bool(caixa) and "erro" not in caixa


def url_atual(espera=0.3):
    """URL que a WebView está mostrando agora (None fora do APK)."""
    if not no_android():
        return None

    def alvo(caixa):
        from jnius import autoclass

        atividade = autoclass("org.kivy.android.PythonActivity").mActivity
        caixa["url"] = atividade.mWebView.getUrl()

    caixa = _na_ui_com_retorno(alvo, espera)
    return (caixa or {}).get("url")


def _ler_diagnostico(caixa):
    """Estado real da janela, como o Android o reporta."""
    from jnius import autoclass

    Versao = autoclass("android.os.Build$VERSION")
    janela = autoclass("org.kivy.android.PythonActivity").mActivity.getWindow()
    api = Versao.SDK_INT

    caixa["api"] = api
    caixa["status_bar_color"] = janela.getStatusBarColor()
    caixa["navigation_bar_color"] = janela.getNavigationBarColor()
    if api >= 29:
        caixa["navigation_bar_contrast"] = janela.isNavigationBarContrastEnforced()
        caixa["status_bar_contrast"] = janela.isStatusBarContrastEnforced()
    if api >= 30:
        caixa["appearance"] = janela.getInsetsController().getSystemBarsAppearance()


def diagnostico(espera=0.6):
    """Lê de volta o que o Android aplicou. None fora do APK."""
    if not no_android():
        return None
    caixa = _na_ui_com_retorno(_ler_diagnostico, espera)
    if not caixa or "erro" in caixa:
        logger.warning("nao consegui ler as barras do sistema: %s", (caixa or {}).get("erro"))
        return None
    return caixa


def resumo(estado):
    """Uma linha legível para o log: cor real das barras e dos ícones."""
    if not estado:
        return "sem APK (nada aplicado)"
    partes = [
        "status=" + ("transparente" if estado.get("status_bar_color") == TRANSPARENTE
                     else str(estado.get("status_bar_color"))),
        "nav=" + ("transparente" if estado.get("navigation_bar_color") == TRANSPARENTE
                  else str(estado.get("navigation_bar_color"))),
    ]
    if "navigation_bar_contrast" in estado:
        contraste = estado["navigation_bar_contrast"] or estado.get("status_bar_contrast")
        partes.append("contraste=" + ("ligado" if contraste else "desligado"))
    if "appearance" in estado:
        partes.append("icones=" + ("escuros" if estado["appearance"] & APARENCIA_ESCURA else "claros"))
    return ", ".join(partes)


def _seguir(intervalo):
    """Repinta só quando a cor de fundo da tela muda."""
    cor = None
    while True:
        url = url_atual()
        # A thread de UI pode demorar a responder: sem URL, mantem a cor atual
        # (trocar para o escuro por engano faria os icones piscarem).
        if url is not None or cor is None:
            nova = fundo_da_url(url)
            if nova != cor:
                cor = nova
                pintar(cor)
        time.sleep(intervalo)


def acompanhar(intervalo=1.0):
    """Pinta agora e segue as navegações. True no APK, False fora dele."""
    if not no_android():
        return False
    pintar(FUNDO_CHAT)
    threading.Thread(target=_seguir, args=(intervalo,), daemon=True).start()
    return True
