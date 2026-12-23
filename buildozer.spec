[app]

# Nome e identificador do app.
title = Atenas
package.name = atenas
package.domain = com.atenas

# Código-fonte: a raiz do repositório.
source.dir = .
# Todo o projeto vai para o APK (a arvore do app e a arvore real).
source.include_exts = py,html,css,js,json,svg,png,webmanifest,md,txt,spec,yml,yaml,sh,ini,cfg
# arquivos sem extensao (o filtro acima nao os pega)
source.include_patterns = .gitignore
# estado e artefatos de build ficam de fora
source.exclude_dirs = .git,.buildozer,bin,dados,workspace,__pycache__

version = 0.1.7
android.numeric_version = 1

# F0 não precisa de nada além da stdlib.
requirements = python3
p4a.bootstrap = webview
# Branch estavel do python-for-android (o default do buildozer). No `develop`
# o p4a compila os modulos do app para .pyc e o APK sai sem os fontes: quem
# apagava os .pyc no aparelho ficava sem codigo e o boot travava na primeira
# tela (ninguem responde na porta do p4a). Fixado aqui para o APK levar os .py.
p4a.branch = master
# Os .py vao para o APK como .py, nao como .pyc. Sem esta chave o p4a chama
# make_tar(byte_compile_python=True) do bootstrap e o private.tar sai so com
# bytecode: no aparelho nao existe atenaspy/nucleo/*.py (o editor lista .pyc,
# "Limpar .pyc"/"Reiniciar app" apaga o proprio codigo e o boot morre).
# Com ela o p4a recebe --no-byte-compile-python (buildozer 1.6.0).
android.no-byte-compile-python = 1
# Porta em que o bootstrap `webview` do p4a procura o servidor e troca a
# `_load.html` pela pagina de verdade. O default do p4a é 5000: sem esta
# linha a WebView nunca acha o servidor. Quem escuta aqui é o servidor de
# boot (atenaspy/boot.py); o servidor principal sobe em porta livre.
p4a.port = 5002

# Rotação livre. O p4a só aceita portrait/landscape/*-reverse; o buildozer
# expande "all" nas quatro e o manifest fica "unspecified", então o app gira.
orientation = all
fullscreen = 0

# Icone do launcher e tela de entrada. O Android nao le SVG: sao PNG gerados
# por tools/gerar_icones.py (o mesmo desenho da logo, no verde do tema).
icon.filename = %(source.dir)s/www/icones/ic_launcher.png
# Primeira tela do app: a logo do Atenas sobre o verde do tema. Sem esta
# linha o p4a usa o presplash padrao dele (logo do python-for-android), que
# era a "logo errada" exibida antes da tela de boot.
# Presplash liso (sem logo): a logo existe so na _boot.html, sem troca.
presplash.filename = %(source.dir)s/www/icones/presplash_liso.png
# Fundo da tela de entrada: o verde do chat, para nao piscar outra cor no boot.
android.presplash_color = #0e1214
# Tema nativo escuro: janela e barras abrem no verde do app.
android.apptheme = @style/AtenasTema
android.add_resources = res_atenas
# Pagina de carregamento da WebView (substitui a _load.html do p4a,
# que mostrava barras roxas): fundo do tema e o logo.
android.add_assets = www/icones/_load.html:_load.html, www/icones/_boot.html:_boot.html

# arm64-v8a cobre praticamente qualquer tablet/celular atual; armv7 entra
# depois, quando o F0 estiver provado.
android.archs = arm64-v8a
android.api = 34
android.minapi = 24
android.ndk_api = 24
android.accept_sdk_license = True

# NÃO existe chave para fixar build-tools no buildozer 1.6.0: ele sempre pega
# a "última" da lista e, com a 38.0.0-rc1, monta um nome inválido. Quem trata
# isso é tools/corrige_buildozer.py, rodado antes do build no CI.

# Permissões declaradas na casca: rede, servidor vivo em segundo plano,
# notificações, arquivos/mídia, microfone e câmera.
android.permissions = INTERNET, ACCESS_NETWORK_STATE, WAKE_LOCK, FOREGROUND_SERVICE, FOREGROUND_SERVICE_SPECIAL_USE, REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, RECEIVE_BOOT_COMPLETED, POST_NOTIFICATIONS, VIBRATE, READ_EXTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE, MANAGE_EXTERNAL_STORAGE, READ_MEDIA_IMAGES, READ_MEDIA_VIDEO, READ_MEDIA_AUDIO, RECORD_AUDIO, MODIFY_AUDIO_SETTINGS, CAMERA, FOREGROUND_SERVICE_MICROPHONE, SYSTEM_ALERT_WINDOW

# Deixar o app ser copiado/backup pelo sistema não é necessário no F0.
android.allow_backup = False
# escuta do nome "Atenas" (tools/corrige_escuta.py)
android.gradle_dependencies = com.alphacephei:vosk-android:0.3.75@aar, net.java.dev.jna:jna:5.18.1@aar

[buildozer]
log_level = 2
warn_on_root = 1
