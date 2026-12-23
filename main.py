#!/usr/bin/env python3
"""Atenas — entrada única, no Termux/desktop e dentro do APK.

Termux/desktop:  sobe o servidor e bloqueia (Ctrl+C encerra).
APK:             sobe só o servidor de boot e aponta a WebView para a tela
                 `_boot.html`. O servidor principal só entra no ar quando o
                 usuário aperta "Subir servidor" — é o que evita o boot
                 duplo (presplash + página de carregamento) que piscava.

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


def abrir_webview(url):
    """Pede ao Java que carregue a URL na WebView do p4a.

    `PythonActivity.loadUrl` é `static` e já agenda a troca na thread de UI —
    não é preciso Runnable nem runOnUiThread.
    """
    from jnius import autoclass

    autoclass("org.kivy.android.PythonActivity").loadUrl(url)


def preparar_barras():
    """Barras do Android transparentes, com os ícones certos em cada tela."""
    from atenaspy.nucleo import barras

    if not barras.acompanhar():
        return False
    estado = barras.resumo(barras.diagnostico())
    logger.info("barras do sistema: %s", estado)
    print(f"[atenas] barras do sistema: {estado}", flush=True)
    return True


def caminho_da_pagina_boot():
    """Onde está a `_boot.html`: asset do APK ou www/ no Termux."""
    from atenaspy.nucleo import caminhos

    return os.path.join(caminhos.www(), "icones", "_boot.html")


def garantir_boot_na_webview(endereco, espera=2.0):
    """Abre a tela de boot so se a WebView ainda nao a carregou.

    O Java do p4a ja carrega esta mesma URL assim que a porta responde; abrir
    de novo recarregava a pagina e a logo sumia e voltava. A carga manual fica
    so de reserva (ex.: app reaberto com o processo ainda vivo).
    """
    from atenaspy.nucleo import barras

    base = endereco.rstrip("/")
    limite = time.monotonic() + espera
    while time.monotonic() < limite:
        url = barras.url_atual()
        if url and url.rstrip("/").startswith(base):
            return False
        time.sleep(0.15)
    abrir_webview(endereco)
    return True


def subir_servidor_principal():
    """Chamado pelo botão da tela de boot: sobe o HTTP e abre a WebView.

    Devolve a URL com token. O servidor fica em thread daemon; o processo já
    está preso no `Event().wait()` do boot.
    """
    from atenaspy import servidor as srv

    if srv.esta_no_ar():
        return srv.url_atual()
    # Porta livre: a 5002 fica com o servidor de boot (é o `p4a.port`).
    servidor, url = srv.subir(porta=0)
    srv.guardar(servidor, url)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    logger.info("servidor principal no ar: %s", url)
    abrir_webview(url)
    return url


def rodar_boot():
    """Modo APK: serve a tela de boot e espera o botão."""
    from atenaspy import boot

    endereco = f"http://{boot.HOST}:{boot.PORTA_BOOT}/"
    servidor = boot.criar(caminho_da_pagina_boot(), subir_servidor_principal)
    boot.subir_em_thread(servidor)
    print(f"[atenas] tela de boot em {endereco}", flush=True)
    logger.info("tela de boot em %s", endereco)
    # Barras transparentes desde a primeira pagina, antes de qualquer coisa
    # aparecer na tela. A pintura da WebView saiu daqui: ela rodava depois de
    # a janela existir e era justamente o branco que piscava no boot. O fundo
    # agora vem do tema (@android:style/Theme.NoTitleBar + presplash_color).
    try:
        preparar_barras()
    except Exception as erro:  # borda do sistema: só a janela do Android falha aqui  # noqa: BLE001
        print(f"[atenas] barras do sistema: {erro}", flush=True)
    try:
        garantir_boot_na_webview(endereco)
    except Exception as erro:  # jnius ausente ou WebView indisponível  # noqa: BLE001
        print(f"[atenas] nao consegui abrir a WebView: {erro}", flush=True)
        print("Abra manualmente:", flush=True)
        print(endereco, flush=True)
    try:
        from atenaspy.nucleo import permissoes

        faltam = permissoes.pedir_basicas()
        permissoes.abrir_pendentes(adiar=bool(faltam))
    except Exception as erro:  # borda do sistema: sem permissao o app abre mesmo assim  # noqa: BLE001
        logger.exception("permissoes")
        print(f"[atenas] permissoes: {erro}", flush=True)
    try:
        from atenaspy.nucleo import escuta

        from atenaspy.nucleo import escuta_nomes

        escuta_nomes.atualizar()
        escuta.restaurar()
        pedido = escuta.tem_pedido()
        logger.info("boot: pedido de voz = %s", pedido)
        if pedido:  # aberto pela voz: sobe sem esperar o botão
            subir_servidor_principal()
    except Exception:  # borda do sistema: sem a escuta o app abre mesmo assim  # noqa: BLE001
        logger.exception("escuta")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nAtenas encerrado.", flush=True)
    finally:
        servidor.server_close()
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Atenas")
    ap.add_argument("--porta", type=int, default=PORTA_PADRAO)
    ap.add_argument("--host", default=HOST)
    args = ap.parse_args(argv)
    configurar_log()
    configurar_tls()
    preparar_workspace()

    if no_android():
        return rodar_boot()

    try:
        servidor, url = subir(args.porta, args.host)
    except OSError as erro:
        print(f"Não consegui abrir {args.host}:{args.porta} ({erro}).", flush=True)
        return 1

    porta = servidor.server_address[1]
    print(f"Atenas vivo em {args.host}:{porta}", flush=True)
    logger.info("Atenas vivo em %s:%d", args.host, porta)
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
