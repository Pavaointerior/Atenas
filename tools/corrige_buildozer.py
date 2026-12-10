#!/usr/bin/env python3
"""Contorna um bug do buildozer 1.6.0, só no CI.

O `sdkmanager` lista `build-tools;38.0.0-rc1`; o buildozer converte o nome com
`packaging.version.parse` e, ao remontar a string, perde o hífen: pede
`build-tools;38.0.0rc1`, que o próprio sdkmanager não reconhece. Resultado:
nada é instalado, a pasta build-tools fica vazia e o job morre em
"Aidl not found" (exit 1), antes de qualquer código do Atenas rodar.

A correção é local e reversível: ignorar versões com letras (rc, beta, alpha)
ao montar a lista de candidatas, e o buildozer passa a pegar a última estável.

Uso:
    python tools/corrige_buildozer.py                 # buildozer instalado
    python tools/corrige_buildozer.py --arquivo F    # testa um arquivo qualquer
"""

import argparse
import importlib.util
import os
import sys

ANCORA = "            build_tools_versions.append(parse(version))"
GUARDA = (
    "            if any(c.isalpha() for c in version):\n"
    "                continue\n"
)


def caminho_padrao():
    """android.py do buildozer instalado, ou None se ele não estiver presente."""
    if importlib.util.find_spec("buildozer") is None:
        return None
    import buildozer
    return os.path.join(os.path.dirname(buildozer.__file__), "targets", "android.py")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Corrige o bug de build-tools rc do buildozer.")
    ap.add_argument("--arquivo", help="android.py alternativo (para testar o patch)")
    args = ap.parse_args(argv)

    caminho = args.arquivo or caminho_padrao()
    if not caminho:
        print("buildozer não instalado: nada a corrigir.", file=sys.stderr)
        return 1

    with open(caminho, encoding="utf-8") as f:
        fonte = f.read()
    if GUARDA in fonte:
        print("já corrigido:", caminho)
        return 0
    if ANCORA not in fonte:
        print("ponto de ancoragem não encontrado em", caminho, file=sys.stderr)
        return 1

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(fonte.replace(ANCORA, GUARDA + ANCORA, 1))
    print("corrigido:", caminho)
    return 0


if __name__ == "__main__":
    sys.exit(main())
