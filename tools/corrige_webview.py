#!/usr/bin/env python3
"""Dá à WebView do APK o que o bootstrap `webview` do python-for-android não traz.

No `PythonActivity.java` dele a WebView só recebe um `WebViewClient`. Sem um
`WebChromeClient`, o Android ignora em silêncio o `<input type="file">` (o
seletor de foto e de arquivo nunca abre) e o `getUserMedia` (microfone e
câmera da página).

Este script acrescenta ao Java um `WebChromeClient` com o seletor de arquivos e
o pedido de microfone e câmera (só para a própria página local, 127.0.0.1).
O retorno da janela do Android usa os ganchos que o próprio PythonActivity já
tem (`registerActivityResultListener` e `addPermissionsCallback`). Só roda no
CI, numa cópia do p4a; o repositório do p4a não é alterado.

Tambem deixa a janela pronta antes do primeiro quadro (barras transparentes,
conteudo de ponta a ponta) e a WebView na cor do app (#0e1214), para nao
piscar branco nem reencaixar a tela no boot.

Uso:
    python tools/corrige_webview.py CAMINHO_DO_P4A
"""

import argparse
import os
import sys

JAVA = os.path.join(
    "pythonforandroid", "bootstraps", "webview", "build", "src", "main",
    "java", "org", "kivy", "android", "PythonActivity.java",
)
MARCA = "AtenasChromeClient"

IMPORTS_ANCORA = "import android.webkit.WebViewClient;\n"
IMPORTS = (
    IMPORTS_ANCORA
    + "import android.Manifest;\n"
    + "import android.app.Activity;\n"
    + "import android.content.ClipData;\n"
    + "import android.net.Uri;\n"
    + "import android.webkit.PermissionRequest;\n"
    + "import android.webkit.ValueCallback;\n"
    + "import android.webkit.WebChromeClient;\n"
)

MEMBROS_ANCORA = "    protected static WebView mWebView;\n"
MEMBROS = MEMBROS_ANCORA + """
    // ---- Atenas: o que a WebView do bootstrap do p4a não traz ----
    private static final int ATENAS_PEDIDO_ARQUIVO = 4242;
    private static final int ATENAS_PEDIDO_MIDIA = 4243;
    private ValueCallback<Uri[]> atenasArquivo = null;
    private PermissionRequest atenasMidia = null;

    // Le o que o usuario escolheu, cobrindo os dois formatos de retorno:
    // ClipData (Google Fotos, multipla escolha) e getData() (arquivos comuns).
    private Uri[] atenasLerEscolha(int resultado, Intent dados) {
        if (resultado != Activity.RESULT_OK || dados == null) {
            return null;
        }
        ClipData varias = dados.getClipData();
        if (varias != null && varias.getItemCount() > 0) {
            Uri[] lidas = new Uri[varias.getItemCount()];
            for (int i = 0; i < varias.getItemCount(); i++) {
                lidas[i] = varias.getItemAt(i).getUri();
            }
            return lidas;
        }
        Uri uma = dados.getData();
        if (uma != null) {
            return new Uri[] {uma};
        }
        return null;
    }

    private class AtenasChromeClient extends WebChromeClient {
        AtenasChromeClient() {
            // Devolve à página o que o usuário escolheu na janela do Android.
            registerActivityResultListener(
                    new ActivityResultListener() {
                        @Override
                        public void onActivityResult(int codigo, int resultado, Intent dados) {
                            android.util.Log.e("ATENAS-ANEXO", "onActivityResult codigo=" + codigo
                                    + " resultado=" + resultado
                                    + " dados=" + (dados == null ? "null" : dados.toString())
                                    + " callback=" + (atenasArquivo == null ? "null" : "vivo"));
                            if (codigo != ATENAS_PEDIDO_ARQUIVO || atenasArquivo == null) {
                                android.util.Log.e("ATENAS-ANEXO", "ignorado: codigo ou callback invalido");
                                return;
                            }
                            // O Google Fotos devolve a escolha em getClipData(), nao em
                            // getData(). O parseResult do AOSP so olha getData() quando
                            // ha uma unica imagem, e por isso a foto "sumia".
                            Uri[] escolhidos = atenasLerEscolha(resultado, dados);
                            android.util.Log.e("ATENAS-ANEXO", "escolha -> "
                                    + (escolhidos == null ? "null" : escolhidos.length + " uri(s)"));
                            atenasArquivo.onReceiveValue(escolhidos);
                            atenasArquivo = null;
                        }
                    });
            // Resposta da janelinha de microfone e câmera. O PythonActivity guarda
            // um só callback: se o app passar a usar o módulo `android.permissions`
            // do p4a, ele toma o lugar deste.
            addPermissionsCallback(
                    new PermissionsCallback() {
                        @Override
                        public void onRequestPermissionsResult(
                                int codigo, String[] permissoes, int[] resultados) {
                            if (codigo != ATENAS_PEDIDO_MIDIA || atenasMidia == null) {
                                return;
                            }
                            PermissionRequest pedido = atenasMidia;
                            atenasMidia = null;
                            boolean todas = resultados.length > 0;
                            for (int resultado : resultados) {
                                if (resultado != PackageManager.PERMISSION_GRANTED) {
                                    todas = false;
                                }
                            }
                            if (todas) {
                                pedido.grant(pedido.getResources());
                            } else {
                                pedido.deny();
                            }
                        }
                    });
        }

        // Botão de foto e de arquivo: abre a janela de seleção do Android.
        @Override
        public boolean onShowFileChooser(
                WebView view, ValueCallback<Uri[]> retorno, FileChooserParams params) {
            if (atenasArquivo != null) {
                atenasArquivo.onReceiveValue(null);
            }
            atenasArquivo = retorno;
            try {
                Intent pedido = params.createIntent();
                android.util.Log.e("ATENAS-ANEXO", "onShowFileChooser: " + pedido
                        + " acao=" + (pedido == null ? "null" : pedido.getAction())
                        + " tipo=" + (pedido == null ? "null" : pedido.getType()));
                startActivityForResult(pedido, ATENAS_PEDIDO_ARQUIVO);
            } catch (Exception erro) {
                android.util.Log.e("ATENAS-ANEXO", "falhou ao abrir o seletor: " + erro);
                atenasArquivo = null;
                return false;
            }
            return true;
        }

        // Microfone e câmera dentro da página (getUserMedia).
        @Override
        public void onPermissionRequest(final PermissionRequest pedido) {
            runOnUiThread(
                    new Runnable() {
                        @Override
                        public void run() {
                            String host =
                                    pedido.getOrigin() == null
                                            ? null
                                            : pedido.getOrigin().getHost();
                            if (!"127.0.0.1".equals(host) && !"localhost".equals(host)) {
                                pedido.deny();
                                return;
                            }
                            ArrayList<String> faltam = new ArrayList<String>();
                            for (String recurso : pedido.getResources()) {
                                String permissao = null;
                                if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(recurso)) {
                                    permissao = Manifest.permission.RECORD_AUDIO;
                                } else if (PermissionRequest.RESOURCE_VIDEO_CAPTURE
                                        .equals(recurso)) {
                                    permissao = Manifest.permission.CAMERA;
                                }
                                if (permissao != null
                                        && checkSelfPermission(permissao)
                                                != PackageManager.PERMISSION_GRANTED) {
                                    faltam.add(permissao);
                                }
                            }
                            if (faltam.isEmpty()) {
                                pedido.grant(pedido.getResources());
                                return;
                            }
                            atenasMidia = pedido;
                            requestPermissions(
                                    faltam.toArray(new String[0]), ATENAS_PEDIDO_MIDIA);
                        }
                    });
        }
    }

    // Janela pronta antes do primeiro quadro: barras transparentes e conteudo
    // de ponta a ponta. Os icones das barras ficam por conta do Python.
    private void atenasPrepararJanela() {
        try {
            android.view.Window janela = getWindow();
            janela.addFlags(
                    android.view.WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
            janela.setStatusBarColor(android.graphics.Color.TRANSPARENT);
            janela.setNavigationBarColor(android.graphics.Color.TRANSPARENT);
            if (android.os.Build.VERSION.SDK_INT >= 29) {
                janela.setNavigationBarContrastEnforced(false);
                janela.setStatusBarContrastEnforced(false);
            }
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                janela.setDecorFitsSystemWindows(false);
            } else {
                janela.getDecorView().setSystemUiVisibility(
                        android.view.View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                                | android.view.View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                                | android.view.View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
            }
        } catch (Exception erro) {
            android.util.Log.e("ATENAS-JANELA", "nao consegui preparar a janela: " + erro);
        }
    }
    // ---- fim do trecho do Atenas ----
"""

USO_ANCORA = "            mLayout = new AbsoluteLayout(PythonActivity.mActivity);\n"
USO = "            mWebView.setWebChromeClient(new AtenasChromeClient());\n" + USO_ANCORA

# A janela nasce pronta (antes de mostrar a presplash) e a WebView nasce na cor do
# app: sem isto ela desenha branco ate a primeira pagina pintar.
CRIAR_ANCORA = "        this.showLoadingScreen();\n"
CRIAR = "        atenasPrepararJanela();\n" + CRIAR_ANCORA
FUNDO_ANCORA = "            mWebView = new WebView(PythonActivity.mActivity);\n"
FUNDO = FUNDO_ANCORA + "            mWebView.setBackgroundColor(0xFF0E1214);\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Dá seletor de arquivos e mídia à WebView do p4a.")
    ap.add_argument("p4a", help="pasta do python-for-android")
    args = ap.parse_args(argv)

    caminho = os.path.join(args.p4a, JAVA)
    if not os.path.isfile(caminho):
        print("PythonActivity.java não encontrado em", caminho, file=sys.stderr)
        return 1
    with open(caminho, encoding="utf-8") as f:
        fonte = f.read()
    if MARCA in fonte:
        print("já corrigido:", caminho)
        return 0
    if "WebChromeClient" in fonte:
        print("o p4a mudou: o PythonActivity.java já tem um WebChromeClient", file=sys.stderr)
        return 1
    for gancho in ("registerActivityResultListener", "addPermissionsCallback"):
        if gancho not in fonte:
            print(f"o p4a mudou: o PythonActivity.java não tem mais {gancho}", file=sys.stderr)
            return 1
    for ancora in (IMPORTS_ANCORA, MEMBROS_ANCORA, USO_ANCORA, CRIAR_ANCORA, FUNDO_ANCORA):
        if fonte.count(ancora) != 1:
            print("ponto de ancoragem não encontrado (ou repetido):", ancora.strip(), file=sys.stderr)
            return 1

    fonte = fonte.replace(IMPORTS_ANCORA, IMPORTS, 1)
    fonte = fonte.replace(MEMBROS_ANCORA, MEMBROS, 1)
    fonte = fonte.replace(USO_ANCORA, USO, 1)
    fonte = fonte.replace(CRIAR_ANCORA, CRIAR, 1)
    fonte = fonte.replace(FUNDO_ANCORA, FUNDO, 1)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(fonte)
    print("corrigido:", caminho)
    return 0


if __name__ == "__main__":
    sys.exit(main())
