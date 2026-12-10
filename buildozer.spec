[app]

# Nome e identificador do app.
title = Atenas
package.name = atenas
package.domain = com.atenas

# Código-fonte: a raiz do repositório.
source.dir = .
source.include_exts = py,html,css,js,json,svg,png,webmanifest,md,txt

version = 0.1.0
android.numeric_version = 1

# F0 não precisa de nada além da stdlib.
requirements = python3
p4a.bootstrap = webview
p4a.branch = develop

orientation = portrait
fullscreen = 0

# arm64-v8a cobre praticamente qualquer tablet/celular atual; armv7 entra
# depois, quando o F0 estiver provado.
android.archs = arm64-v8a
android.api = 34
android.minapi = 24
android.ndk_api = 24
android.accept_sdk_license = True

# Sem esta linha o buildozer pede build-tools "38.0.0rc1" (preview que o
# sdkmanager não lista) e o job morre em "Aidl not found" / exit 1.
# 34.0.0 é a última estável que o sdkmanager antigo do buildozer enxerga.
android.build_tools_version = 34.0.0

# O servidor é local: só a INTERNET (para as APIs dos provedores, no F2).
android.permissions = INTERNET

# Deixar o app ser copiado/backup pelo sistema não é necessário no F0.
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
