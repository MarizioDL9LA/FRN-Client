package de.dl9la.frn;

import android.view.KeyEvent;

import java.util.List;

/** Hinweis (ein Knopf) oder Frage (zwei Knoepfe). */
class SchirmFrage extends Schirm {
    private final String titel, text, jaText;
    private final Runnable ja;
    private int wahl;
    private final Maler.Rolle rolle = new Maler.Rolle();

    /** ja == null: nur ein Hinweis zum Schliessen. */
    SchirmFrage(String titel, String text, String jaText, Runnable ja) {
        this.titel = titel;
        this.text = text;
        this.jaText = jaText;
        this.ja = ja;
    }

    private void waehle(boolean jaGewaehlt) {
        a.schliesse(this);
        if (jaGewaehlt && ja != null) ja.run();
    }

    @Override void zeichne(Maler m) {
        float rand = m.klein ? 6 : 24, breit = Math.min(m.w - 2 * rand, 560), l = (m.w - breit) / 2, r = l + breit;
        float in = m.klein ? 9 : 24, g = m.klein ? 13 : 17, kopf = m.klein ? 30 : 64, unten = m.klein ? 42 : 88;
        List<String> zeilen = m.umbruch(text, g, false, breit - 2 * in - 4);
        float inhalt = zeilen.size() * g * 1.4f;
        float hoch = Math.min(m.h - 2 * rand, kopf + inhalt + unten + (m.klein ? 5 : 8)), t = (m.h - hoch) / 2, b = t + hoch;
        m.karte(l, t, r, b, m.klein ? 10 : 22);
        m.verlauf(l + in, t + kopf - 3, l + in + 36, t + kopf - 1, 1, m.f.akzent, m.f.akzent2);
        m.textPassend(titel, l + in, t + kopf / 2, m.klein ? 16 : 22, m.klein ? 13 : 15, m.f.text, Maler.LINKS, breit - 2 * in);
        m.rolleAuf(rolle, l, t + kopf, r - 3, b - unten, inhalt + 4);
        float y = t + kopf + g * .9f - rolle.y;
        for (String z : zeilen) {
            m.text(z, l + in, y, g, m.f.text, false, Maler.LINKS, breit);
            y += g * 1.4f;
        }
        m.rolleZu(rolle);
        float kh = m.klein ? 30 : 52, ky = b - in - kh + (m.klein ? 3 : 4);
        if (ja == null) {
            knopf(m, "OK", l + in, ky, r - in, ky + kh, true, true);
        } else {
            float mitte = (l + r) / 2;
            knopf(m, jaText, l + in, ky, mitte - 4, ky + kh, wahl == 0, true);
            knopf(m, Texte.t("Abbrechen"), mitte + 4, ky, r - in, ky + kh, wahl == 1, false);
        }
    }

    private void knopf(Maler m, String t, float l, float o, float r, float u, boolean gewaehlt, final boolean wert) {
        float rund = m.klein ? 8 : 16;
        if (wert && (!m.fokus || gewaehlt)) m.verlauf(l, o, r, u, rund, m.f.akzent, m.f.akzent2);
        else m.karte(l, o, r, u, rund);
        if (m.fokus && gewaehlt) m.rahmen(l, o, r, u, rund, m.f.text, 2);
        m.textPassend(t, (l + r) / 2, (o + u) / 2, m.klein ? 14 : 17, 9,
                wert && (!m.fokus || gewaehlt) ? m.f.akzentText : m.f.text, Maler.MITTE, r - l - 8);
        m.zone(l, o, r, u, new Runnable() {
            public void run() {
                waehle(wert);
            }
        });
    }

    @Override void taste(int code, int zeichen) {
        if (code == KeyEvent.KEYCODE_DPAD_LEFT || code == KeyEvent.KEYCODE_DPAD_RIGHT) {
            wahl = 1 - wahl;
        } else if (code == KeyEvent.KEYCODE_DPAD_UP || code == KeyEvent.KEYCODE_DPAD_DOWN) {
            if (rolle.max > 0) rolle.um(code == KeyEvent.KEYCODE_DPAD_UP ? -40 : 40);
            else wahl = 1 - wahl;
        } else if (code == KeyEvent.KEYCODE_DPAD_CENTER) {
            waehle(ja == null || wahl == 0);
        }
    }
}
