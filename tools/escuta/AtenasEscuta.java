package org.kivy.android;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.content.res.AssetManager;
import android.media.AudioManager;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import android.util.Log;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONObject;
import org.vosk.Model;
import org.vosk.Recognizer;
import org.vosk.android.RecognitionListener;
import org.vosk.android.SpeechService;

/**
 * Escuta do nome "Atenas" (Vosk, no proprio aparelho). Roda no processo
 * ":escuta", para continuar viva quando a tela do app e fechada. Fala com o
 * Python por arquivos em getFilesDir(): atenas_voz_pedido e atenas_voz_estado.
 */
public class AtenasEscuta extends Service implements RecognitionListener {
    private static final String TAG = "AtenasEscuta";
    private static final String CANAL = "atenas_escuta";
    private static final int NOTIFICACAO = 4245;
    private static final float TAXA = 16000f;
    private static final double CONFIANCA = 0.8;
    private static final long PASSO_MS = 2000L;
    // depois de ouvir o nome, da tempo de o app abrir e ligar o Live
    private static final long FOLGA_MS = 20000L;

    private final Handler relogio = new Handler(Looper.getMainLooper());
    private Model modelo = null;
    private SpeechService voz = null;
    private Recognizer reconhecedor = null;
    private PowerManager.WakeLock trava = null;
    private boolean carregando = false;
    private boolean morto = false;
    private int livres = 0;
    private long folgaAte = 0L;
    private long nomesLidos = 0L;
    // nome falado -> id do agente ("" = o ultimo usado)
    private final Map<String, String> nomes = new LinkedHashMap<String, String>();

    public static void iniciar(Context contexto) {
        Intent pedido = new Intent(contexto, AtenasEscuta.class);
        if (Build.VERSION.SDK_INT >= 26) {
            contexto.startForegroundService(pedido);
        } else {
            contexto.startService(pedido);
        }
    }

    public static void parar(Context contexto) {
        contexto.stopService(new Intent(contexto, AtenasEscuta.class));
    }

    @Override
    public IBinder onBind(Intent intencao) {
        return null;
    }

    @Override
    public int onStartCommand(Intent intencao, int opcoes, int ident) {
        try {
            emPrimeiroPlano();
        } catch (Exception erro) {
            // Android 14+: microfone so liga em primeiro plano com o app aberto
            estado("erro: abra o Atenas para voltar a ouvir");
            Log.e(TAG, "primeiro plano: " + erro);
            stopSelf();
            return START_NOT_STICKY;
        }
        if (trava == null) {
            PowerManager energia = (PowerManager) getSystemService(Context.POWER_SERVICE);
            trava = energia.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Atenas:escuta");
            trava.setReferenceCounted(false);
            trava.acquire();
            relogio.postDelayed(vigia, PASSO_MS);
        }
        carregar();
        return START_STICKY;
    }

    private void emPrimeiroPlano() {
        NotificationManager gerente =
                (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        Notification.Builder montador;
        if (Build.VERSION.SDK_INT >= 26) {
            gerente.createNotificationChannel(new NotificationChannel(
                    CANAL, "Atenas ouvindo", NotificationManager.IMPORTANCE_LOW));
            montador = new Notification.Builder(this, CANAL);
        } else {
            montador = new Notification.Builder(this);
        }
        montador.setContentTitle("Atenas")
                .setContentText("Diga \"Atenas\" para abrir")
                .setSmallIcon(getApplicationInfo().icon)
                .setOngoing(true);
        Intent abrir = getPackageManager().getLaunchIntentForPackage(getPackageName());
        if (abrir != null) {
            montador.setContentIntent(
                    PendingIntent.getActivity(this, 0, abrir, PendingIntent.FLAG_IMMUTABLE));
        }
        if (Build.VERSION.SDK_INT >= 30) {
            startForeground(NOTIFICACAO, montador.build(),
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE);
        } else {
            startForeground(NOTIFICACAO, montador.build());
        }
    }

    private void carregar() {
        if (modelo != null || carregando) {
            return;
        }
        carregando = true;
        estado("preparando");
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    final Model pronto = new Model(copiarModelo().getAbsolutePath());
                    relogio.post(new Runnable() {
                        @Override
                        public void run() {
                            carregando = false;
                            if (morto) {
                                pronto.close();
                                return;
                            }
                            modelo = pronto;
                            ouvir();
                        }
                    });
                } catch (Exception erro) {
                    Log.e(TAG, "modelo: " + erro);
                    estado("erro: modelo de voz (" + erro.getMessage() + ")");
                    carregando = false;
                }
            }
        }).start();
    }

    // O Vosk le de pasta comum: copia o modelo dos assets uma vez por versao.
    private File copiarModelo() throws Exception {
        long versao = getPackageManager().getPackageInfo(getPackageName(), 0).lastUpdateTime;
        File destino = new File(getFilesDir(), "vosk-pt");
        File marca = new File(destino, ".pronto-" + versao);
        if (!marca.exists()) {
            copiar(getAssets(), "vosk-pt", destino);
            if (!marca.createNewFile()) {
                Log.w(TAG, "marca do modelo ja existia");
            }
        }
        return destino;
    }

    private void copiar(AssetManager assets, String origem, File destino) throws IOException {
        String[] filhos = assets.list(origem);
        if (filhos != null && filhos.length > 0) {
            if (!destino.isDirectory() && !destino.mkdirs()) {
                throw new IOException("nao criei " + destino);
            }
            for (String filho : filhos) {
                copiar(assets, origem + "/" + filho, new File(destino, filho));
            }
            return;
        }
        try (InputStream entrada = assets.open(origem);
                OutputStream saida = new FileOutputStream(destino)) {
            byte[] bloco = new byte[65536];
            int lidos;
            while ((lidos = entrada.read(bloco)) > 0) {
                saida.write(bloco, 0, lidos);
            }
        }
    }

    private void ouvir() {
        if (voz != null || modelo == null) {
            return;
        }
        try {
            lerNomes();
            JSONArray gramatica = new JSONArray();
            for (String nome : nomes.keySet()) {
                gramatica.put(nome);
            }
            gramatica.put("[unk]");
            reconhecedor = new Recognizer(modelo, TAXA, gramatica.toString());
            reconhecedor.setWords(true);
            voz = new SpeechService(reconhecedor, TAXA);
            voz.startListening(this);
            estado("ouvindo");
        } catch (Exception erro) {
            voz = null;
            Log.e(TAG, "microfone: " + erro);
            estado("erro: microfone");
        }
    }

    private File arquivoDeNomes() {
        return new File(getFilesDir(), "atenas_voz_nomes");
    }

    // Gravado pelo Python (escuta_nomes.py) quando os agentes mudam.
    private void lerNomes() {
        nomes.clear();
        nomes.put("atenas", "");
        File arquivo = arquivoDeNomes();
        nomesLidos = arquivo.lastModified();
        if (nomesLidos == 0L) {
            return;
        }
        try (InputStream entrada = new FileInputStream(arquivo)) {
            ByteArrayOutputStream tudo = new ByteArrayOutputStream();
            byte[] bloco = new byte[4096];
            int lidos;
            while ((lidos = entrada.read(bloco)) > 0) {
                tudo.write(bloco, 0, lidos);
            }
            JSONObject mapa = new JSONObject(tudo.toString("UTF-8"));
            Iterator<String> chaves = mapa.keys();
            while (chaves.hasNext()) {
                String nome = chaves.next();
                nomes.put(nome, mapa.getString(nome));
            }
        } catch (Exception erro) {
            Log.w(TAG, "nomes: " + erro);
        }
    }

    private void soltar() {
        if (voz != null) {
            voz.stop();
            voz.shutdown();
            voz = null;
        }
        if (reconhecedor != null) {
            reconhecedor.close();
            reconhecedor = null;
        }
    }

    // Cede o microfone ao Live e ao ditado, e volta quando ele fica livre.
    private final Runnable vigia = new Runnable() {
        @Override
        public void run() {
            AudioManager audio = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
            int gravando = audio.getActiveRecordingConfigurations().size();
            if (voz != null && arquivoDeNomes().lastModified() != nomesLidos) {
                soltar();
                ouvir();
            } else if (voz != null) {
                if (gravando > 1) {
                    soltar();
                    estado("pausada");
                }
            } else if (modelo != null && SystemClock.elapsedRealtime() >= folgaAte) {
                livres = gravando == 0 ? livres + 1 : 0;
                if (livres >= 2) {
                    livres = 0;
                    ouvir();
                }
            }
            relogio.postDelayed(this, PASSO_MS);
        }
    };

    // Id do agente chamado ("" para Atenas), ou null se nao foi chamada.
    private String chamou(String resultado) {
        try {
            JSONArray palavras = new JSONObject(resultado).optJSONArray("result");
            StringBuilder ditas = new StringBuilder(" ");
            for (int i = 0; palavras != null && i < palavras.length(); i++) {
                JSONObject palavra = palavras.getJSONObject(i);
                ditas.append(palavra.optDouble("conf", 0) >= CONFIANCA
                        ? palavra.optString("word") : "?").append(' ');
            }
            String achado = null;
            for (String nome : nomes.keySet()) {
                if (ditas.indexOf(" " + nome + " ") >= 0
                        && (achado == null || nome.length() > achado.length())) {
                    achado = nome;
                }
            }
            return achado == null ? null : nomes.get(achado);
        } catch (Exception erro) {
            Log.w(TAG, "resultado: " + erro);
        }
        return null;
    }

    @SuppressWarnings("deprecation")
    private void abrirApp(String agente) {
        gravar("atenas_voz_pedido", agente);
        PowerManager energia = (PowerManager) getSystemService(Context.POWER_SERVICE);
        energia.newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK
                | PowerManager.ACQUIRE_CAUSES_WAKEUP, "Atenas:acordar").acquire(5000L);
        Intent abrir = new Intent(this, PythonActivity.class);
        abrir.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        abrir.putExtra("atenas_voz", true);
        startActivity(abrir);
    }

    @Override
    public void onResult(String resultado) {
        if (voz == null) {
            return;
        }
        String agente = chamou(resultado);
        if (agente == null) {
            return;
        }
        soltar();
        folgaAte = SystemClock.elapsedRealtime() + FOLGA_MS;
        livres = 0;
        estado("pausada");
        try {
            abrirApp(agente);
        } catch (Exception erro) {
            Log.e(TAG, "abrir: " + erro);
            estado("erro: nao consegui abrir o app");
        }
    }

    @Override
    public void onPartialResult(String parcial) {
    }

    @Override
    public void onFinalResult(String resultado) {
    }

    @Override
    public void onError(Exception erro) {
        Log.e(TAG, "escuta: " + erro);
        soltar();
        estado("erro: " + erro.getMessage());
    }

    @Override
    public void onTimeout() {
    }

    private void gravar(String nome, String texto) {
        try (OutputStream saida = new FileOutputStream(new File(getFilesDir(), nome))) {
            saida.write(texto.getBytes("UTF-8"));
        } catch (IOException erro) {
            Log.w(TAG, nome + ": " + erro);
        }
    }

    private void estado(String texto) {
        gravar("atenas_voz_estado", texto);
    }

    @Override
    public void onDestroy() {
        morto = true;
        relogio.removeCallbacksAndMessages(null);
        soltar();
        if (modelo != null) {
            modelo.close();
            modelo = null;
        }
        if (trava != null && trava.isHeld()) {
            trava.release();
        }
        estado("desligada");
        stopForeground(true);
        super.onDestroy();
    }
}
