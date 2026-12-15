"""Rotas de sistema: estado, log, reiniciar o app, limpar .pyc e navegar.

`reiniciar` e `navegar` dependem do Android (pyjnius). Fora do APK devolvem
erro explicando, em vez de fingir que funcionaram.
"""

import logging

logger = logging.getLogger(__name__)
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



def _memoria_kb():
    """(total, disponível) em kB lidos de /proc/meminfo, ou None."""
    total = disponivel = None
    try:
        with open("/proc/meminfo", encoding="utf-8") as arquivo:
            for linha in arquivo:
                chave, _, resto = linha.partition(":")
                if chave == "MemTotal":
                    total = int(resto.split()[0])
                elif chave == "MemAvailable":
                    disponivel = int(resto.split()[0])
                if total is not None and disponivel is not None:
                    break
    except (OSError, ValueError, IndexError):
        return None
    return (total, disponivel) if total and disponivel is not None else None


def _pct(usado, total):
    return round(100.0 * usado / total, 1) if total else None


def _mb(bytes_):
    return round(bytes_ / (1024 * 1024), 1)


def recursos(consulta):
    """Uso vivo do aparelho: memória e armazenamento (0–100%).

    A CPU fica de fora enquanto não houver fonte real de uso: o Android nega
    /proc/stat ao app e frequência de núcleo não é uso.
    """
    memoria = _memoria_kb()
    usada_kb = memoria[0] - memoria[1] if memoria else 0
    disco = shutil.disk_usage(caminhos.raiz())
    return {
        "memoria_pct": _pct(usada_kb, memoria[0]) if memoria else None,
        "memoria_usada_mb": _mb(usada_kb * 1024) if memoria else None,
        "memoria_total_mb": _mb(memoria[0] * 1024) if memoria else None,
        "disco_pct": _pct(disco.used, disco.total),
        "disco_usado_mb": _mb(disco.used),
        "disco_total_mb": _mb(disco.total),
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
    """Apaga bytecode só onde o .py correspondente existe.

    Um `.pyc` sem o `.py` ao lado é o próprio código do modulo: apagar deixa
    o import falhar e o boot do APK morre na primeira tela (ninguem responde
    na porta do p4a). Por isso a limpeza e conservadora: pasta sem fonte
    nenhum e ignorada e, dentro de `__pycache__`, so sai o bytecode de
    modulos que tem `.py` na pasta.
    """
    removidos = 0
    raiz = caminhos.raiz()
    for pasta, subpastas, arquivos in os.walk(raiz):
        if ".buildozer" in subpastas:
            subpastas.remove(".buildozer")
        fontes = {nome[:-3] for nome in arquivos if nome.endswith(".py")}
        for nome in list(subpastas):
            if nome == "__pycache__":
                subpastas.remove(nome)
                alvo = os.path.join(pasta, nome)
                if not fontes:
                    continue  # sem .py na pasta, o bytecode e o codigo
                for interno in os.listdir(alvo):
                    if interno.split(".")[0] in fontes:
                        os.remove(os.path.join(alvo, interno))
                        removidos += 1
                if not os.listdir(alvo):
                    os.rmdir(alvo)
        for nome in arquivos:
            if nome.endswith(".pyc") and nome[:-4] in fontes:
                os.remove(os.path.join(pasta, nome))
                removidos += 1
    return {"removidos": removidos}


def _sair_do_processo(atraso=0.5):
    """Encerra o processo: garantia de que o código novo será carregado."""
    def sair():
        logger.info("reiniciar: encerrando o processo")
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


def subir(consulta, corpo):
    """Sobe o servidor sob demanda (botão da tela de boot) e abre a WebView.

    A tela `_boot.html` é servida sem servidor: ela é asset do APK. Quando o
    usuário aperta o botão, esta rota sobe o HTTP local e manda a WebView
    carregar a URL com token — é o único caminho de boot do app.
    """
    if not _android():
        raise ValueError("subir pelo botao so existe dentro do APK")
    from atenaspy import servidor as srv

    if srv.esta_no_ar():
        return {"ok": True, "url": srv.url_atual()}
    servidor, url = srv.subir()
    srv.guardar(servidor, url)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    from jnius import autoclass
    autoclass("org.kivy.android.PythonActivity").loadUrl(url)
    return {"ok": True, "url": url}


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
