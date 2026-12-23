package org.kivy.android;

import android.app.Activity;
import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

/**
 * Lado da tela: quando a escuta abre o app, acende a tela e pede o desbloqueio.
 * O Live so comeca com o aparelho desbloqueado (quem confere e o Python).
 */
public final class AtenasVozPonte {
    private AtenasVozPonte() {
    }

    public static void chegou(final Activity tela, Intent intencao) {
        if (intencao == null || !intencao.getBooleanExtra("atenas_voz", false)
                || Build.VERSION.SDK_INT < 27) {
            return;
        }
        intencao.removeExtra("atenas_voz");
        tela.setShowWhenLocked(true);
        tela.setTurnScreenOn(true);
        tela.getWindow().getDecorView().postDelayed(new Runnable() {
            @Override
            public void run() {
                KeyguardManager guarda =
                        (KeyguardManager) tela.getSystemService(Context.KEYGUARD_SERVICE);
                if (!guarda.isKeyguardLocked()) {
                    recolher(tela);
                    return;
                }
                guarda.requestDismissKeyguard(tela, new KeyguardManager.KeyguardDismissCallback() {
                    @Override
                    public void onDismissSucceeded() {
                        recolher(tela);
                    }

                    @Override
                    public void onDismissCancelled() {
                        recolher(tela);
                    }

                    @Override
                    public void onDismissError() {
                        recolher(tela);
                    }
                });
            }
        }, 600L);
    }

    // O app nao fica por cima da tela de bloqueio depois disso.
    private static void recolher(Activity tela) {
        if (Build.VERSION.SDK_INT >= 27) {
            tela.setShowWhenLocked(false);
            tela.setTurnScreenOn(false);
        }
    }
}
