package de.dl9la.frn;

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.AudioTrack;
import android.media.MediaRecorder;

import java.util.Arrays;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

/** Hoeren und Sprechen (8000 Hz, mono, 16 Bit). */
final class Ton {
    static final int RATE = 8000, SENDEZEIT_MAX = 180;
    private static final int VORLAUF = 3, GRENZE = 26000;

    interface Sendung {
        boolean quittung();                         // Startzeichen spielen; false = ausgeschaltet
        void begonnen();
        void fertig(String fehler);                 // null = alles gut
    }

    /** Wird nach einem Durchgang gerufen, wenn der Ton aus dem Netz Luecken hatte. */
    interface Luecken {
        void gemeldet(int anzahl);
    }

    volatile Luecken luecken;
    volatile float pegelRx = -60, pegelTx = -60;
    volatile int begrenzt;                          // Spitzen, die im letzten Durchgang zu laut waren
    private volatile boolean sendeWunsch, sendetGerade;
    private final LinkedBlockingQueue<short[]> puffer = new LinkedBlockingQueue<short[]>();
    private Gsm dekoder;
    private long letztesPaket;

    Ton() {
        Thread t = new Thread(new Runnable() {
            public void run() {
                android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_AUDIO);
                while (true) {
                    try {
                        durchgangAbspielen();
                    } catch (InterruptedException e) {
                        return;
                    } catch (RuntimeException e) {          // Tongeraet kurz nicht da: naechster Versuch
                        puffer.clear();
                    }
                }
            }
        }, "FRN-Ton");
        t.setDaemon(true);
        t.start();
    }

    // ------------------------------------------------------------ Hoeren
    void empfange(byte[] gsm) {
        long jetzt = android.os.SystemClock.elapsedRealtime();
        if (dekoder == null || jetzt - letztesPaket > 1500) dekoder = new Gsm();
        letztesPaket = jetzt;
        if (puffer.size() > 25)                             // mehr als 5 s Rueckstand: aufholen
            while (puffer.size() > VORLAUF) puffer.poll();
        puffer.add(dekoder.dekodiere(gsm));
    }

    private volatile boolean stumm;
    private volatile AudioTrack empfang;
    static final java.util.Set<AudioTrack> signale = new java.util.HashSet<AudioTrack>();
    private static int ruhe;                        // zaehlt hoch, wenn alle begonnenen Signale verstummen sollen
    static volatile int begonnen;                   // Signaltoene und Empfangspakete, fuer die Pruefungen

    /** Ein: sofort still, auch mitten in einem Durchgang oder Signalton. */
    void stumm(boolean an) {
        stumm = an;
        AudioTrack t = empfang;
        try {
            if (t != null) t.setVolume(an ? 0 : 1);
        } catch (IllegalStateException e) {
            // gerade zu Ende
        }
        if (!an) return;
        puffer.clear();
        synchronized (signale) {
            ruhe++;
            for (AudioTrack s : signale) s.setVolume(0);
        }
    }

    void leeren() {
        puffer.clear();
    }

    private void durchgangAbspielen() throws InterruptedException {
        short[] p = puffer.take();
        warteAuf(VORLAUF - 1, 700);                         // etwas Vorrat gegen Ruckeln im Netz
        if (stumm) {
            puffer.clear();
            return;
        }
        int klein = AudioTrack.getMinBufferSize(RATE, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
        AudioTrack t = new AudioTrack(
                new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build(),
                new AudioFormat.Builder().setSampleRate(RATE).setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build(),
                Math.max(klein, 6400), AudioTrack.MODE_STREAM, AudioManager.AUDIO_SESSION_ID_GENERATE);
        try {
            empfang = t;
            t.play();
            int n = 0, loch = 0;
            while (p != null && !stumm) {
                n++;
                pegelRx = pegel(p);
                begonnen++;
                t.write(p, 0, p.length);
                long warte = System.nanoTime();
                p = puffer.poll(1300, TimeUnit.MILLISECONDS);
                if (p != null && System.nanoTime() - warte > 350000000L) {
                    loch++;
                    warteAuf(1, 250);
                }
            }
            if (stumm) {
                t.pause();
                puffer.clear();
                return;
            }
            t.stop();                                       // spielt den Rest noch aus
            if (n < 3) Thread.sleep(500);                   // ganz kurze Durchgaenge starten erst jetzt
            if (loch > 0 && luecken != null) luecken.gemeldet(loch);
        } finally {
            pegelRx = -60;
            empfang = null;
            t.release();
        }
    }

    private void warteAuf(int pakete, long ms) throws InterruptedException {
        long ende = System.nanoTime() + ms * 1000000L;
        while (puffer.size() < pakete && System.nanoTime() < ende) Thread.sleep(20);
    }

    // ------------------------------------------------------------ Sprechen
    boolean sendet() {
        return sendetGerade;
    }

    void sendenAus() {
        sendeWunsch = false;
    }

    void sendenEin(final Frn frn, final float verstaerkung, final Sendung s) {
        sendeWunsch = true;
        if (sendetGerade) return;
        sendetGerade = true;
        new Thread(new Runnable() {
            public void run() {
                android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_URGENT_AUDIO);
                String fehler;
                try {
                    fehler = senden(frn, verstaerkung, s);
                } catch (Exception e) {
                    fehler = Texte.t("Senden abgebrochen: ") + (e.getMessage() == null ? e.toString() : e.getMessage());
                }
                pegelTx = -60;
                sendetGerade = false;
                s.fertig(fehler);
            }
        }, "FRN-Mikro").start();
    }

    private String senden(Frn frn, float verstaerkung, Sendung s) throws Exception {
        int klein = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
        AudioRecord mik;
        try {
            mik = new AudioRecord(MediaRecorder.AudioSource.MIC, RATE, AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT, Math.max(klein * 2, 16000));
        } catch (SecurityException e) {
            return Texte.t("Das Mikrofon ist nicht erlaubt.");
        }
        boolean gefragt = false;
        try {
            if (mik.getState() != AudioRecord.STATE_INITIALIZED) return Texte.t("Das Mikrofon lässt sich nicht öffnen.");
            leeren();
            mik.startRecording();
            gefragt = true;
            if (!frn.sendenStart(3000)) return Texte.t("Keine Sendeerlaubnis (spricht gerade jemand?)");
            if (!sendeWunsch) return null;                  // Taste schon wieder losgelassen
            if (s.quittung()) Thread.sleep(150);
            begrenzt = 0;
            short[] weg = new short[1600];                  // alles vor dem Startzeichen verwerfen
            while (mik.read(weg, 0, weg.length, AudioRecord.READ_NON_BLOCKING) == weg.length) { }
            s.begonnen();
            Gsm gsm = new Gsm();
            long start = System.nanoTime(), hoerbar = start;
            short[] pcm = new short[Gsm.PAKET_WERTE];
            while (frn.laeuft()) {
                int n = 0;
                while (n < pcm.length && sendeWunsch) {     // in kleinen Stuecken, damit Loslassen sofort wirkt
                    int k = mik.read(pcm, n, Math.min(320, pcm.length - n));
                    if (k <= 0) return Texte.t("Das Mikrofon liefert keinen Ton.");
                    for (int i = n; i < n + k; i++) if (pcm[i] != 0) {
                        hoerbar = System.nanoTime();
                        break;
                    }
                    n += k;
                }
                if (n == 0) break;
                Arrays.fill(pcm, n, pcm.length, (short) 0);
                begrenzt += verstaerke(pcm, verstaerkung);
                pegelTx = pegel(pcm);
                frn.sendeTon(gsm.kodiere(pcm));
                if (!sendeWunsch) break;
                if (System.nanoTime() - hoerbar > 3000000000L)
                    return Texte.t("Das Mikrofon liefert keinen Ton. Bitte die App einmal öffnen und noch mal versuchen.");
                if (System.nanoTime() - start > SENDEZEIT_MAX * 1000000000L)
                    return Texte.t("3 Minuten Sendezeit erreicht.");
            }
            return null;
        } finally {
            if (gefragt && frn.laeuft()) {
                try {
                    frn.sendenEnde();                       // zuerst den Kanal wieder freigeben
                } catch (java.io.IOException ignoriert) {
                    // Verbindung ist weg, der Server gibt dann selbst frei
                }
            }
            mik.release();
        }
    }

    // ------------------------------------------------------------ Mikrofon testen
    private volatile Thread test;

    void testAn(final Einst e) {
        if (test != null || sendetGerade) return;
        Thread t = new Thread(new Runnable() {
            public void run() {
                AudioRecord mik = null;
                try {
                    int klein = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
                    mik = new AudioRecord(MediaRecorder.AudioSource.MIC, RATE, AudioFormat.CHANNEL_IN_MONO,
                            AudioFormat.ENCODING_PCM_16BIT, Math.max(klein * 2, 16000));
                    mik.startRecording();
                    short[] p = new short[800];
                    while (test == Thread.currentThread() && !sendetGerade) {
                        if (mik.read(p, 0, p.length) <= 0) break;
                        verstaerke(p, e.zahl("mikro", 2));
                        pegelTx = pegel(p);
                    }
                } catch (RuntimeException f) {
                    // kein Mikrofon: der Balken bleibt leer
                } finally {
                    if (mik != null) mik.release();
                    if (!sendetGerade) pegelTx = -60;
                    if (test == Thread.currentThread()) test = null;
                }
            }
        }, "FRN-Mikrotest");
        test = t;
        t.start();
    }

    void testAus() {
        test = null;
    }

    // ------------------------------------------------------------ Hilfen
    /** Verstaerken; Spitzen weich begrenzen statt hart abschneiden (das knackt). */
    static int verstaerke(short[] p, float f) {
        if (f == 1) return 0;
        int laut = 0;
        double rest = 32767 - GRENZE;
        for (int i = 0; i < p.length; i++) {
            double x = p[i] * f, b = Math.abs(x);
            if (b > GRENZE) {
                x = Math.signum(x) * (GRENZE + rest * (1 - Math.exp(-(b - GRENZE) / rest)));
                laut++;
            }
            p[i] = (short) x;
        }
        return laut;
    }

    /** Spitzenpegel in dB (0 = Vollausschlag). */
    static float pegel(short[] p) {
        int m = 1;
        for (short w : p) m = Math.max(m, Math.abs((int) w));
        return (float) (20 * Math.log10(m / 32768.0));
    }

    /** Signalton aus Paaren (Hz, ms); Hz 0 = Pause. Wartet nicht auf das Ende. */
    static void signal(final float laut, final int... muster) {
        final int nr;
        synchronized (signale) {
            nr = ruhe;
        }
        new Thread(new Runnable() {
            public void run() {
                try {
                    int gesamt = 0;
                    for (int i = 1; i < muster.length; i += 2) gesamt += 16 * muster[i];
                    short[] a = new short[gesamt + 800];
                    int p = 0;
                    for (int i = 0; i < muster.length; i += 2) {
                        int n = 16 * muster[i + 1];
                        for (int k = 0; k < n; k++, p++) {
                            double h = Math.min(1, Math.min(k / 80.0, (n - k) / 80.0));    // weich ein/aus
                            a[p] = (short) (9000 * laut * h * Math.sin(2 * Math.PI * muster[i] * k / 16000));
                        }
                    }
                    AudioTrack t = new AudioTrack(
                            new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build(),
                            new AudioFormat.Builder().setSampleRate(16000).setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build(),
                            a.length * 2, AudioTrack.MODE_STATIC, AudioManager.AUDIO_SESSION_ID_GENERATE);
                    try {
                        t.write(a, 0, a.length);
                        synchronized (signale) {
                            if (nr != ruhe) return;         // inzwischen auf Grau geschaltet
                            signale.add(t);
                            begonnen++;
                        }
                        t.play();
                        Thread.sleep(a.length / 16 + 200);
                    } finally {
                        synchronized (signale) {
                            signale.remove(t);
                        }
                        t.release();
                    }
                } catch (Exception ignoriert) {
                    // ohne Signalton geht es auch
                }
            }
        }, "FRN-Signal").start();
    }
}
