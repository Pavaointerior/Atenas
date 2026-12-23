"""Escuta do nome "Atenas": liga, desliga e lê o que o serviço Java deixou.

O serviço (tools/escuta/AtenasEscuta.java) roda em outro processo; a conversa
é por arquivos na pasta privada do app. Fora do APK nada aqui faz efeito.
"""

import logging
import os
import time

logger = logging.getLogger(__name__)

CLASSE = "org.kivy.android.AtenasEscuta"
P = "android.permission."
VALIDADE_PEDIDO = 120.0  # segundos para desbloquear a tela e chegar ao chat
ATIVA = "atenas_voz_ativa"
PEDIDO = "atenas_voz_pedido"
ESTADO = "atenas_voz_estado"


def _java():
    """(autoclass, atividade), ou None fora do APK."""
    try:
        from jnius import autoclass
    except ImportError:
        return None
    atividade = autoclass("org.kivy.android.PythonActivity").mActivity
    return (autoclass, atividade) if atividade is not None else None


def _pasta():
    java = _java()
    return java[1].getFilesDir().getAbsolutePath() if java else None


def _caminho(nome):
    pasta = _pasta()
    return os.path.join(pasta, nome) if pasta else None


def _existe(nome):
    caminho = _caminho(nome)
    return bool(caminho and os.path.exists(caminho))


def _apagar(nome):
    caminho = _caminho(nome)
    if caminho and os.path.exists(caminho):
        os.remove(caminho)


def faltando():
    """O que ainda precisa ser liberado, na ordem em que se pede."""
    java = _java()
    if java is None:
        return []
    autoclass, atividade = java
    sdk = autoclass("android.os.Build$VERSION").SDK_INT
    falta = []
    if atividade.checkSelfPermission(P + "RECORD_AUDIO") != 0:
        falta.append("microfone")
    if sdk >= 33 and atividade.checkSelfPermission(P + "POST_NOTIFICATIONS") != 0:
        falta.append("notificacoes")
    if not autoclass("android.provider.Settings").canDrawOverlays(atividade):
        falta.append("sobrepor")
    from atenaspy.nucleo import permissoes

    if not permissoes.bateria_liberada():
        falta.append("bateria")
    return falta


def _pedir(item):
    """Abre a janela ou a tela do Android do primeiro item que falta."""
    autoclass, atividade = _java()
    if item in ("microfone", "notificacoes"):
        nome = "RECORD_AUDIO" if item == "microfone" else "POST_NOTIFICATIONS"
        atividade.requestPermissions([P + nome], 4102)
        return
    from atenaspy.nucleo import permissoes

    if item == "bateria":
        permissoes.abrir_config_bateria()
        return
    intencao = autoclass("android.content.Intent")(
        "android.settings.action.MANAGE_OVERLAY_PERMISSION")
    intencao.setData(autoclass("android.net.Uri").parse("package:" + atividade.getPackageName()))
    atividade.startActivity(intencao)


def estado():
    situacao = "desligada"
    ligada = _existe(ATIVA)
    if ligada:
        try:
            with open(_caminho(ESTADO), encoding="utf-8") as arquivo:
                situacao = arquivo.read().strip() or situacao
        except OSError:
            pass
    return {"disponivel": _java() is not None, "ligada": ligada, "situacao": situacao}


def ligar():
    """Liga a escuta; se faltar permissão, abre o pedido e devolve o que falta."""
    java = _java()
    if java is None:
        raise ValueError("a escuta por voz só existe no APK")
    falta = faltando()
    if falta:
        _pedir(falta[0])
        return {**estado(), "falta": falta}
    with open(_caminho(ATIVA), "w", encoding="utf-8") as arquivo:
        arquivo.write("1")
    java[0](CLASSE).iniciar(java[1])
    return {**estado(), "falta": []}


def desligar():
    java = _java()
    if java is None:
        raise ValueError("a escuta por voz só existe no APK")
    _apagar(ATIVA)
    _apagar(PEDIDO)
    java[0](CLASSE).parar(java[1])
    return {**estado(), "falta": []}


def restaurar():
    """Na abertura do app: volta a ouvir se o botão ficou ligado."""
    if not _existe(ATIVA) or faltando():
        return False
    autoclass, atividade = _java()
    autoclass(CLASSE).iniciar(atividade)
    return True


def tem_pedido():
    """O nome foi ouvido há pouco e ainda não foi atendido."""
    caminho = _caminho(PEDIDO)
    try:
        return bool(caminho) and time.time() - os.path.getmtime(caminho) < VALIDADE_PEDIDO
    except OSError:
        return False


def bloqueado():
    java = _java()
    if java is None:
        return False
    autoclass, atividade = java
    from jnius import cast

    guarda = cast("android.app.KeyguardManager", atividade.getSystemService("keyguard"))
    return bool(guarda.isKeyguardLocked())


def agente_pedido():
    """Id do agente chamado pelo nome; vazio quando foi "Atenas"."""
    try:
        with open(_caminho(PEDIDO), encoding="utf-8") as arquivo:
            return arquivo.read().strip()
    except (OSError, TypeError):
        return ""


def atender():
    """Consome o pedido, só com o aparelho desbloqueado."""
    if not tem_pedido() or bloqueado():
        return False
    _apagar(PEDIDO)
    return True
