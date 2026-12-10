#!/usr/bin/env python3
"""Atenas — entrada única, no Termux/desktop e dentro do APK.

Termux/desktop:  sobe o servidor e bloqueia (Ctrl+C encerra).
APK:             sobe o servidor em thread e aponta a WebView do
                 python-for-android para a URL com token — é o que faz a
                 página nascer já autenticada.

    python main.py             # 127.0.0.1:5002
    python main.py --porta 0   # porta livre, escolhida pelo sistema
"""

import argparse
import os
import threading

from atenaspy.servidor import HOST, PORTA_PADRAO, subir

# Mantém o Runnable vivo até a thread de UI executá-lo.
_runnable = None


def no_android():
    """Verdadeiro quando roda dentro do APK gerado pelo python-for-android."""
    return bool(os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_PRIVATE"))


def abrir_webview(url):
    """Aponta a WebView do bootstrap `webview` para a URL (só no APK)."""
    global _runnable
    from jnius import PythonJavaClass, autoclass, java_method

    class AbrirNaUi(PythonJavaClass):
        __javainterfaces__ = ["java/lang/Runnable"]
        __javacontext__ = "app"

        def __init__(self, atividade, endereco):
            self.atividade = atividade
            self.endereco = endereco

        @java_method("()V")
        def run(self):
            self.atividade.loadUrl(self.endereco)

    atividade = autoclass("org.kivy.android.PythonActivity").mActivity
    _runnable = AbrirNaUi(atividade, url)
    atividade.runOnUiThread(_runnable)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Atenas")
    ap.add_argument("--porta", type=int, default=PORTA_PADRAO)
    ap.add_argument("--host", default=HOST)
    args = ap.parse_args(argv)

    try:
        servidor, url = subir(args.porta, args.host)
    except OSError as erro:
        print("Não consegui abrir %s:%d (%s)." % (args.host, args.porta, erro), flush=True)
        return 1

    porta = servidor.server_address[1]
    print("Atenas vivo em %s:%d" % (args.host, porta), flush=True)
    try:
        if no_android():
            threading.Thread(target=servidor.serve_forever, daemon=True).start()
            if porta != PORTA_PADRAO:
                print("[atenas] aviso: a WebView espera a porta %d (p4a.port)."
                      % PORTA_PADRAO, flush=True)
            try:
                abrir_webview(url)
            except Exception as erro:  # jnius ausente ou WebView indisponível
                print("[atenas] nao consegui abrir a WebView: %s" % erro, flush=True)
                print("Abra manualmente:", flush=True)
                print(url, flush=True)
            try:
                threading.Event().wait()
            except KeyboardInterrupt:
                print("\nAtenas encerrado.", flush=True)
        else:
            print("Abra (a URL já leva o token e deixa o cookie):", flush=True)
            print(url, flush=True)
            try:
                servidor.serve_forever()
            except KeyboardInterrupt:
                print("\nAtenas encerrado.", flush=True)
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
