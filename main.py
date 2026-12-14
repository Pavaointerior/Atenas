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
import logging

logger = logging.getLogger(__name__)
import os
import threading
import time

from atenaspy.servidor import HOST, PORTA_PADRAO, subir


def preparar_workspace():
    """Remove o formato antigo (workspace/Atenas com atalhos), se existir."""
    from atenaspy.nucleo import projetos

    if projetos.limpar_atalhos_antigos():
        logger.info("workspace/Atenas (atalhos) removido")
    return projetos.listar()


def configurar_tls():
    """Aponta as variáveis de CA antes de qualquer chamada HTTPS."""
    from atenaspy.nucleo import tls

    return tls.configurar_ambiente()


def configurar_log():
    """Log em dados/atenas.log: é a única janela do que acontece no APK."""
    from atenaspy.nucleo import caminhos

    pasta = caminhos.dados()
    os.makedirs(pasta, exist_ok=True)
    logging.basicConfig(
        filename=os.path.join(pasta, "atenas.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def no_android():
    """Verdadeiro quando roda dentro do APK gerado pelo python-for-android."""
    return bool(os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_PRIVATE"))


def abrir_webview(url, tentativas=5, intervalo=1.0):
    """Pede ao Java que carregue a URL com token na WebView do p4a.

    `PythonActivity.loadUrl` é `static` e já agenda a troca na thread de UI —
    não é preciso Runnable nem runOnUiThread. Repetimos algumas vezes porque o
    `WebViewLoader` do bootstrap carrega `http://127.0.0.1:<porta>/` sem token
    em paralelo e pode sobrescrever a nossa URL.
    """
    from jnius import autoclass

    atividade = autoclass("org.kivy.android.PythonActivity")
    for _ in range(tentativas):
        atividade.loadUrl(url)
        time.sleep(intervalo)


def preparar_barras():
    """Barras do Android transparentes, com os ícones certos em cada tela.

    Depois de aplicar, lê de volta o estado da janela e grava no log: é a
    prova de que as barras estão mesmo transparentes no aparelho.
    """
    from atenaspy.nucleo import barras

    if not barras.acompanhar():
        return False
    estado = barras.resumo(barras.diagnostico())
    logger.info("barras do sistema: %s", estado)
    print(f"[atenas] barras do sistema: {estado}", flush=True)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description="Atenas")
    ap.add_argument("--porta", type=int, default=PORTA_PADRAO)
    ap.add_argument("--host", default=HOST)
    args = ap.parse_args(argv)
    configurar_log()
    configurar_tls()
    preparar_workspace()

    try:
        servidor, url = subir(args.porta, args.host)
    except OSError as erro:
        print(f"Não consegui abrir {args.host}:{args.porta} ({erro}).", flush=True)
        return 1

    porta = servidor.server_address[1]
    print(f"Atenas vivo em {args.host}:{porta}", flush=True)
    logger.info("Atenas vivo em %s:%d", args.host, porta)
    try:
        if no_android():
            threading.Thread(target=servidor.serve_forever, daemon=True).start()
            if porta != PORTA_PADRAO:
                print(f"[atenas] aviso: a WebView espera a porta {PORTA_PADRAO} (p4a.port).", flush=True)
            try:
                preparar_barras()
            except Exception as erro:  # borda do sistema: só a janela do Android falha aqui  # noqa: BLE001
                print(f"[atenas] barras do sistema: {erro}", flush=True)
            try:
                abrir_webview(url)
            except Exception as erro:  # jnius ausente ou WebView indisponível  # noqa: BLE001 - borda do sistema: falha isolada nao deve derrubar o processo
                print(f"[atenas] nao consegui abrir a WebView: {erro}", flush=True)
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
