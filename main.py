#!/usr/bin/env python3
"""Atenas — entrada de desenvolvimento (Termux/desktop).

    python main.py             # 127.0.0.1:5002
    python main.py --porta 0   # porta livre, escolhida pelo sistema

Dentro do APK quem roda é android_main.py; o servidor é o mesmo.
"""

import argparse
import sys

from atenaspy.servidor import HOST, PORTA_PADRAO, subir


def main(argv=None):
    ap = argparse.ArgumentParser(description="Atenas (F0)")
    ap.add_argument("--porta", type=int, default=PORTA_PADRAO)
    ap.add_argument("--host", default=HOST)
    args = ap.parse_args(argv)

    try:
        servidor, url = subir(args.porta, args.host)
    except OSError as e:
        print("Não consegui abrir %s:%d (%s)." % (args.host, args.porta, e), flush=True)
        return 1

    # flush=True porque no APK a saída é bufferizada e o log é a única janela.
    print("Atenas vivo em %s:%d" % (args.host, servidor.server_address[1]), flush=True)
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
    sys.exit(main())
