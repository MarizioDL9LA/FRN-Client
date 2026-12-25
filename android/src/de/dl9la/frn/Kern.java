package de.dl9la.frn;

import android.Manifest;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.content.res.AssetFileDescriptor;
import android.media.MediaPlayer;
import android.os.Build;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;

import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.Date;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Das Herz der App: Verbindung, Ton, Teilnehmer, Chat. Unabhaengig von der Oberflaeche, damit
 * Funken auch bei dunklem Bildschirm weitergeht. Alle Felder gehoeren dem Haupt-Faden; Netzarbeit
 * laeuft im Faden "arbeit".
 */
final class Kern implements Frn.Hoerer {
    static final String STARTSERVER = "1a-funkfeuer.org";
    /** Raum ohne Passwort auf dem Startserver, wenn der die Anmeldung ablehnt. */
    static String zelleServer = STARTSERVER;
    static final String ZELLE = "Zelle";
    static final String VERSION = "0.1.29";
    static final int WECHSEL_PAUSE = 3000;          // Mindestpause zwischen Abmelden und neuem Anmelden
    static final int SM_SPERRE = 8, SM_STUMM = 9, SM_ADMIN = 6, SM_ZUGRIFF = 7;

    enum Zustand { AUS, VERBINDET, AN, WARTET }

    interface Beobachter {
        void geaendert();
        void schliessen();                          // die App wird beendet
        void hinweis(String titel, String text, int sekunden);   // 0 = bleibt stehen
        boolean drehknopf(int richtung);            // true = Oberflaeche hat es verbraucht
    }

    static final class Nachricht {
        final String zeit = uhr("HH:mm"), von, text;
        final int art;                               // 0 normal, 1 privat, 2 Hinweis

        Nachricht(String von, String text, int art) {
            this.von = von;
            this.text = text;
            this.art = art;
        }
    }

    private static Kern da;

    static Kern hole(Context c) {
        if (da == null) da = new Kern(c.getApplicationContext());
        return da;
    }

    final Context ctx;
    final Einst einst;
    final Tasten tasten;
    final Ton ton = new Ton();
    final Handler haupt = new Handler(Looper.getMainLooper());
    private final Handler arbeit;
    Beobachter beobachter;

    Zustand zustand = Zustand.AUS;
    String meldung;
    Ziel ziel;                                       // womit wir verbunden sind oder sein wollen
    volatile Frn frn;                                      // nur gesetzt, solange angemeldet
    List<Map<String, String>> teilnehmer = Collections.emptyList();
    List<String> raeume = new ArrayList<String>();
    final List<Nachricht> chat = new ArrayList<Nachricht>();
    final List<String> ereignisse = new ArrayList<String>();
    final Map<Integer, List<Map<String, String>>> listen = new HashMap<Integer, List<Map<String, String>>>();
    int ungelesen;
    String sprecher, sprecherOrt = "", sprecherId = "", zuletzt = "", raumInfo = "";
    boolean fragt, sendet;                           // Sprechtaste gedrueckt / Server hat freigegeben
    long txStart;
    Ziel gewaehlt;                                   // mit dem Drehknopf angepeilt, noch nicht verbunden

    private long letzterTon;
    private boolean gewarnt;
    private int angesagt = -1;
    private String hintergrundFehler;
    String beendet;                                  // Android hat die App abgeschossen: der Grund, bis er angezeigt ist
    boolean dauerGefragt;                            // seit dem Start schon nach dem Dauerbetrieb gefragt
    boolean frisch = true;                           // die App lief bis eben nicht
    private boolean ohneFenster;                     // Dienst aus dem Hintergrund gestartet, dann sperrt Android das Mikrofon

    private Kern(Context c) {
        ctx = c;
        einst = new Einst(c);
        Texte.waehle(c, einst.s("sprache"));
        meldung = Texte.t("Nicht verbunden");
        tasten = new Tasten(this);
        HandlerThread t = new HandlerThread("FRN-Arbeit");
        t.start();
        arbeit = new Handler(t.getLooper());
        Calendar k = Calendar.getInstance();
        if (k.get(Calendar.MINUTE) > 0) angesagt = k.get(Calendar.HOUR_OF_DAY);
        ton.luecken = new Ton.Luecken() {
            public void gemeldet(final int n) {
                haupt.post(new Runnable() {
                    public void run() {
                        ereignis(Texte.t("Lücken im Empfang (Internet): ") + n);
                    }
                });
            }
        };
        PowerManager pm = (PowerManager) ctx.getSystemService(Context.POWER_SERVICE);
        // Fenster-Schalter reichen nicht: gesendet wird auch aus dem Hintergrund und bei dunklem Bildschirm
        int an = PowerManager.SCREEN_BRIGHT_WAKE_LOCK | PowerManager.ACQUIRE_CAUSES_WAKEUP | PowerManager.ON_AFTER_RELEASE;
        licht = pm.newWakeLock(an, "FRN:Senden");
        licht.setReferenceCounted(false);
        lichtEmpfang = pm.newWakeLock(an, "FRN:Empfang");
        lichtEmpfang.setReferenceCounted(false);
        ctx.registerReceiver(new BroadcastReceiver() {
            @Override public void onReceive(Context x, Intent i) {
                bildschirmAus();
            }
        }, new IntentFilter(Intent.ACTION_SCREEN_OFF));
        ton.stumm(stumm());
        beendet = Wache.beendet(ctx, einst);
        if (beendet != null) ereignis(Texte.t("App wurde beendet: ") + beendet);
        absturzMerken();
        haupt.post(takt);
    }

    private void absturzMerken() {
        final Thread.UncaughtExceptionHandler vorher = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            @Override public void uncaughtException(Thread t, Throwable e) {
                String wo = "";
                for (StackTraceElement s : e.getStackTrace())
                    if (wo.isEmpty() && s.getClassName().startsWith("de.dl9la")) wo = s.getFileName() + ":" + s.getLineNumber();
                einst.sofort("absturz", e.getClass().getSimpleName() + " " + wo);
                if (vorher != null) vorher.uncaughtException(t, e);
            }
        });
    }

    /** Vom Wecker oder nach einem Neustart durch Android: Dienst und Verbindung wieder herstellen, falls sie weg sind. */
    void weiterlaufen() {
        if (zu() || einst.s("lief").isEmpty()) return;
        if (!getrennt()) {
            Wache.stelle(ctx, einst, true);
        } else if (einst.zugangKomplett()) {
            ohneFenster = beobachter == null;
            verbinde(einst.ziel());
        }
    }

    /** Das Fenster ist offen: Dienst noch einmal starten, dann gibt Android auch das Mikrofon wieder frei. */
    void fensterOffen() {
        if (ohneFenster && !getrennt()) dienst(true);
        ohneFenster = false;
    }

    static String uhr(String muster) {
        return new SimpleDateFormat(muster, Locale.GERMANY).format(new Date());
    }

    void neu() {
        if (beobachter != null) beobachter.geaendert();
    }

    void ereignis(String t) {
        ereignisse.add(0, uhr("HH:mm:ss") + "  " + t);
        if (ereignisse.size() > 300) ereignisse.remove(ereignisse.size() - 1);
    }

    private void chatHinweis(String t) {
        chatDazu(new Nachricht("", t, 2));
    }

    private void chatDazu(Nachricht n) {
        chat.add(n);
        if (chat.size() > 300) chat.remove(0);
    }

    /** Signalton zu einem Ereignis, wenn er eingeschaltet ist. Waehrend des Sendens nur die dafuer gedachten. */
    boolean signal(String art) {
        if (stumm() || !einst.an("toene") || "0".equals(einst.s("ton." + art))) return false;
        if (fragt && !art.equals("quittung") && !art.equals("sendezeit") && !art.equals("abgelehnt")) return false;
        spiele(art);
        return true;
    }

    /** Grau (QRT): kein Ton, nichts. Alles, was von selbst klingt, muss hier fragen. Nur das Probehoeren darf immer. */
    boolean stumm() {
        return status() == 2;
    }

    /** Eigene Datei toene/<art>.wav im App-Ordner, sonst der eingebaute Ton. */
    void spiele(String art) {
        File d = eigene("toene", art + ".wav");
        if (d == null || !spieleDatei(d)) Ton.signal(einst.zahl("ton_laut", 100) / 100f, Signale.muster(art));
    }

    private File eigene(String ordner, String name) {
        File o = ctx.getExternalFilesDir(ordner);
        File d = o == null ? null : new File(o, name);
        return d != null && d.isFile() ? d : null;
    }

    void mikroTest(boolean an) {
        if (an && ctx.checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED)
            ton.testAn(einst);
        else ton.testAus();
    }

    void spracheNeu() {
        if (zustand == Zustand.AUS) meldung = Texte.t("Nicht verbunden");
        else if (zustand == Zustand.AN) meldung = Texte.t("Verbunden");
        neu();
    }

    // ============================================================ Verbinden und Wechseln
    boolean verbunden() {
        return zustand == Zustand.AN;
    }

    boolean getrennt() {
        return zustand == Zustand.AUS;
    }

    /** Waehrend An- und Abmelden und beim Senden ist Wechseln gesperrt (wie im PC-Client). */
    boolean wechselGesperrt() {
        return fragt || zustand == Zustand.VERBINDET;
    }

    void verbinde(Ziel z) {
        if (wechselGesperrt()) return;
        gewaehlt = null;
        if (verbunden() && z.equals(ziel)) return;
        einst.setze("server", z.server);
        einst.setze("port", String.valueOf(z.port));
        einst.setze("raum", z.raum);
        if (ziel == null || !z.gleicherServer(ziel)) raeume = gemerkteRaeume(z);
        ziel = z;
        zelleGrund = null;
        versuch = 0;
        leereRaum();
        zustand = Zustand.VERBINDET;
        meldung = frn != null ? Texte.t("Melde ab, bitte kurz warten …") : Texte.t("Verbinde …");
        dienst(true);
        anmelden(z, ++auftrag);
        neu();
    }

    /**
     * "App beenden": trennen, Fenster zu und Ruhe, bis man die App wieder oeffnet. Die Bedienungshilfe haelt den Prozess
     * weiter am Leben, deshalb wird es gemerkt: Tasten, Drehknopf, Wecker und Neustarts duerfen nichts mehr ausloesen.
     */
    void beende() {
        einst.sofort("zu", "1");
        trenne();
        if (beobachter != null) beobachter.schliessen();
    }

    /** Zeitpunkt, zu dem das Fenster wirklich zuging. */
    void beendetUm() {
        einst.sofort("zu_um", String.valueOf(SystemClock.elapsedRealtime()));
    }

    private long seitBeenden() {
        try {
            return SystemClock.elapsedRealtime() - Long.parseLong(einst.s("zu_um"));
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    private int abgeprallt;

    /**
     * Geht das Fenster gleich nach dem Beenden wieder auf? So schnell tippt niemand das Symbol wieder an. Kommt es danach
     * nochmal, gilt die Frist neu, aber hoechstens dreimal, damit man selbst immer wieder hineinkommt.
     */
    boolean ebenBeendet() {
        long s = seitBeenden();
        if (s < 0 || s >= 2500 || abgeprallt >= 3) {
            abgeprallt = 0;
            return false;
        }
        abgeprallt++;
        return true;
    }

    /** Die letzten zehn Male, die das Fenster aufging, und durch wen. */
    void merkeStart(String wer, boolean abgewiesen) {
        long s = seitBeenden();
        String wie = !zu() ? "" : s < 0 ? Texte.t("nach dem Beenden") : Texte.t("Sekunden nach dem Beenden: ") + s / 1000 + "," + s % 1000 / 100;
        List<String> l = einst.zeilen("starts");
        l.add(0, uhr("dd.MM. HH:mm:ss") + "|" + wer + "|" + wie + (abgewiesen ? Texte.t(", gleich wieder geschlossen") : ""));
        while (l.size() > 10) l.remove(l.size() - 1);
        einst.zeilenSetzen("starts", l);
        ereignis(Texte.t("App geöffnet von ") + wer);
    }

    boolean zu() {
        return einst.an("zu");
    }

    void trenne() {
        if (zustand == Zustand.AUS) return;
        auftrag++;
        ton.sendenAus();
        zustand = Zustand.AUS;
        Wache.stelle(ctx, einst, false);
        meldung = Texte.t("Nicht verbunden");
        gewaehlt = null;
        if (frn != null) {
            ereignis(Texte.t("Getrennt von ") + ziel.server + ", " + ziel.raum);
            signal("getrennt");
        }
        leereRaum();
        final Frn alt = frn;
        frn = null;
        arbeit.post(new Runnable() {
            public void run() {
                abmelden(alt);
                haupt.post(new Runnable() {
                    public void run() {
                        if (zustand == Zustand.AUS) dienst(false);
                    }
                });
            }
        });
        neu();
    }

    private void leereRaum() {
        teilnehmer = Collections.emptyList();
        listen.clear();
        sprecher = null;
        lichtEmpfang.release();
        zuletzt = "";
        raumInfo = "";
        bekannt = null;
        ton.leeren();
    }

    private List<String> gemerkteRaeume(Ziel z) {
        List<String> l = new ArrayList<String>();
        for (String r : einst.s("raeume@" + z.server.toLowerCase(Locale.ROOT) + ":" + z.port).split("\n"))
            if (!r.isEmpty()) l.add(r);
        return l;
    }

    private volatile int auftrag;                    // zaehlt Wuensche; nur der letzte gilt
    private int versuch;
    private long getrenntUm = -WECHSEL_PAUSE;        // nur im Arbeits-Faden

    private void abmelden(Frn alt) {                 // Arbeits-Faden
        if (alt == null) return;
        alt.trennen();                               // wartet, bis der Server uns abgemeldet hat
        getrenntUm = SystemClock.elapsedRealtime();
    }

    private void anmelden(final Ziel z, final int nr) {
        final Frn alt = frn;
        frn = null;
        arbeit.post(new Runnable() {
            public void run() {
                abmelden(alt);
                while (nr == auftrag && SystemClock.elapsedRealtime() < getrenntUm + WECHSEL_PAUSE) {
                    try {
                        Thread.sleep(50);
                    } catch (InterruptedException e) {
                        return;
                    }
                }
                if (nr != auftrag) return;
                final Frn f = new Frn(z, Kern.this);
                kommend = f;
                String fehler = null;
                boolean endgueltig = false, zelle = false;
                try {
                    f.verbinden(einst);
                } catch (Frn.AnmeldeFehler e) {
                    fehler = e.getMessage();
                    endgueltig = true;
                    zelle = !e.gesperrt && z.server.equalsIgnoreCase(zelleServer) && !z.raum.equals(ZELLE);
                } catch (IOException e) {
                    fehler = e instanceof java.net.UnknownHostException ? Texte.t("Server nicht gefunden (Internet da?)")
                            : e instanceof java.net.SocketTimeoutException ? Texte.t("Server antwortet nicht") : e.getMessage();
                }
                if (nr != auftrag) {                 // inzwischen getrennt oder anderes Ziel
                    abmelden(f);
                    return;
                }
                if (fehler != null) getrenntUm = SystemClock.elapsedRealtime();
                final String fehl = fehler;
                final boolean ende = endgueltig, ausweichen = zelle;
                haupt.post(new Runnable() {
                    public void run() {
                        if (nr != auftrag) {
                            nachtraeglichAbmelden(f);
                        } else if (fehl == null) {
                            angemeldet(f);
                        } else if (ausweichen) {
                            inDieZelle(fehl);
                        } else {
                            fehlgeschlagen(fehl, ende);
                        }
                    }
                });
            }
        });
    }

    private volatile Frn kommend;
    private Frn fruehVon;                            // Listen, die vor angemeldet() ankamen
    private final List<Runnable> frueh = new ArrayList<Runnable>();

    private void nachtraeglichAbmelden(final Frn f) {
        arbeit.post(new Runnable() {
            public void run() {
                abmelden(f);
            }
        });
    }

    private void angemeldet(Frn f) {
        if (!f.laeuft()) {
            fehlgeschlagen(Texte.t("Verbindung gleich wieder beendet"), false);
            return;
        }
        frn = f;
        versuch = 0;
        zustand = Zustand.AN;
        meldung = Texte.t("Verbunden");
        if (zelleGrund != null) hinweis(Texte.t("Anmeldung abgelehnt"), zelleGrund + "\n\n" + Texte.t("Du bist jetzt im Raum „Zelle“, der geht "
                + "ohne Passwort. Prüfe deine Zugangsdaten und verbinde dich dann neu."));
        else if (!ziel.raum.equals(ZELLE)) einst.merkeZuletzt(ziel);
        zelleGrund = null;
        ereignis(Texte.t("Verbunden mit ") + ziel.server + ", " + ziel.raum);
        chatHinweis(Texte.t("Verbunden, Raum ") + ziel.raum);
        signal("verbunden");
        int s = status();
        if (s != 0) statusSenden(s);
        if (fruehVon == f) for (Runnable r : new ArrayList<Runnable>(frueh)) r.run();
        frueh.clear();
        fruehVon = null;
        neu();
    }

    private String zelleGrund;                       // warum wir im Ausweichraum sind, bis es angezeigt ist

    /** Genau ein Versuch. Der eingestellte Raum bleibt gemerkt, das naechste Verbinden geht wieder dorthin. */
    private void inDieZelle(String fehler) {
        ereignis(Texte.t("Keine Verbindung: ") + fehler);
        zelleGrund = fehler;
        ziel = new Ziel(ziel.server, ziel.port, ZELLE);
        meldung = Texte.t("Verbinde …");
        anmelden(ziel, ++auftrag);
        neu();
    }

    private void fehlgeschlagen(String fehler, boolean endgueltig) {
        frn = null;
        if (fehler == null) fehler = Texte.t("Keine Verbindung");
        ereignis(Texte.t("Keine Verbindung: ") + fehler);
        if (endgueltig) {
            auftrag++;
            zustand = Zustand.AUS;
            meldung = fehler;
            signal("fehler");
            dienst(false);
            zelleGrund = null;
            hinweis(Texte.t("Anmeldung nicht möglich"), fehler);
        } else {
            if (versuch == 0) signal("keine_verbindung");
            spaeterNeu(fehler);
        }
        neu();
    }

    private void spaeterNeu(String grund) {
        if (!einst.an("neu_verbinden")) {
            auftrag++;
            zustand = Zustand.AUS;
            meldung = grund;
            dienst(false);
            return;
        }
        final int warte = new int[]{5, 5, 10, 20, 30, 60}[Math.min(versuch++, 5)];
        zustand = Zustand.WARTET;
        meldung = grund + Texte.t(" – neuer Versuch in ") + warte + " s";
        final int nr = ++auftrag;
        haupt.postDelayed(new Runnable() {
            public void run() {
                if (nr != auftrag || zustand != Zustand.WARTET) return;
                zustand = Zustand.VERBINDET;
                meldung = Texte.t("Verbinde neu …");
                anmelden(ziel, ++auftrag);
                neu();
            }
        }, warte * 1000L);
    }

    private final Runnable dienstAus = new Runnable() {
        public void run() {
            if (zustand == Zustand.AUS) ctx.stopService(new Intent(ctx, Dienst.class));
        }
    };

    private void dienst(boolean an) {
        Wache.stelle(ctx, einst, an);
        Intent i = new Intent(ctx, Dienst.class);
        try {
            if (!an) haupt.postDelayed(dienstAus, 1500);    // nie stoppen, bevor er ganz gestartet ist
            else if (Build.VERSION.SDK_INT >= 26) ctx.startForegroundService(i);
            else ctx.startService(i);
        } catch (RuntimeException e) {               // Android verbietet den Start aus dem Hintergrund
            ereignis(Texte.t("Dauerbetrieb nicht gestartet: ") + e.getClass().getSimpleName());
        }
    }

    void hinweis(String titel, String text) {
        if (beobachter != null) beobachter.hinweis(titel, text, 0);
        else hintergrundFehler = titel + "\n" + text;
    }

    String hintergrundFehlerAbholen() {
        String t = hintergrundFehler;
        hintergrundFehler = null;
        return t;
    }

    // ============================================================ Meldungen aus dem Netz
    /** Im Haupt-Faden ausfuehren, aber nur wenn die Verbindung noch die aktuelle ist. */
    private void wenn(final Frn f, final Runnable r) {
        haupt.post(new Runnable() {
            public void run() {
                if (f == frn) {
                    r.run();
                } else if (f == kommend && zustand == Zustand.VERBINDET) {
                    if (fruehVon != f) frueh.clear();       // angemeldet() ist noch nicht gelaufen: aufheben
                    fruehVon = f;
                    frueh.add(r);
                }
            }
        });
    }

    private Map<String, String> bekannt;             // ID -> Name, fuer "kommt" und "geht"

    @Override public void teilnehmer(Frn f, final List<Map<String, String>> l) {
        wenn(f, new Runnable() {
            public void run() {
                Map<String, String> jetzt = new HashMap<String, String>();
                for (Map<String, String> t : l) jetzt.put(feld(t, "ID"), feld(t, "ON"));
                if (bekannt != null) {
                    for (Map.Entry<String, String> e : jetzt.entrySet())
                        if (!bekannt.containsKey(e.getKey())) ereignis(Texte.t("Kommt: ") + e.getValue());
                    for (Map.Entry<String, String> e : bekannt.entrySet())
                        if (!jetzt.containsKey(e.getKey())) ereignis(Texte.t("Geht: ") + e.getValue());
                } else if (l.size() <= 1) {
                    signal("leerer_raum");
                }
                bekannt = jetzt;
                teilnehmer = l;
                neu();
            }
        });
    }

    @Override public void raeume(final Frn f, final List<String> l) {
        wenn(f, new Runnable() {
            public void run() {
                raeume = l;
                StringBuilder b = new StringBuilder();
                for (String r : l) b.append(r).append('\n');
                einst.setze("raeume@" + f.ziel.server.toLowerCase(Locale.ROOT) + ":" + f.ziel.port, b.toString());
                neu();
            }
        });
    }

    @Override public void chat(final Frn f, final String vonId, final String text, final boolean privat) {
        wenn(f, new Runnable() {
            public void run() {
                String name = vonId;
                for (Map<String, String> t : teilnehmer) if (vonId.equals(t.get("ID"))) name = feld(t, "ON");
                chatDazu(new Nachricht(name, text, privat ? 1 : 0));
                if (!vonId.equals(f.eigeneId)) {
                    ungelesen++;
                    signal("chat");
                }
                neu();
            }
        });
    }

    @Override public void ton(Frn f, final int nr, byte[] gsm) {
        if (!stumm() && f == frn) ton.empfange(gsm);    // gleich hier, unabhaengig von der Oberflaeche
        wenn(f, new Runnable() {
            public void run() {
                letzterTon = SystemClock.elapsedRealtime();
                if (sprecher != null) return;
                Map<String, String> t = nr >= 1 && nr <= teilnehmer.size() ? teilnehmer.get(nr - 1) : null;
                sprecher = t == null ? Texte.t("Teilnehmer ") + nr : feld(t, "ON");
                sprecherOrt = t == null ? "" : feld(t, "CT");
                sprecherId = t == null ? "" : feld(t, "ID");
                if (einst.an("licht_empfang")) lichtEmpfang.acquire(10 * 60000L);
                neu();
            }
        });
    }

    @Override public void liste(Frn f, final int kenn, final List<String> zeilen) {
        wenn(f, new Runnable() {
            public void run() {
                if (kenn == 11) {                    // Info-Nachricht des Raums
                    StringBuilder b = new StringBuilder();
                    for (String z : zeilen) b.append(z.trim()).append(' ');
                    String neu = b.toString().trim();
                    String merke = ziel + "|" + neu;           // nach einem Verbindungsabriss nicht noch einmal zeigen
                    if (!neu.isEmpty() && !merke.equals(gezeigteInfo)) {
                        chatHinweis(Texte.t("Info vom Raum: ") + neu);
                        if (beobachter != null) beobachter.hinweis(Texte.t("Info vom Raum ") + ziel.raum, neu, 8);
                    }
                    gezeigteInfo = merke;
                    raumInfo = neu;
                } else if (kenn == 10) {
                    nurListe = zeilen.size() > 0 && zeilen.get(0).trim().equals("1");
                    nurErlaubte = zeilen.size() > 1 && zeilen.get(1).trim().equals("1");
                } else {
                    List<Map<String, String>> l = new ArrayList<Map<String, String>>();
                    for (String z : zeilen) l.add(Frn.felder(z));
                    vergleiche(kenn, listen.get(kenn), l);
                    listen.put(kenn, l);
                }
                neu();
            }
        });
    }

    private String gezeigteInfo = "";
    boolean nurListe, nurErlaubte;                   // Schalter der Zugriffsliste
    private final Map<String, Long> eigeneAktion = new HashMap<String, Long>();

    /** Was andere Admins geaendert haben, kommt ins Protokoll; eigenes steht dort schon. */
    private void vergleiche(int kenn, List<Map<String, String>> alt, List<Map<String, String>> neu) {
        if (alt == null || kenn != SM_ADMIN && kenn != SM_SPERRE && kenn != SM_STUMM) return;
        String an = kenn == SM_ADMIN ? Texte.t("zum Admin gemacht") : kenn == SM_SPERRE ? Texte.t("gesperrt") : Texte.t("stummgeschaltet");
        String aus = kenn == SM_ADMIN ? Texte.t("Adminrechte entzogen") : kenn == SM_SPERRE ? Texte.t("entsperrt") : Texte.t("Stummschaltung aufgehoben");
        for (Map<String, String> t : neu)
            if (!enthaelt(alt, t)) melde(t, an + (feld(t, "AI").isEmpty() ? "" : " (" + feld(t, "AI") + ")"));
        for (Map<String, String> t : alt) if (!enthaelt(neu, t)) melde(t, aus);
    }

    private void melde(Map<String, String> t, String was) {
        Long um = eigeneAktion.get(feld(t, "ID"));
        if (um == null || SystemClock.elapsedRealtime() - um > 5000) ereignis(feld(t, "ON") + ": " + was);
    }

    private static boolean enthaelt(List<Map<String, String>> l, Map<String, String> t) {
        for (Map<String, String> x : l) if (feld(x, "ID").equals(feld(t, "ID"))) return true;
        return false;
    }

    @Override public void getrennt(Frn f, final String grund) {
        wenn(f, new Runnable() {
            public void run() {
                ereignis(Texte.t("Verbindung verloren: ") + grund);
                chatHinweis(Texte.t("Verbindung getrennt: ") + grund);
                final Frn alt = frn;
                frn = null;
                nachtraeglichAbmelden(alt);
                leereRaum();
                signal("keine_verbindung");
                spaeterNeu(Texte.t("Verbindung verloren"));
                neu();
            }
        });
    }

    // ============================================================ Teilnehmer
    static String feld(Map<String, String> t, String k) {
        String w = t.get(k);
        return w == null ? "" : w;
    }

    /** 0 QRV, 1 QRL, 2 QRT, 3 gesperrt (Server zaehlt bei "darf nur hoeren" 5 dazu). */
    static int statusVon(Map<String, String> t) {
        try {
            int s = Integer.parseInt(feld(t, "S"));
            return s >= 5 && s <= 7 ? s - 5 : s;
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    static boolean stumm(Map<String, String> t) {
        return "1".equals(t.get("M"));
    }

    static boolean darfNicht(Map<String, String> t) {
        String s = feld(t, "S");
        return stumm(t) || s.equals("3") || s.equals("5") || s.equals("6") || s.equals("7");
    }

    /** 0 PC, 1 Gateway, 2 Crosslink, 3 Parrot */
    static int art(Map<String, String> t) {
        String b = feld(t, "BC").trim().toLowerCase(Locale.ROOT);
        if (b.startsWith("pc only")) return 0;
        if (b.startsWith("crosslink")) return 2;
        if (b.startsWith("parrot") || feld(t, "ON").toLowerCase(Locale.ROOT).contains("parrot")) return 3;
        return 1;
    }

    boolean ich(Map<String, String> t) {
        return frn != null && !frn.eigeneId.isEmpty() && frn.eigeneId.equals(t.get("ID"));
    }

    // ============================================================ Befehle, die ins Netz gehen
    private interface Befehl {
        void aus(Frn f) throws IOException;
    }

    private boolean schicke(final Befehl b) {
        final Frn f = frn;
        if (f == null) return false;
        arbeit.post(new Runnable() {
            public void run() {
                try {
                    b.aus(f);
                } catch (IOException ignoriert) {
                    // Verbindungsverlust meldet der Empfangs-Faden
                }
            }
        });
        return true;
    }

    boolean chatSenden(final String text, final String anId, String anName) {
        if (text.trim().isEmpty()) return false;
        boolean ok = schicke(new Befehl() {
            public void aus(Frn f) throws IOException {
                f.chat(text.trim(), anId);
            }
        });
        if (!ok) chatHinweis(Texte.t("Nicht verbunden, Nachricht nicht gesendet."));
        else if (!anId.isEmpty()) chatDazu(new Nachricht(Texte.t("an ") + anName, text.trim(), 1));
        neu();
        return ok;
    }

    void verwalte(final String befehl, final String id, String name, String was, final String kommentar) {
        eigeneAktion.put(id, SystemClock.elapsedRealtime());
        if (schicke(new Befehl() {
            public void aus(Frn f) throws IOException {
                f.verwalten(befehl, id, kommentar);
            }
        })) ereignis(name + ": " + was);
        neu();
    }

    void zugriff(final String befehl, final String mail, String was) {
        if (schicke(new Befehl() {
            public void aus(Frn f) throws IOException {
                f.zugriff(befehl, mail);
            }
        })) ereignis(mail + ": " + was);
        neu();
    }

    void zugriffSchalter(final String befehl, final boolean an, String was) {
        if (!schicke(new Befehl() {
            public void aus(Frn f) throws IOException {
                f.zugriffSchalter(befehl, an);
            }
        })) return;
        if (befehl.equals("ENA")) nurListe = an;
        else nurErlaubte = an;
        ereignis(was + ": " + (an ? Texte.t("ein") : Texte.t("aus")));
        neu();
    }

    void infoSetzen(final String text) {
        if (!schicke(new Befehl() {
            public void aus(Frn f) throws IOException {
                f.infoNachricht(text);
            }
        })) return;
        raumInfo = Frn.sauber(text);
        gezeigteInfo = ziel + "|" + raumInfo;        // die eigene Nachricht nicht als Hinweis zurueckbekommen
        ereignis(Texte.t("Info-Nachricht gesetzt: ") + (raumInfo.isEmpty() ? Texte.t("(leer)") : raumInfo));
        neu();
    }

    int status() {
        return einst.zahl("status", 0);
    }

    void setzeStatus(int s) {
        einst.setze("status", String.valueOf(s));
        if (s != 0) ton.sendenAus();
        ton.stumm(s == 2);
        if (s == 2) spielerAus();
        statusSenden(s);
        neu();
    }

    private void statusSenden(final int s) {
        schicke(new Befehl() {
            public void aus(Frn f) throws IOException {
                f.status(s);
            }
        });
    }

    // ============================================================ Sprechtaste
    private boolean gedrueckt;

    boolean gedrueckt() {
        return gedrueckt;
    }

    boolean bildschirmAn() {
        return ((PowerManager) ctx.getSystemService(Context.POWER_SERVICE)).isInteractive();
    }

    private final PowerManager.WakeLock licht;       // beim Senden: Bildschirm geht an und bleibt an
    private final PowerManager.WakeLock lichtEmpfang;  // auf Wunsch auch, solange jemand spricht

    /**
     * Bei dunklem Bildschirm gibt Android das Loslassen einer Taste nicht mehr weiter. Wer dann noch "haelt"
     * (z. B. Ein/Aus-Taste beim Sprechen), bliebe sonst auf Sendung. Rundrufe des Geraets kommen weiter an.
     */
    private void bildschirmAus() {
        if (!gedrueckt || einst.an("einrasten") || einst.s("taste_ptt").startsWith("b") || tasten.zweiterWeg())
            return;
        if (bildschirmAn()) return;   // schon wieder an
        if (fragt) ereignis(Texte.t("Senden beendet, Bildschirm ist ausgegangen."));
        ptt(false);
    }

    void ptt(boolean runter) {
        if (runter == gedrueckt || runter && zu()) return;   // Tastenwiederholung
        gedrueckt = runter;
        if (einst.an("einrasten")) {
            if (!runter) return;
            if (fragt) ton.sendenAus();
            else sendenEin();
        } else if (runter) {
            sendenEin();
        } else {
            ton.sendenAus();
        }
    }

    private void sendenEin() {
        String nein = null;
        if (!verbunden()) nein = Texte.t("Zum Sprechen erst verbinden");
        else if (status() != 0) nein = Texte.t("Senden geht nur im Status QRV");
        else if (ctx.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
            nein = Texte.t("Mikrofon ist nicht erlaubt");
        if (nein != null) {
            meldeKurz(nein);
            signal("abgelehnt");
            return;
        }
        if (fragt) return;                           // voriger Durchgang endet gerade noch
        fragt = true;
        licht.acquire((Ton.SENDEZEIT_MAX + 20) * 1000L);
        gewarnt = false;
        sprecher = null;
        lichtEmpfang.release();
        ton.sendenEin(frn, einst.zahl("mikro", 2), new Ton.Sendung() {
            public boolean quittung() {
                return signal("quittung");
            }

            public void begonnen() {
                haupt.post(new Runnable() {
                    public void run() {
                        if (!fragt) return;
                        sendet = true;
                        txStart = SystemClock.elapsedRealtime();
                        neu();
                    }
                });
            }

            public void fertig(final String fehler) {
                haupt.post(new Runnable() {
                    public void run() {
                        fragt = sendet = false;
                        licht.release();
                        if (ton.begrenzt > 400)
                            ereignis(Texte.t("Mikrofon war beim Senden zu laut. Verstärkung etwas zurücknehmen."));
                        ton.begrenzt = 0;
                        if (fehler != null) {
                            meldeKurz(fehler);
                            chatHinweis(fehler);
                            ereignis(fehler);
                            signal("abgelehnt");
                        }
                        neu();
                    }
                });
            }
        });
        neu();
    }

    int restSekunden() {
        return Math.max(0, Ton.SENDEZEIT_MAX - (int) ((SystemClock.elapsedRealtime() - txStart) / 1000));
    }

    String kurz = "";                                // kurze Meldung in der Anzeige
    private long kurzBis;

    void meldeKurz(String t) {
        kurz = t;
        kurzBis = SystemClock.elapsedRealtime() + 4000;
        neu();
    }

    // ============================================================ Drehknopf: Kanal wechseln
    /** Eine Runde: erst die belegten Speicherplaetze, dann die uebrigen Raeume des Servers. Verbunden wird nach 1,5 s Ruhe. */
    void drehe(int richtung) {
        if (zu() || beobachter != null && beobachter.drehknopf(richtung)) return;
        if (wechselGesperrt()) return;
        Ziel hier = ziel != null ? ziel : einst.ziel(), jetzt = gewaehlt != null ? gewaehlt : hier;
        LinkedHashSet<Ziel> runde = new LinkedHashSet<Ziel>(einst.belegtePlaetze());
        for (String r : raeume) runde.add(new Ziel(hier.server, hier.port, r));
        List<Ziel> l = new ArrayList<Ziel>(runde);
        if (l.isEmpty()) return;
        int i = l.indexOf(jetzt);
        gewaehlt = l.get(i < 0 ? 0 : (i + richtung + l.size()) % l.size());
        haupt.removeCallbacks(umschalten);
        haupt.postDelayed(umschalten, 1500);
        if (!stumm() && einst.an("toene")) Ton.signal(einst.zahl("ton_laut", 100) / 100f, 1200, 20);
        neu();
    }

    private final Runnable umschalten = new Runnable() {
        public void run() {
            Ziel z = gewaehlt;
            gewaehlt = null;
            if (z != null) verbinde(z);
            neu();
        }
    };

    // ============================================================ Takt
    private final Runnable takt = new Runnable() {
        public void run() {
            long jetzt = SystemClock.elapsedRealtime();
            if (sprecher != null && jetzt - letzterTon > 1200) {
                zuletzt = uhr("HH:mm") + "  " + sprecher;
                sprecher = null;
                lichtEmpfang.release();
                signal("roger");
                neu();
            }
            if (!kurz.isEmpty() && jetzt > kurzBis) {
                kurz = "";
                neu();
            }
            if (sendet && !gewarnt && restSekunden() <= 10) {
                gewarnt = true;
                signal("sendezeit");
            }
            stundenansage();
            haupt.postDelayed(this, 200);
        }
    };

    private void stundenansage() {
        Calendar k = Calendar.getInstance();
        int stunde = k.get(Calendar.HOUR_OF_DAY);
        if (stunde == angesagt || k.get(Calendar.MINUTE) > 3 || fragt) return;
        angesagt = stunde;
        if (einst.an("stundenansage") && !stumm() && (verbunden() || beobachter != null)) ansage(stunde);
    }

    /** Eigene Aufnahme aus dem App-Ordner (ansagen, ansagen/en, ansagen/es), sonst die mitgelieferte. */
    void ansage(int stunde) {
        String unter = Texte.sprache().equals("de") ? "" : "/" + Texte.sprache();
        String name = String.format(Locale.ROOT, "stunde_%02d.wav", stunde);
        File e = eigene("ansagen" + unter, name);
        if (e != null && spieleDatei(e)) return;
        final MediaPlayer m = new MediaPlayer();
        try {
            AssetFileDescriptor d = ctx.getAssets().openFd("ansagen" + unter + "/" + name);
            try {
                m.setDataSource(d.getFileDescriptor(), d.getStartOffset(), d.getLength());
            } finally {
                d.close();
            }
            abspielen(m);
        } catch (Exception x) {
            m.release();
            ereignis(Texte.t("Stundenansage nicht abspielbar"));
        }
    }

    private final java.util.Set<MediaPlayer> spieler = new java.util.HashSet<MediaPlayer>();   // was gerade klingt

    /** Laufende Ansagen und eigene Toene sofort abbrechen. */
    private void spielerAus() {
        synchronized (spieler) {
            for (MediaPlayer m : spieler) m.release();
            spieler.clear();
        }
    }

    private void abspielen(MediaPlayer m) throws IOException {
        m.setOnCompletionListener(new MediaPlayer.OnCompletionListener() {
            public void onCompletion(MediaPlayer x) {
                synchronized (spieler) {
                    spieler.remove(x);
                }
                x.release();
            }
        });
        m.prepare();
        synchronized (spieler) {
            m.start();
            spieler.add(m);
        }
    }

    private boolean spieleDatei(File d) {
        MediaPlayer m = new MediaPlayer();
        try {
            m.setDataSource(d.getPath());
            abspielen(m);
            return true;
        } catch (Exception x) {
            m.release();
            ereignis(Texte.t("Datei nicht abspielbar: ") + d.getName());
            return false;
        }
    }
}
