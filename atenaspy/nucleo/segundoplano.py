"""Segundo plano: o Atenas continua vivo enquanto ha tarefa rodando.

Sem isto o Android derruba a rede do app (e depois o processo) assim que ele
sai da tela, e o job do chat morre com `[Errno 103] Software caused connection
abort`. O servico (AtenasServico.java) e instalado no APK por
tools/corrige_servico.py; aqui ele so e ligado e desligado, contando as
tarefas vivas. Qualquer falha e registrada e ignorada: sem o servico o app
roda como antes.
"""

import logging
import os
import threading

logger = logging.getLogger(__name__)

CLASSE = "org.kivy.android.AtenasServico"
# Espera antes de desligar: tarefas em sequencia nao ligam e desligam o
# servico a cada vez, e o Android nao recebe o "parar" logo depois do "iniciar".
ATRASO_PARADA = 5.0

_LOCK = threading.Lock()
_estado = {"vivas": 0, "ligado": False, "relogio": None}


def no_android():
    """Verdadeiro dentro do APK gerado pelo python-for-android."""
    return bool(os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_PRIVATE"))


def _chamar(metodo):
    """Chama iniciar/parar do servico Java. Devolve False se falhar."""
    try:
        from jnius import autoclass

        atividade = autoclass("org.kivy.android.PythonActivity").mActivity
        getattr(autoclass(CLASSE), metodo)(atividade)
        return True
    except Exception as erro:  # borda do sistema: sem o servico o app roda como antes  # noqa: BLE001
        logger.warning("segundo plano (%s): %s", metodo, erro)
        return False


def _cancelar_relogio():
    """Quem chama segura o _LOCK."""
    relogio = _estado["relogio"]
    if relogio is not None:
        relogio.cancel()
        _estado["relogio"] = None


def entrar():
    """Uma tarefa comecou: liga o servico se ainda nao estiver ligado."""
    if not no_android():
        return False
    with _LOCK:
        _estado["vivas"] += 1
        _cancelar_relogio()
        if not _estado["ligado"]:
            _estado["ligado"] = _chamar("iniciar")
        return _estado["ligado"]


def sair():
    """Uma tarefa terminou: sem tarefas vivas, desliga depois de uma espera."""
    if not no_android():
        return
    with _LOCK:
        _estado["vivas"] = max(0, _estado["vivas"] - 1)
        if _estado["vivas"] == 0 and _estado["ligado"]:
            _cancelar_relogio()
            relogio = threading.Timer(ATRASO_PARADA, _parar_ocioso)
            relogio.daemon = True
            _estado["relogio"] = relogio
            relogio.start()


def _parar_ocioso():
    with _LOCK:
        _estado["relogio"] = None
        if _estado["vivas"] == 0 and _estado["ligado"]:
            _chamar("parar")
            _estado["ligado"] = False
