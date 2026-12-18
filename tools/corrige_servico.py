#!/usr/bin/env python3
"""Instala no p4a o servico que mantem o Atenas vivo em segundo plano.

O bootstrap `webview` roda o Python dentro do processo do app, sem servico em
primeiro plano: ao sair da tela o Android corta a rede e depois mata o
processo, e a tarefa do chat morre. O `android.services` do buildozer nao
serve, porque o p4a o poe em outro processo.

Este script acrescenta ao p4a:
  - AtenasServico.java: um servico em primeiro plano, no MESMO processo do
    app, com notificacao e trava de CPU (ligado por atenaspy/nucleo/segundoplano.py);
  - o registro desse servico no AndroidManifest.tmpl.xml do bootstrap.

So roda no CI, numa copia do p4a; o repositorio do p4a nao e alterado.
As permissoes (FOREGROUND_SERVICE, FOREGROUND_SERVICE_SPECIAL_USE, WAKE_LOCK)
ja estao no buildozer.spec.

Uso:
    python tools/corrige_servico.py CAMINHO_DO_P4A
"""

import argparse
import os
import sys

BASE = os.path.join("pythonforandroid", "bootstraps", "webview", "build")
JAVA = os.path.join(BASE, "src", "main", "java", "org", "kivy", "android", "AtenasServico.java")
MANIFESTO = os.path.join(BASE, "templates", "AndroidManifest.tmpl.xml")
MARCA = "org.kivy.android.AtenasServico"

ANCORA = (
    "        {% if service %}\n"
    '        <service android:name="org.kivy.android.PythonService"\n'
)
SERVICO = (
    '        <service android:name="org.kivy.android.AtenasServico"\n'
    '                 android:exported="false"\n'
    '                 android:foregroundServiceType="specialUse">\n'
    '            <property android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"\n'
    '                      android:value="tarefa do agente em andamento" />\n'
    "        </service>\n"
    "\n"
)

FONTE_JAVA = """package org.kivy.android;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

/**
 * Servico em primeiro plano do Atenas: mantem o processo (e a rede) vivos
 * enquanto uma tarefa do chat roda e o app esta em segundo plano. Roda no
 * mesmo processo do app; quem liga e desliga e o Python (segundoplano.py).
 */
public class AtenasServico extends Service {
    private static final String TAG = "AtenasServico";
    private static final String CANAL = "atenas_segundo_plano";
    private static final int NOTIFICACAO = 4244;
    private static final long LIMITE_TRAVA_MS = 3L * 60L * 60L * 1000L;

    private PowerManager.WakeLock trava = null;

    public static void iniciar(Context contexto) {
        Intent pedido = new Intent(contexto, AtenasServico.class);
        if (Build.VERSION.SDK_INT >= 26) {
            contexto.startForegroundService(pedido);
        } else {
            contexto.startService(pedido);
        }
    }

    public static void parar(Context contexto) {
        contexto.stopService(new Intent(contexto, AtenasServico.class));
    }

    @Override
    public IBinder onBind(Intent intencao) {
        return null;
    }

    @Override
    public int onStartCommand(Intent intencao, int opcoes, int ident) {
        try {
            emPrimeiroPlano();
            seguraCpu();
        } catch (Exception erro) {
            Log.e(TAG, "nao consegui ficar em primeiro plano: " + erro);
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    private void emPrimeiroPlano() {
        NotificationManager gerente =
                (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        Notification.Builder montador;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel canal = new NotificationChannel(
                    CANAL, "Atenas em segundo plano", NotificationManager.IMPORTANCE_LOW);
            gerente.createNotificationChannel(canal);
            montador = new Notification.Builder(this, CANAL);
        } else {
            montador = new Notification.Builder(this);
        }
        montador.setContentTitle("Atenas")
                .setContentText("Tarefa em andamento")
                .setSmallIcon(getApplicationInfo().icon)
                .setOngoing(true);
        Intent abrir = getPackageManager().getLaunchIntentForPackage(getPackageName());
        if (abrir != null) {
            montador.setContentIntent(
                    PendingIntent.getActivity(this, 0, abrir, PendingIntent.FLAG_IMMUTABLE));
        }
        Notification notificacao = montador.build();
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(
                    NOTIFICACAO, notificacao, ServiceInfo.FOREGROUND_SERVICE_TYPE_MANIFEST);
        } else {
            startForeground(NOTIFICACAO, notificacao);
        }
    }

    private void seguraCpu() {
        if (trava == null) {
            PowerManager gerente = (PowerManager) getSystemService(Context.POWER_SERVICE);
            trava = gerente.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Atenas:segundoplano");
            trava.setReferenceCounted(false);
        }
        trava.acquire(LIMITE_TRAVA_MS);
    }

    @Override
    public void onDestroy() {
        if (trava != null && trava.isHeld()) {
            trava.release();
        }
        stopForeground(true);
        super.onDestroy();
    }
}
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Instala o servico de segundo plano no p4a.")
    ap.add_argument("p4a", help="pasta do python-for-android")
    args = ap.parse_args(argv)

    caminho_java = os.path.join(args.p4a, JAVA)
    caminho_manifesto = os.path.join(args.p4a, MANIFESTO)
    if not os.path.isdir(os.path.dirname(caminho_java)):
        print("pasta do Java do bootstrap nao encontrada:", os.path.dirname(caminho_java), file=sys.stderr)
        return 1
    if not os.path.isfile(caminho_manifesto):
        print("AndroidManifest.tmpl.xml nao encontrado em", caminho_manifesto, file=sys.stderr)
        return 1
    with open(caminho_manifesto, encoding="utf-8") as f:
        manifesto = f.read()
    if MARCA in manifesto:
        print("ja instalado:", caminho_manifesto)
        return 0
    if manifesto.count(ANCORA) != 1:
        print("o p4a mudou: ponto de ancoragem do manifesto nao encontrado (ou repetido)", file=sys.stderr)
        return 1

    manifesto = manifesto.replace(ANCORA, SERVICO + ANCORA, 1)
    with open(caminho_java, "w", encoding="utf-8") as f:
        f.write(FONTE_JAVA)
    with open(caminho_manifesto, "w", encoding="utf-8") as f:
        f.write(manifesto)
    print("instalado:", caminho_java)
    return 0


if __name__ == "__main__":
    sys.exit(main())
