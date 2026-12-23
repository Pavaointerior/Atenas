#!/usr/bin/env python3
"""Instala no p4a a escuta do nome "Atenas" (só no CI, numa cópia do p4a).

Copia os Java de tools/escuta/, registra o serviço no manifesto (processo
":escuta", tipo microfone) e liga a PythonActivity à ponte da tela. Também
libera o áudio sem toque na WebView, para o Live abrir sozinho.

Uso:
    python tools/corrige_escuta.py CAMINHO_DO_P4A
"""

import argparse
import os
import sys

BASE = os.path.join("pythonforandroid", "bootstraps", "webview", "build")
PASTA_JAVA = os.path.join(BASE, "src", "main", "java", "org", "kivy", "android")
MANIFESTO = os.path.join(BASE, "templates", "AndroidManifest.tmpl.xml")
FONTES = ("AtenasEscuta.java", "AtenasVozPonte.java")
MARCA = "org.kivy.android.AtenasEscuta"

ANCORA_SERVICO = (
    "        {% if service %}\n"
    '        <service android:name="org.kivy.android.PythonService"\n'
)
SERVICO = (
    '        <service android:name="org.kivy.android.AtenasEscuta"\n'
    '                 android:exported="false"\n'
    '                 android:process=":escuta"\n'
    '                 android:foregroundServiceType="microphone" />\n'
    "\n"
)

# (âncora, trecho que entra logo depois dela)
LIGACOES = (
    ("        this.mActivity = this;\n",
     "        AtenasVozPonte.chegou(this, getIntent());\n"),
    ("    protected void onNewIntent(Intent intent) {\n",
     "        AtenasVozPonte.chegou(this, intent);\n"),
    ("mWebView.getSettings().setDomStorageEnabled(true);\n",
     "            mWebView.getSettings().setMediaPlaybackRequiresUserGesture(false);\n"),
)


def _ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def _gravar(caminho, texto):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Instala a escuta por voz no p4a.")
    ap.add_argument("p4a", help="pasta do python-for-android")
    args = ap.parse_args(argv)

    atividade = os.path.join(args.p4a, PASTA_JAVA, "PythonActivity.java")
    manifesto = os.path.join(args.p4a, MANIFESTO)
    for caminho in (atividade, manifesto):
        if not os.path.isfile(caminho):
            print("arquivo do p4a não encontrado:", caminho, file=sys.stderr)
            return 1
    texto_manifesto = _ler(manifesto)
    if MARCA in texto_manifesto:
        print("já instalado:", manifesto)
        return 0
    java = _ler(atividade)
    for texto, ancora in [(texto_manifesto, ANCORA_SERVICO)] + [(java, a) for a, _ in LIGACOES]:
        if texto.count(ancora) != 1:
            print("o p4a mudou, âncora não encontrada (ou repetida):", ancora.strip(), file=sys.stderr)
            return 1

    for ancora, trecho in LIGACOES:
        java = java.replace(ancora, ancora + trecho, 1)
    origem = os.path.join(os.path.dirname(os.path.abspath(__file__)), "escuta")
    for nome in FONTES:
        _gravar(os.path.join(args.p4a, PASTA_JAVA, nome), _ler(os.path.join(origem, nome)))
    _gravar(atividade, java)
    _gravar(manifesto, texto_manifesto.replace(ANCORA_SERVICO, SERVICO + ANCORA_SERVICO, 1))
    print("escuta instalada no p4a")
    return 0


if __name__ == "__main__":
    sys.exit(main())
