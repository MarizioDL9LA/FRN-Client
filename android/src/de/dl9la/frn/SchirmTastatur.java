package de.dl9la.frn;

import android.view.KeyEvent;

/** Eigene Bildschirmtastatur fuer Geraete ohne Touch: mit den Pfeiltasten waehlen, OK tippt. */
final class SchirmTastatur extends Schirm {
    interface Fertig {
        void text(String t);
    }

    private static final String[] UNTEN = {"⇧", "#+=", "@", "␣", "◀", "▶", "⌫", "OK"};
    private static final String[] ZIFFERN = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0"};
    private static final String[][] DEUTSCH = {ZIFFERN,
            {"q", "w", "e", "r", "t", "z", "u", "i", "o", "p", "ü"},
            {"a", "s", "d", "f", "g", "h", "j", "k", "l", "ö", "ä"},
            {"y", "x", "c", "v", "b", "n", "m", "ß", "-", "_", "."}, UNTEN};
    private static final String[][] ENGLISCH = {ZIFFERN,
            {"q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "ü"},
            {"a", "s", "d", "f", "g", "h", "j", "k", "l", "ö", "ä"},
            {"z", "x", "c", "v", "b", "n", "m", "ß", "-", "_", "."}, UNTEN};
    private static final String[][] SPANISCH = {ZIFFERN,
            {"q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "ü"},
            {"a", "s", "d", "f", "g", "h", "j", "k", "l", "ñ", "á"},
            {"z", "x", "c", "v", "b", "n", "m", "é", "í", "ó", "ú"},
            {"⇧", "#+=", "@", "␣", ".", "◀", "▶", "⌫", "OK"}};
    private static final String[][] ZEICHEN = {
            {"!", "\"", "§", "$", "%", "&", "/", "(", ")", "="},
            {"?", "¿", "¡", "*", "+", "~", "#", "'", ",", ";", ":"},
            {"{", "}", "[", "]", "^", "°", "|", "\\", "€", "`", "´"},
            {"-", "_", ".", "á", "é", "í", "ó", "ú", "ñ", "è", "ç"},
            {"⇧", "abc", "@", "␣", "◀", "▶", "⌫", "OK"}};

    private final String titel, feld;
    private final int max;
    private final Fertig fertig;
    private final StringBuilder text;
    private int stelle, reihe = 1, spalte;
    private boolean gross, dauernd, zeichen;

    /** feld: Einstellungsname fuer die Feldregeln (Rufzeichen nur gross usw.), oder "". */
    SchirmTastatur(String titel, String start, String feld, int max, Fertig fertig) {
        this.titel = titel;
        this.feld = feld;
        this.max = max;
        this.fertig = fertig;
        text = new StringBuilder(start);
        stelle = text.length();
        dauernd = gross = feld.equals("rufzeichen") || feld.equals("passwort");
        if (!dauernd) gross = satzanfang();
        if (feld.equals("port")) reihe = 0;
    }

    private boolean satzanfang() {
        return stelle == 0 && !feld.equals("email") && !feld.equals("passwort") && !feld.equals("server");
    }

    private String[][] tasten() {
        return zeichen ? ZEICHEN : Texte.sprache().equals("de") ? DEUTSCH
                : Texte.sprache().equals("es") ? SPANISCH : ENGLISCH;
    }

    private static float gewicht(String t) {
        return t.equals("␣") ? 2.2f : t.equals("OK") ? 1.7f : t.equals("#+=") || t.equals("abc") ? 1.4f : 1;
    }

    private static float mitte(String[] r, int s) {
        float vor = 0, alles = 0;
        for (int i = 0; i < r.length; i++) {
            if (i < s) vor += gewicht(r[i]);
            alles += gewicht(r[i]);
        }
        return (vor + gewicht(r[s]) / 2) / alles;
    }

    private String zeige(String t) {
        return gross && t.length() == 1 && Character.isLetter(t.charAt(0)) && !t.equals("ß")
                ? t.toUpperCase(java.util.Locale.GERMANY) : t;
    }

    @Override void zeichne(Maler m) {
        Farben f = m.f;
        float kopf = kopf(m, titel, text.length() + " / " + max);
        float rand = m.klein ? 4 : 16, breit = Math.min(m.w, 720) - 2 * rand, x0 = (m.w - breit) / 2;
        float feldH = m.klein ? 32 : 64, t = kopf + (m.klein ? 4 : 12), g = m.klein ? 17 : 24;
        m.flaeche(x0, t, x0 + breit, t + feldH, m.klein ? 7 : 14, f.feld);
        m.rahmen(x0, t, x0 + breit, t + feldH, m.klein ? 7 : 14, f.akzent, m.klein ? 1.5f : 2);
        // Text so verschieben, dass die Schreibstelle sichtbar bleibt
        String s = text.toString();
        float in = m.klein ? 7 : 16, platz = breit - 2 * in, pos = m.breite(s.substring(0, stelle), g, false);
        float weg = Math.max(0, pos - platz + 4);
        m.c.save();
        m.c.clipRect(x0 + in - 1, t, x0 + breit - in + 1, t + feldH);
        m.text(s, x0 + in - weg, t + feldH / 2, g, f.text, false, Maler.LINKS, 1e6f);
        m.flaeche(x0 + in - weg + pos, t + feldH * .2f, x0 + in - weg + pos + 1.6f, t + feldH * .8f, 0, f.akzent);
        m.c.restore();

        float fuss = fuss(m, Texte.t("Fertig"), Texte.t("OK = tippen"), Texte.t("Löschen"));
        float oben = t + feldH + (m.klein ? 5 : 16), hoch = m.h - fuss - oben - (m.klein ? 2 : 12);
        String[][] alle = tasten();
        float lueck = m.klein ? 2.5f : 6, th = Math.min((hoch - lueck * 4) / 5, m.klein ? 34 : 68);
        for (int i = 0; i < alle.length; i++) {
            float alles = 0, y = oben + i * (th + lueck), x = x0;
            for (String k : alle[i]) alles += gewicht(k);
            float e = (breit - lueck * (alle[i].length - 1)) / alles;
            for (int j = 0; j < alle[i].length; j++) {
                final String k = alle[i][j];
                float w = gewicht(k) * e, rund = m.klein ? 5 : 10;
                boolean hier = m.fokus && i == reihe && j == spalte;
                boolean an = k.equals("⇧") && gross;
                if (hier) m.verlauf(x, y, x + w, y + th, rund, f.akzent, f.akzent2);
                else if (k.equals("OK")) m.verlauf(x, y, x + w, y + th, rund, f.sprechen, Farben.misch(f.sprechen, 0xff000000, .25f));
                else m.flaeche(x, y, x + w, y + th, rund, an ? f.markierung : i == 4 ? f.flaeche : f.feld);
                if (hier) m.rahmen(x, y, x + w, y + th, rund, f.text, 1.5f);
                int farbe = hier ? f.akzentText : k.equals("OK") ? 0xffffffff : an ? f.akzent : f.text;
                sonder(m, zeige(k), x + w / 2, y + th / 2, Math.min(m.klein ? 17 : 24, th * .62f), farbe, w);
                final int ri = i, sp = j;
                m.zone(x, y, x + w, y + th, new Runnable() {
                    public void run() {
                        reihe = ri;
                        spalte = sp;
                        druecke(k);
                    }
                });
                x += w + lueck;
            }
        }
    }

    /** Sondertasten selbst zeichnen, damit sie auf jedem Geraet gleich aussehen. */
    private static void sonder(Maler m, String k, float x, float y, float g, int farbe, float w) {
        android.graphics.Path p = new android.graphics.Path();
        float a = g * .42f;
        m.p.setStrokeWidth(g / 9);
        m.p.setColor(farbe);
        if (k.equals("◀") || k.equals("▶")) {
            float d = k.equals("◀") ? -a : a;
            p.moveTo(x + d * .8f, y);
            p.lineTo(x - d * .6f, y - a);
            p.lineTo(x - d * .6f, y + a);
            p.close();
            m.c.drawPath(p, m.p);
        } else if (k.equals("␣")) {
            m.p.setStyle(android.graphics.Paint.Style.STROKE);
            float b = w * .28f;
            p.moveTo(x - b, y);
            p.lineTo(x - b, y + a * .7f);
            p.lineTo(x + b, y + a * .7f);
            p.lineTo(x + b, y);
            m.c.drawPath(p, m.p);
        } else if (k.equals("⇧")) {
            p.moveTo(x, y - a);
            p.lineTo(x + a, y);
            p.lineTo(x + a * .45f, y);
            p.lineTo(x + a * .45f, y + a);
            p.lineTo(x - a * .45f, y + a);
            p.lineTo(x - a * .45f, y);
            p.lineTo(x - a, y);
            p.close();
            m.c.drawPath(p, m.p);
        } else if (k.equals("⌫")) {
            m.p.setStyle(android.graphics.Paint.Style.STROKE);
            p.moveTo(x - a * 1.4f, y);
            p.lineTo(x - a * .6f, y - a * .85f);
            p.lineTo(x + a * 1.2f, y - a * .85f);
            p.lineTo(x + a * 1.2f, y + a * .85f);
            p.lineTo(x - a * .6f, y + a * .85f);
            p.close();
            p.moveTo(x - a * .1f, y - a * .35f);
            p.lineTo(x + a * .65f, y + a * .35f);
            p.moveTo(x + a * .65f, y - a * .35f);
            p.lineTo(x - a * .1f, y + a * .35f);
            m.c.drawPath(p, m.p);
        } else {
            m.textPassend(k, x, y, g, 8, farbe, Maler.MITTE, w - 2);
        }
        m.p.setStyle(android.graphics.Paint.Style.FILL);
    }

    private void druecke(String k) {
        if (k.equals("⇧")) {                         // einmal: naechster Buchstabe, zweimal: dauernd, dann aus
            if (!gross) gross = true;
            else if (!dauernd) dauernd = true;
            else gross = dauernd = false;
        } else if (k.equals("#+=") || k.equals("abc")) {
            zeichen = !zeichen;
        } else if (k.equals("◀")) {
            stelle = Math.max(0, stelle - 1);
        } else if (k.equals("▶")) {
            stelle = Math.min(text.length(), stelle + 1);
        } else if (k.equals("⌫")) {
            loesche();
        } else if (k.equals("OK")) {
            fertig();
        } else {
            tippe(k.equals("␣") ? " " : zeige(k));
        }
    }

    private void tippe(String z) {
        String neu = Einst.pruefe(feld, z);          // z. B. kein Leerzeichen im Rufzeichen
        if (neu.isEmpty() || text.length() + neu.length() > max) return;
        text.insert(stelle, neu);
        stelle += neu.length();
        if (!dauernd) gross = false;
    }

    private void loesche() {
        if (stelle > 0) text.deleteCharAt(--stelle);
        if (!dauernd) gross = satzanfang();
    }

    private void fertig() {
        a.schliesse(this);
        fertig.text(text.toString().trim());
    }

    /** Zuruecktaste loescht das letzte Zeichen; erst bei leerem Feld schliesst sie die Eingabe. */
    @Override boolean zurueck() {
        if (!a.maler.klein || text.length() == 0) return false;
        if (stelle == 0) stelle = text.length();
        loesche();
        return true;
    }

    @Override void taste(int code, int z) {
        String[][] alle = tasten();
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_LEFT:
                spalte = (spalte + alle[reihe].length - 1) % alle[reihe].length;
                break;
            case KeyEvent.KEYCODE_DPAD_RIGHT:
                spalte = (spalte + 1) % alle[reihe].length;
                break;
            case KeyEvent.KEYCODE_DPAD_UP: case KeyEvent.KEYCODE_DPAD_DOWN: {
                float x = mitte(alle[reihe], spalte), best = 9;
                reihe = (reihe + (code == KeyEvent.KEYCODE_DPAD_UP ? 4 : 1)) % 5;
                for (int i = 0; i < alle[reihe].length; i++) {
                    float d = Math.abs(mitte(alle[reihe], i) - x);
                    if (d < best - .0001f) {
                        best = d;
                        spalte = i;
                    }
                }
                break;
            }
            case KeyEvent.KEYCODE_DPAD_CENTER:
                druecke(alle[reihe][spalte]);
                break;
            case KeyEvent.KEYCODE_MENU:
                fertig();
                break;
            case KeyEvent.KEYCODE_DEL:
                loesche();
                break;
            default:
                if (z >= 32) tippe(new String(Character.toChars(z)));     // echte Tastatur (USB, Bluetooth)
        }
    }
}
