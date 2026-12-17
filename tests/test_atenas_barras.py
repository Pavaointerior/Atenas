"""Barras do Android: o que o app pede e o que ele lê de volta.

Os testes trocam o `jnius` e o `android.runnable` do python-for-android por
falsos que anotam cada chamada — assim dá para conferir sem aparelho que as
barras são pedidas transparentes, que o contraste do sistema (o scrim que o
Android pinta por cima) fica desligado e que os ícones seguem o fundo.
"""

import sys
import types

import pytest

from atenaspy.nucleo import barras


class FakeControle:
    APPEARANCE_LIGHT_STATUS_BARS = 8
    APPEARANCE_LIGHT_NAVIGATION_BARS = 16

    def __init__(self):
        self.chamadas = []

    def setSystemBarsAppearance(self, aparencia, mascara):
        self.chamadas.append((aparencia, mascara))

    def getSystemBarsAppearance(self):
        return self.chamadas[-1][0] if self.chamadas else 0


class FakeDecor:
    def __init__(self):
        self.visibilidade = None

    def setSystemUiVisibility(self, valor):
        self.visibilidade = valor

    def getSystemUiVisibility(self):
        return self.visibilidade


class FakeLayoutParams:
    FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS = -2147483648
    FLAG_TRANSLUCENT_STATUS = 67108864
    FLAG_TRANSLUCENT_NAVIGATION = 134217728


class FakeView:
    SYSTEM_UI_FLAG_LAYOUT_STABLE = 256
    SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION = 512
    SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN = 1024
    SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR = 16
    SYSTEM_UI_FLAG_LIGHT_STATUS_BAR = 8192


class FakeJanela:
    def __init__(self):
        self.flags = 0
        self.decor = FakeDecor()
        self.controle = FakeControle()
        self.status = None
        self.nav = None
        self.pinturas = 0
        self.nao_encaixa = None
        self.contraste_nav = None
        self.contraste_status = None

    def addFlags(self, valor):
        self.flags |= valor

    def clearFlags(self, valor):
        self.flags &= ~valor

    def setDecorFitsSystemWindows(self, valor):
        self.nao_encaixa = valor

    def getInsetsController(self):
        return self.controle

    def getDecorView(self):
        return self.decor

    def setStatusBarColor(self, cor):
        self.status = cor
        self.pinturas += 1

    def setNavigationBarColor(self, cor):
        self.nav = cor

    def setNavigationBarContrastEnforced(self, valor):
        self.contraste_nav = valor

    def setStatusBarContrastEnforced(self, valor):
        self.contraste_status = valor

    def isNavigationBarContrastEnforced(self):
        return self.contraste_nav

    def isStatusBarContrastEnforced(self):
        return self.contraste_status

    def getStatusBarColor(self):
        return self.status

    def getNavigationBarColor(self):
        return self.nav


def montar(monkeypatch, api=34):
    """Instala os falsos do p4a e devolve a janela que recebe as chamadas."""
    janela = FakeJanela()

    class Atividade:
        def getWindow(self):
            return janela

    class PythonActivity:
        mActivity = Atividade()

    class Versao:
        SDK_INT = api

    tabela = {
        "android.view.View": FakeView,
        "android.view.WindowManager$LayoutParams": FakeLayoutParams,
        "android.view.WindowInsetsController": FakeControle,
        "android.os.Build$VERSION": Versao,
        "org.kivy.android.PythonActivity": PythonActivity,
    }

    jnius = types.ModuleType("jnius")
    jnius.autoclass = tabela.__getitem__
    android = types.ModuleType("android")
    runnable = types.ModuleType("android.runnable")
    runnable.run_on_ui_thread = lambda funcao: funcao  # roda na hora, sem UI thread
    android.runnable = runnable

    monkeypatch.setitem(sys.modules, "jnius", jnius)
    monkeypatch.setitem(sys.modules, "android", android)
    monkeypatch.setitem(sys.modules, "android.runnable", runnable)
    monkeypatch.setenv("ANDROID_ARGUMENT", "/data/data/com.atenas/files")
    return janela


@pytest.fixture(autouse=True)
def estado_limpo():
    """Zera o que o módulo memorizou: cada teste parte do zero."""
    barras._APLICADO.update(cor=None, encaixa=False)
    yield
    barras._APLICADO.update(cor=None, encaixa=False)


# ---------- fora do APK: não mexe em nada ----------

def test_fora_do_apk_nao_faz_nada(monkeypatch):
    monkeypatch.delenv("ANDROID_ARGUMENT", raising=False)
    monkeypatch.delenv("ANDROID_PRIVATE", raising=False)
    assert barras.pintar() is False
    assert barras.acompanhar() is False
    assert barras.diagnostico() is None
    assert barras.resumo(None) == "sem APK (nada aplicado)"


# ---------- o que o app pede ao Android ----------

def test_barras_sao_pedidas_transparentes(monkeypatch):
    janela = montar(monkeypatch)
    assert barras.pintar(barras.FUNDO_CHAT) is True
    assert janela.status == 0
    assert janela.nav == 0

    barras.pintar(barras.FUNDO_CLARO)
    assert (janela.status, janela.nav) == (0, 0)


def test_contraste_do_sistema_fica_desligado(monkeypatch):
    janela = montar(monkeypatch)
    barras.pintar(barras.FUNDO_CHAT)
    assert janela.contraste_nav is False
    assert janela.contraste_status is False


def test_janela_vai_de_ponta_a_ponta(monkeypatch):
    janela = montar(monkeypatch)
    barras.pintar(barras.FUNDO_CHAT)
    assert janela.nao_encaixa is False  # decorFitsSystemWindows(False)


def test_pintar_a_mesma_cor_duas_vezes_nao_repinta(monkeypatch):
    janela = montar(monkeypatch)
    barras.pintar(barras.FUNDO_CHAT)
    barras.pintar(barras.FUNDO_CHAT)
    assert janela.pinturas == 1  # a segunda não chama nada: a tela não pisca


def test_icones_claros_no_chat_escuro(monkeypatch):
    janela = montar(monkeypatch)
    barras.pintar(barras.FUNDO_CHAT)
    aparencia, mascara = janela.controle.chamadas[-1]
    assert (aparencia, mascara) == (0, barras.APARENCIA_ESCURA)


def test_icones_escuros_na_tela_clara(monkeypatch):
    janela = montar(monkeypatch)
    barras.pintar(barras.FUNDO_CLARO)
    aparencia, mascara = janela.controle.chamadas[-1]
    assert aparencia == barras.APARENCIA_ESCURA
    assert mascara == barras.APARENCIA_ESCURA


def test_api_antiga_usa_as_bandeiras_da_view(monkeypatch):
    janela = montar(monkeypatch, api=25)
    barras.pintar(barras.FUNDO_CHAT)
    assert janela.decor.visibilidade & FakeView.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
    assert not janela.decor.visibilidade & FakeView.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR

    barras.pintar(barras.FUNDO_CLARO)
    assert janela.decor.visibilidade & FakeView.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
    assert not janela.decor.visibilidade & FakeView.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR  # API < 26


def test_api_26_ja_tem_icone_claro_na_nav(monkeypatch):
    janela = montar(monkeypatch, api=26)
    barras.pintar(barras.FUNDO_CLARO)
    assert janela.decor.visibilidade & FakeView.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR


# ---------- a prova: ler de volta ----------

def test_diagnostico_le_de_volta_o_que_foi_aplicado(monkeypatch):
    janela = montar(monkeypatch)
    barras.pintar(barras.FUNDO_CHAT)
    estado = barras.diagnostico()

    assert estado["api"] == 34
    assert estado["status_bar_color"] == 0
    assert estado["navigation_bar_color"] == 0
    assert estado["navigation_bar_contrast"] is False
    assert estado["status_bar_contrast"] is False
    assert estado["appearance"] == 0


def test_resumo_em_uma_linha(monkeypatch):
    janela = montar(monkeypatch)
    barras.pintar(barras.FUNDO_CHAT)
    assert barras.resumo(barras.diagnostico()) == (
        "status=transparente, nav=transparente, contraste=desligado, icones=claros"
    )

    barras.pintar(barras.FUNDO_CLARO)
    assert "icones=escuros" in barras.resumo(barras.diagnostico())
    assert janela is not None


# ---------- regras puras ----------

@pytest.mark.parametrize("url,caminho", [
    ("http://127.0.0.1:5002/chat?token=abc", "/chat"),
    ("http://127.0.0.1:5002/?token=abc", "/"),
    ("http://127.0.0.1:5002/config", "/config"),
    ("", "/"),
    (None, "/"),
])
def test_caminho_da_url(url, caminho):
    assert barras.caminho_da_url(url) == caminho


def test_fundo_da_tela():
    assert barras.fundo_da_tela("/chat") == barras.FUNDO_CHAT
    assert barras.fundo_da_tela("/") == barras.FUNDO_CLARO
    assert barras.fundo_da_tela("/config") == barras.FUNDO_CLARO


def test_luminancia_do_fundo():
    assert barras.clara(barras.FUNDO_CLARO) is True
    assert barras.clara(barras.FUNDO_CHAT) is False


def test_acompanhar_pinta_ao_ligar(monkeypatch):
    janela = montar(monkeypatch)
    assert barras.acompanhar(intervalo=0.05) is True
    assert (janela.status, janela.nav) == (0, 0)


def test_fundo_da_url_boot_e_escuro_e_cards_sao_claros():
    assert barras.fundo_da_url(None) == barras.FUNDO_CHAT
    assert barras.fundo_da_url("file:///android_asset/_load.html") == barras.FUNDO_CHAT
    assert barras.fundo_da_url("http://127.0.0.1:5002/") == barras.FUNDO_CHAT
    assert barras.fundo_da_url("http://127.0.0.1:41873/?token=x") == barras.FUNDO_CLARO
    assert barras.fundo_da_url("http://127.0.0.1:41873/chat?token=x") == barras.FUNDO_CHAT


def test_janela_ja_ajustada_pelo_java_nao_reencaixa(monkeypatch):
    janela = montar(monkeypatch)
    barras._APLICADO["encaixa"] = True
    barras.pintar(barras.FUNDO_CHAT)
    assert janela.nao_encaixa is None
