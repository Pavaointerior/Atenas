"""Rotas de sistema: estado, log, reiniciar o app, limpar .pyc e navegar.

`reiniciar` e `navegar` dependem do Android (pyjnius). Fora do APK devolvem
erro explicando, em vez de fingir que funcionaram.
"""

import logging
import os
import platform
import shutil
import sys
import threading
import time

from atenaspy import __version__
from atenaspy.nucleo import caminhos

INICIO = time.time()
NOME_LOG = "atenas.log"
LIMITE_LOG = 200


def _android():
    return bool(os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_PRIVATE"))


def _atividade():
    from jnius import autoclass
    return autoclass("org.kivy.android.PythonActivity").mActivity


def pode_reiniciar():
    """Só faz sentido no APK; no Termux o usuário reinicia o processo à mão."""
    return _android()


def sistema(consulta):
    raiz = caminhos.raiz()
    uso = shutil.disk_usage(raiz)
    return {
        "app": "atenas",
        "versao": __version__,
        "modo": "apk" if _android() else "termux",
        "python": platform.python_version(),
        "plataforma": sys.platform,
        "arch": platform.machine(),
        "livre_mb": round(uso.free / (1024 * 1024), 1),
        "total_mb": round(uso.total / (1024 * 1024), 1),
        "uptime_s": round(time.time() - INICIO),
    }


def log(consulta):
    caminho = os.path.join(caminhos.dados(), NOME_LOG)
    try:
        with open(caminho, encoding="utf-8", errors="replace") as arquivo:
            linhas = arquivo.readlines()
    except OSError:
        linhas = []
    return {"arquivo": "dados/" + NOME_LOG, "linhas": [l.rstrip("\n") for l in linhas[-LIMITE_LOG:]]}


def limpar_pyc(consulta, corpo):
    removidos = 0
    raiz = caminhos.raiz()
    for pasta, subpastas, arquivos in os.walk(raiz):
        if ".buildozer" in subpastas:
            subpastas.remove(".buildozer")
        for nome in list(subpastas):
            if nome == "__pycache__":
                alvo = os.path.join(pasta, nome)
                for interno in os.listdir(alvo):
                    os.remove(os.path.join(alvo, interno))
                    removidos += 1
                os.rmdir(alvo)
                subpastas.remove(nome)
        for nome in arquivos:
            if nome.endswith(".pyc"):
                os.remove(os.path.join(pasta, nome))
                removidos += 1
    return {"removidos": removidos}


def _sair_do_processo(atraso=0.5):
    """Encerra o processo: garantia de que o código novo será carregado."""
    def sair():
        logging.info("reiniciar: encerrando o processo")
        os._exit(0)

    threading.Timer(atraso, sair).start()


def reiniciar(consulta, corpo):
    """modo 'processo' (padrão, garantido) ou 'recreate' (rápido, pode não recarregar)."""
    if not _android():
        raise ValueError("reiniciar so faz sentido dentro do APK (aqui: feche e abra o app)")
    modo = str((corpo or {}).get("modo") or "processo")
    limpeza = limpar_pyc(consulta, {})
    if modo == "recreate":
        atividade = _atividade()
        if atividade is None:
            raise ValueError("atividade Android indisponivel")
        atividade.recreate()
        return {"ok": True, "acao": "recreate", "removidos": limpeza["removidos"]}
    _sair_do_processo(atraso=1.0)
    return {"ok": True, "acao": "processo", "removidos": limpeza["removidos"]}


def navegar(consulta, corpo):
    url = str(corpo.get("url") or "").strip()
    if not url:
        raise ValueError("informe a url")
    if not url.startswith(("http://", "https://")):
        raise ValueError("so http:// ou https://")
    if not _android():
        raise ValueError("navegar pela WebView so existe dentro do APK")
    from jnius import autoclass
    autoclass("org.kivy.android.PythonActivity").loadUrl(url)
    return {"ok": True, "url": url}
