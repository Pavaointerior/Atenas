"""Atenas — entrada quando empacotado no APK (python-for-android).

O bootstrap `webview` do p4a abre a WebView na URL do servidor local; aqui só
subimos esse servidor numa thread para não bloquear. Este é o único ponto que
depende do bootstrap: se a build abrir a WebView em outra porta, ajuste
PORTA_PADRAO em atenaspy/servidor.py e o buildozer.spec.

No Termux/desktop quem roda é main.py.
"""

import threading

from atenaspy.servidor import PORTA_PADRAO, subir


def iniciar(porta=PORTA_PADRAO):
    """Sobe o servidor em thread e devolve (servidor, url)."""
    servidor, url = subir(porta)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print("[atenas] servidor em " + url, flush=True)
    return servidor, url


def main():
    servidor, _ = iniciar()
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        servidor.server_close()


if __name__ == "__main__":
    main()
