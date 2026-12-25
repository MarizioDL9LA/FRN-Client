package de.dl9la.frn;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.SystemClock;
import android.view.KeyEvent;

import java.util.LinkedList;
import java.util.Locale;

/**
 * Frei belegbare Geraetetasten: Sprechtaste und Kanalwahl. Kennungen:
 *   k123 = Tastencode, s456 = Scancode (Taste ohne Tastencode), b... = Rundruf des Geraets,
 *   b...#123 = Rundruf, der jede Taste meldet, hier mit Tastencode 123
 * Manche PoC-Geraete melden die Sprechtaste nicht als Taste, sondern als Rundruf (Broadcast).
 * Auf einen Rundruf reagiert die App nur, wenn er vorher angelernt wurde oder zusammen mit der angelernten
 * Sprechtaste ankam ("zweiter Weg"). Der ist wichtig: Tasten reicht Android bei dunklem Bildschirm an keine App
 * weiter, auch nicht an Bedienungshilfen, Rundrufe schon.
 */
final class Tasten {
    /** Verbreitete Rundrufe von PoC-Geraeten; gehoert wird darauf nur beim Anlernen und beim Suchen. */
    private static final String[] RUNDRUFE = {
            "android.intent.action.PTT.down", "android.intent.action.PTT.up",
            "android.intent.action.PTT_DOWN", "android.intent.action.PTT_UP",
            "android.intent.action.PTT_KEY_DOWN", "android.intent.action.PTT_KEY_UP",
            "android.intent.action.ACTION_PTT_BUTTON_DOWN", "android.intent.action.ACTION_PTT_BUTTON_UP",
            "android.intent.action.PTT_BUTTON", "com.kodiak.intent.action.PTT_BUTTON",
            "com.android.action.PTT_DOWN", "com.android.action.PTT_UP",
            "com.hytera.action.PTT_DOWN", "com.hytera.action.PTT_UP",
            "com.hytera.intent.action.PTT_DOWN", "com.hytera.intent.action.PTT_UP",
            "com.hytera.ptt.down", "com.hytera.ptt.up",
            "com.zello.ptt.down", "com.zello.ptt.up",
            Tasten.JEDE_TASTE};

    /** So meldet das Hytera P50 seine Tasten, auch bei dunklem Bildschirm: Werte action (0/1) und keycode. */
    private static final String JEDE_TASTE = "com.meigsmart.meigkeyaccessibility.onkeyevent";
    /** Die Sprechtaste des P50 ist als Taste F2 (132), im Rundruf aber 142. */
    private static final String P50_TASTE = "k" + KeyEvent.KEYCODE_F2;
    private static final String P50_RUF = "b" + JEDE_TASTE + "#" + KeyEvent.KEYCODE_F12;

    /** Ein angekommenes Signal, fuer die Seite "Tasten pruefen" und die Suche nach dem zweiten Weg. */
    static final class Signal {
        final String kennung, uhr = Kern.uhr("HH:mm:ss");
        final boolean runter, dunkel;
        final long zeit = SystemClock.elapsedRealtime();

        Signal(String kennung, boolean runter, boolean dunkel) {
            this.kennung = kennung;
            this.runter = runter;
            this.dunkel = dunkel;
        }
    }

    interface Lerner {
        void taste(String kennung, boolean runter);
    }

    private final Kern kern;
    private BroadcastReceiver empfaenger;
    Lerner lerner;
    final LinkedList<Signal> signale = new LinkedList<Signal>();   // neueste zuerst
    private String letzteQuelle = "";
    private long letztesHoch = -1000;

    Tasten(Kern kern) {
        this.kern = kern;
        rundrufeAnmelden();
    }

    static String kennung(KeyEvent e) {
        return e.getKeyCode() != KeyEvent.KEYCODE_UNKNOWN ? "k" + e.getKeyCode() : "s" + e.getScanCode();
    }

    static String name(String kennung) {
        if (kennung.isEmpty()) return Texte.t("nicht belegt");
        String w = kennung.substring(1);
        if (kennung.charAt(0) == 'b') return w.substring(w.lastIndexOf('.', w.length() - 6) + 1);
        if (kennung.charAt(0) == 's') return Texte.t("Taste Nr. ") + w;
        String n = KeyEvent.keyCodeToString(Integer.parseInt(w)).replace("KEYCODE_", "");
        return n.equals(w) ? Texte.t("Taste ") + w : n + " (" + w + ")";
    }

    /** Tasten, mit denen man die App bedient; die duerfen nicht zur Sprechtaste werden. */
    static boolean bedienung(int code) {
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_UP: case KeyEvent.KEYCODE_DPAD_DOWN: case KeyEvent.KEYCODE_DPAD_LEFT:
            case KeyEvent.KEYCODE_DPAD_RIGHT: case KeyEvent.KEYCODE_DPAD_CENTER: case KeyEvent.KEYCODE_ENTER:
            case KeyEvent.KEYCODE_NUMPAD_ENTER: case KeyEvent.KEYCODE_BACK: case KeyEvent.KEYCODE_MENU:
            case KeyEvent.KEYCODE_SOFT_LEFT: case KeyEvent.KEYCODE_SOFT_RIGHT: case KeyEvent.KEYCODE_HOME: case KeyEvent.KEYCODE_POWER: case KeyEvent.KEYCODE_APP_SWITCH:
                return true;
            default:
                return false;
        }
    }

    /** true = Taste gehoert uns und ist erledigt. */
    boolean taste(KeyEvent e) {
        boolean runter = e.getAction() == KeyEvent.ACTION_DOWN;
        if (e.getRepeatCount() == 0 && !bedienung(e.getKeyCode())) merke(kennung(e), runter);
        if (lerner != null) {
            if (bedienung(e.getKeyCode())) return false;
            if (e.getRepeatCount() == 0) lerner.taste(kennung(e), runter);
            return true;
        }
        return melde(kennung(e), runter, e.getRepeatCount() > 0);
    }

    private boolean melde(String k, boolean runter, boolean wiederholung) {
        Einst e = kern.einst;
        if (kern.zu()) return false;                 // App beendet: die Tasten gehoeren wieder dem Geraet
        if (k.equals(e.s("taste_ptt"))) {
            if (!wiederholung) sprechen("taste", runter);
            if (!runter && !zweiterWeg() && k.charAt(0) != 'b') kern.haupt.postDelayed(paaren, 600);
        } else if (k.equals(e.s("taste_ptt_ruf"))) {
            sprechen("ruf", runter || !k.equals(e.s("taste_ptt_ruf_aus")));
        } else if (k.equals(e.s("taste_ptt_ruf_aus"))) {
            sprechen("ruf", false);
        } else if (k.equals(e.s("taste_ptt_aus"))) {           // nur bei Rundrufen: eigener Ruf fuers Loslassen
            kern.ptt(false);
        } else if (k.equals(e.s("taste_vor"))) {
            if (runter) kern.drehe(1);
        } else if (k.equals(e.s("taste_zurueck"))) {
            if (runter) kern.drehe(-1);
        } else {
            return false;
        }
        return true;
    }

    /** Kommt die Sprechtaste ueber beide Wege, darf der langsamere sie nicht ein zweites Mal druecken. */
    private void sprechen(String quelle, boolean runter) {
        long jetzt = SystemClock.elapsedRealtime();
        if (runter && !quelle.equals(letzteQuelle) && jetzt - letztesHoch < 400) return;
        if (runter) letzteQuelle = quelle;
        else if (kern.gedrueckt()) letztesHoch = jetzt;
        kern.ptt(runter);
    }

    /** Meldet das Geraet die Sprechtaste zusaetzlich als Rundruf? Der kommt auch bei dunklem Bildschirm an. */
    boolean zweiterWeg() {
        return !kern.einst.s("taste_ptt_ruf_aus").isEmpty();
    }

    private void merke(String kennung, boolean runter) {
        Signal letztes = signale.peekFirst();
        if (letztes != null && runter && letztes.runter && letztes.kennung.equals(kennung)) return;   // Wiederholung
        signale.addFirst(new Signal(kennung, runter, !kern.bildschirmAn()));
        if (signale.size() > 40) signale.removeLast();
        kern.neu();
    }

    /**
     * Nach einem Druck auf die angelernte Taste: Kamen gleichzeitig Rundrufe an, einer beim Druecken und einer beim
     * Loslassen, dann meldet das Geraet sie auch so. Beide merken.
     */
    private final Runnable paaren = new Runnable() {
        @Override public void run() {
            String ptt = kern.einst.s("taste_ptt");
            Signal hoch = null, runter = null;
            for (Signal s : signale) {
                if (!s.kennung.equals(ptt)) continue;
                if (hoch == null && !s.runter) hoch = s;
                else if (hoch != null && s.runter) {
                    runter = s;
                    break;
                }
            }
            if (runter == null || zweiterWeg()) return;
            Signal an = null, aus = null;
            int gut = -1;
            for (Signal x : signale) for (Signal y : signale) {
                if (x.kennung.charAt(0) != 'b' || y.kennung.charAt(0) != 'b' || !x.runter || y.runter || x.zeit > y.zeit) continue;
                if (Math.abs(x.zeit - runter.zeit) > 500 || Math.abs(y.zeit - hoch.zeit) > 500) continue;
                int n = 0, l = Math.min(x.kennung.length(), y.kennung.length());
                while (n < l && x.kennung.charAt(n) == y.kennung.charAt(n)) n++;
                if (x.kennung.toLowerCase(Locale.ROOT).contains("ptt")) n += 100;
                if (n > gut) {
                    gut = n;
                    an = x;
                    aus = y;
                }
            }
            if (an == null) return;
            kern.einst.setze("taste_ptt_ruf", an.kennung);
            kern.einst.setze("taste_ptt_ruf_aus", aus.kennung);
            rundrufeAnmelden();
            kern.ereignis(Texte.t("Zweiter Weg für die PTT gefunden: ") + name(an.kennung));
            kern.neu();
        }
    };

    static void vergesse(Einst e) {
        for (String f : new String[]{"taste_ptt_aus", "taste_ptt_ruf", "taste_ptt_ruf_aus"}) e.setze(f, "");
    }

    void lernen(Lerner l) {
        lerner = l;
        rundrufeAnmelden();
    }

    /** Zahl aus einem Rundruf, egal ob das Geraet sie als Zahl oder als Text schickt; -1 = fehlt. */
    private static int wert(Intent i, String name) {
        try {
            for (String s : i.getExtras().keySet())
                if (s.equalsIgnoreCase(name)) return Integer.parseInt(String.valueOf(i.getExtras().get(s)).trim());
        } catch (RuntimeException ignoriert) {
            // kein oder ein unlesbarer Wert
        }
        return -1;
    }

    void rundrufeAnmelden() {
        if (empfaenger != null) kern.ctx.unregisterReceiver(empfaenger);
        empfaenger = null;
        IntentFilter f = new IntentFilter();
        String ptt = kern.einst.s("taste_ptt");
        boolean suchen = !ptt.isEmpty() && !ptt.startsWith("b") && !zweiterWeg();
        if (lerner != null || suchen) {
            for (String a : RUNDRUFE) f.addAction(a);
        }
        for (String k : new String[]{"taste_ptt", "taste_ptt_aus", "taste_ptt_ruf", "taste_ptt_ruf_aus", "taste_vor",
                "taste_zurueck"}) {
            String w = kern.einst.s(k);
            if (w.startsWith("b")) f.addAction(w.substring(1).split("#")[0]);
        }
        if (f.countActions() == 0) return;
        empfaenger = new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent i) {
                String a = i.getAction();
                if (a == null) return;
                boolean runter = !a.toLowerCase(Locale.ROOT).matches(".*(up|release|released)");
                KeyEvent t = i.getParcelableExtra(Intent.EXTRA_KEY_EVENT);        // ein Name fuer beides
                if (t != null) runter = t.getAction() == KeyEvent.ACTION_DOWN;
                String k = "b" + a;
                if (a.equals(JEDE_TASTE)) {
                    int code = wert(i, "keycode"), was = wert(i, "action");
                    if (code < 0 || was != KeyEvent.ACTION_DOWN && was != KeyEvent.ACTION_UP) return;
                    runter = was == KeyEvent.ACTION_DOWN;
                    k += "#" + code;
                    if (bedienung(code)) return;
                }
                merke(k, runter);
                if (lerner != null) {
                    lerner.taste(k, runter);
                    return;
                }
                if (k.equals(P50_RUF) && kern.einst.s("taste_ptt").equals(P50_TASTE) && !zweiterWeg()) {
                    kern.einst.setze("taste_ptt_ruf", k);
                    kern.einst.setze("taste_ptt_ruf_aus", k);
                }
                melde(k, runter, false);
            }
        };
        kern.ctx.registerReceiver(empfaenger, f);
    }
}
