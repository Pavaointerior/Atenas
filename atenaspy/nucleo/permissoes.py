"""Permissões do Android pedidas com o app aberto.

Declarar a permissão no buildozer.spec só deixa o app poder usá-la; quem
pergunta ao usuário é este módulo. Fora do APK (Termux, desktop) não há
`jnius`, e todas as funções devolvem logo sem fazer nada.
"""

import json
import logging
import os

logger = logging.getLogger(__name__)

REQUISICAO = 4101
LIMITE = 2  # quantas vezes cada tela de configurações abre antes de desistir
P = "android.permission."


def _java():
    """Devolve (autoclass, atividade), ou None fora do APK."""
    try:
        from jnius import autoclass
    except ImportError:
        return None
    atividade = autoclass("org.kivy.android.PythonActivity").mActivity
    if atividade is None:
        return None
    return autoclass, atividade


def _lista(autoclass):
    """Permissões de janelinha que fazem sentido nesta versão do Android."""
    base = [P + "CAMERA", P + "RECORD_AUDIO"]
    if autoclass("android.os.Build$VERSION").SDK_INT >= 33:
        return base + [P + "POST_NOTIFICATIONS", P + "READ_MEDIA_IMAGES",
                       P + "READ_MEDIA_VIDEO", P + "READ_MEDIA_AUDIO"]
    return base + [P + "READ_EXTERNAL_STORAGE", P + "WRITE_EXTERNAL_STORAGE"]


def pedir_basicas():
    """Abre as janelinhas das que ainda não foram concedidas. Devolve as pedidas."""
    java = _java()
    if java is None:
        return []
    autoclass, atividade = java
    faltam = [p for p in _lista(autoclass) if atividade.checkSelfPermission(p) != 0]
    if faltam:
        atividade.requestPermissions(faltam, REQUISICAO)
    logger.info("permissoes pedidas: %s", faltam)
    return faltam


def arquivos_liberados():
    """Acesso a todos os arquivos (Android 11+). Antes disso, vale o armazenamento comum."""
    java = _java()
    if java is None:
        return True
    autoclass, _ = java
    if autoclass("android.os.Build$VERSION").SDK_INT < 30:
        return True
    return bool(autoclass("android.os.Environment").isExternalStorageManager())


def bateria_liberada():
    """O app está fora da otimização de bateria?"""
    java = _java()
    if java is None:
        return True
    autoclass, atividade = java
    from jnius import cast

    servico = atividade.getSystemService(autoclass("android.content.Context").POWER_SERVICE)
    energia = cast("android.os.PowerManager", servico)
    return bool(energia.isIgnoringBatteryOptimizations(atividade.getPackageName()))


def _abrir_tela(acao):
    java = _java()
    if java is None:
        return False
    autoclass, atividade = java
    intencao = autoclass("android.content.Intent")(acao)
    intencao.setData(autoclass("android.net.Uri").parse("package:" + atividade.getPackageName()))
    atividade.startActivity(intencao)
    logger.info("tela de configuracoes aberta: %s", acao)
    return True


def abrir_config_arquivos():
    """Leva o usuário à tela de 'acesso a todos os arquivos', se ainda falta."""
    if arquivos_liberados():
        return False
    return _abrir_tela("android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION")


def abrir_config_bateria():
    """Leva o usuário à tela de 'ignorar otimização de bateria', se ainda falta."""
    if bateria_liberada():
        return False
    return _abrir_tela("android.settings.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS")


def _arquivo_estado():
    from atenaspy.nucleo import caminhos

    return os.path.join(caminhos.dados(), "permissoes.json")


def _ler():
    try:
        with open(_arquivo_estado(), encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except (OSError, ValueError):
        return {}


def _gravar(estado):
    try:
        with open(_arquivo_estado(), "w", encoding="utf-8") as arquivo:
            json.dump(estado, arquivo)
    except OSError:
        logger.exception("nao gravei o estado das permissoes")


def abrir_pendentes(adiar=False):
    """Abre UMA tela de configurações por abertura do app, se ainda falta liberar.

    `adiar=True` quando acabaram de aparecer as janelinhas: a tela de
    configurações só entra a partir da segunda abertura, pra não colidir com
    elas. Cada tela abre no máximo LIMITE vezes, pra não insistir com quem
    recusou. Devolve o nome da tela aberta, ou None.
    """
    if _java() is None:
        return None
    estado = _ler()
    estado["aberturas"] = estado.get("aberturas", 0) + 1
    _gravar(estado)
    if adiar and estado["aberturas"] < 2:
        return None
    telas = (
        ("arquivos", arquivos_liberados, abrir_config_arquivos),
        ("bateria", bateria_liberada, abrir_config_bateria),
    )
    for nome, liberado, abrir in telas:
        if liberado() or estado.get(nome, 0) >= LIMITE:
            continue
        if abrir():
            estado[nome] = estado.get(nome, 0) + 1
            _gravar(estado)
            return nome
    return None
