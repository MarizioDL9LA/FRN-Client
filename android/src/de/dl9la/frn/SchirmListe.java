package de.dl9la.frn;

import android.view.KeyEvent;

import java.util.List;

/** Menue oder Auswahlliste. Die Zeilen werden bei jedem Zeichnen frisch gebildet. */
abstract class SchirmListe extends Schirm {
    static class Zeile {
        String titel, unter = "", wert = "";
        int punkt;                                   // farbiger Punkt links, 0 = keiner
        boolean kopf, aktiv, welt;                   // welt = Weltkugel links
        Runnable tun;

        Zeile(String titel, String wert, Runnable tun) {
            this.titel = titel;
            this.wert = wert;
            this.tun = tun;
        }

        Zeile unter(String t) {
            unter = t;
            return this;
        }

        Zeile punkt(int farbe) {
            punkt = farbe;
            return this;
        }

        Zeile welt() {
            welt = true;
            return this;
        }

        Zeile aktiv(boolean an) {
            aktiv = an;
            return this;
        }

        static Zeile kopf(String t) {
            Zeile z = new Zeile(t, "", null);
            z.kopf = true;
            return z;
        }
    }

    private final String titel;
    private int wahl = -1;
    private boolean zeigen = true;                   // Auswahl in den sichtbaren Bereich holen
    private final Maler.Rolle rolle = new Maler.Rolle();

    SchirmListe(String titel) {
        this.titel = titel;
    }

    abstract void zeilen(List<Zeile> l);

    String rechts() {
        return "";
    }

    private List<Zeile> hole() {
        List<Zeile> l = new java.util.ArrayList<Zeile>();
        zeilen(l);
        if (wahl >= l.size()) wahl = l.size() - 1;
        if (wahl < 0) {                              // Start: aktiver Eintrag, sonst der erste waehlbare
            for (int i = l.size() - 1; i >= 0; i--) if (l.get(i).tun != null) wahl = i;
            for (int i = 0; i < l.size(); i++) if (l.get(i).aktiv) wahl = i;
        }
        return l;
    }

    private static float hoehe(Zeile z, Maler m, float platz) {
        if (z.kopf) return m.klein ? 22 : 40;
        if (z.tun == null) {                         // reiner Text, darf mehrzeilig sein
            float g = m.klein ? 13 : 16;
            int n = m.umbruch(z.titel, g, false, platz - (m.klein ? 12 : 24)).size();
            return n * g * 1.35f + (m.klein ? 8 : 16) + (z.wert.isEmpty() ? 0 : g * 1.35f);
        }
        return m.klein ? (z.unter.isEmpty() ? 30 : 40) : (z.unter.isEmpty() ? 58 : 68);
    }

    @Override void zeichne(Maler m) {
        List<Zeile> l = hole();
        float t = kopf(m, titel, rechts());
        float b = m.h - fuss(m, Texte.t("Wählen"), Texte.t("◀▶ Seite"), Texte.t("Zurück"));
        float rand = m.klein ? 5 : 16, breit = Math.min(m.w - 2 * rand, 680);
        float x = (m.w - breit) / 2, inhalt = m.klein ? 4 : 8;
        float[] hoehen = new float[l.size()];
        for (int i = 0; i < hoehen.length; i++) {
            hoehen[i] = hoehe(l.get(i), m, breit);
            if (i == wahl && zeigen) {
                float oben = i == 0 ? 0 : inhalt - 4;
                if (rolle.y > oben) rolle.y = oben;
                if (rolle.y < inhalt + hoehen[i] - (b - t)) rolle.y = rolle.max = inhalt + hoehen[i] - (b - t);
            }
            inhalt += hoehen[i] + (m.klein ? 3 : 8);
        }
        zeigen = false;
        m.rolleAuf(rolle, 0, t, m.w, b, inhalt + (m.klein ? 0 : 16));
        float y = t + (m.klein ? 4 : 8) - rolle.y;
        for (int i = 0; i < hoehen.length; i++) {
            if (y + hoehen[i] > t && y < b) zeile(m, l.get(i), i, x, y, x + breit, y + hoehen[i]);
            y += hoehen[i] + (m.klein ? 3 : 8);
        }
        m.rolleZu(rolle);
    }

    private void zeile(Maler m, final Zeile z, final int nr, float l, float t, float r, float b) {
        Farben f = m.f;
        float mitte = (t + b) / 2, rund = m.klein ? 7 : 14, in = m.klein ? 8 : 16;
        if (z.kopf) {
            m.text(z.titel.toUpperCase(java.util.Locale.GERMANY), l + 4, m.klein ? mitte + 2 : mitte + 6,
                    m.klein ? 10 : 13, f.akzent, true, Maler.LINKS, r - l - 8);
            return;
        }
        if (z.tun == null) {
            float g = m.klein ? 13 : 16, y = t + (m.klein ? 4 : 8) + g * .7f;
            if (!z.wert.isEmpty()) {
                m.text(z.wert, l + in, y, g * .82f, f.akzent, true, Maler.LINKS, r - l - 2 * in);
                y += g * 1.35f;
            }
            for (String s : m.umbruch(z.titel, g, false, r - l - (m.klein ? 12 : 24))) {
                m.text(s, l + (m.klein ? 6 : 12), y, g, f.text, false, Maler.LINKS, r - l);
                y += g * 1.35f;
            }
            if (m.fokus && nr == wahl) m.rahmen(l, t, r, b, rund, Farben.alpha(f.akzent, .5f), 1);
            return;
        }
        if (m.fokus && nr == wahl) m.auswahl(l, t, r, b, rund);
        else m.karte(l, t, r, b, rund);
        float x = l + in, ende = r - in;
        if (z.aktiv) m.verlauf(l, t + rund, l + (m.klein ? 3 : 4), b - rund, 2, f.akzent, f.akzent2);
        if (z.punkt != 0) {
            float g = m.klein ? 4 : 6;
            m.kreis(x + g, mitte, g, z.punkt);
            x += 3.4f * g;
        }
        if (z.welt) {
            float g = m.klein ? 15 : 20;
            m.symbol(Maler.S_WELT, x + g / 2, mitte, g, f.akzent);
            x += g + (m.klein ? 7 : 10);
        }
        if (!z.wert.isEmpty())
            ende -= m.text(z.wert, ende, mitte, m.klein ? 12 : 15, f.akzent, false, Maler.RECHTS, (r - l) * .55f) + 8;
        if (z.unter.isEmpty()) {
            m.text(z.titel, x, mitte, m.klein ? 15 : 17, f.text, z.aktiv, Maler.LINKS, ende - x);
        } else {
            m.text(z.titel, x, mitte - (m.klein ? 8 : 11), m.klein ? 15 : 17, f.text, z.aktiv, Maler.LINKS, ende - x);
            m.text(z.unter, x, mitte + (m.klein ? 9 : 13), m.klein ? 11 : 13, f.gedimmt, false, Maler.LINKS, ende - x);
        }
        m.zone(l, t, r, b, new Runnable() {
            public void run() {
                wahl = nr;
                z.tun.run();
            }
        });
    }

    @Override void taste(int code, int zeichen) {
        List<Zeile> l = hole();
        if (l.isEmpty()) return;
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_DOWN: gehe(l, 1, 1); break;
            case KeyEvent.KEYCODE_DPAD_UP: gehe(l, -1, 1); break;
            case KeyEvent.KEYCODE_DPAD_RIGHT: gehe(l, 1, 5); break;
            case KeyEvent.KEYCODE_DPAD_LEFT: gehe(l, -1, 5); break;
            case KeyEvent.KEYCODE_DPAD_CENTER:
                if (wahl >= 0 && l.get(wahl).tun != null) l.get(wahl).tun.run();
                break;
            default:
        }
    }

    private void gehe(List<Zeile> l, int richtung, int weit) {
        int i = wahl;
        for (int n = 0; n < weit; n++) {
            int j = i;
            do j += richtung; while (j >= 0 && j < l.size() && l.get(j).kopf);
            if (j < 0 || j >= l.size()) {
                if (n == 0 && weit == 1) {           // am Ende: von vorn
                    j = richtung > 0 ? 0 : l.size() - 1;
                    while (l.get(j).kopf && j + richtung >= 0 && j + richtung < l.size()) j += richtung;
                    i = j;
                }
                break;
            }
            i = j;
        }
        wahl = i;
        zeigen = true;
    }
}
