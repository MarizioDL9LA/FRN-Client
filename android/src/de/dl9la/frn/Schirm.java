package de.dl9la.frn;

/** Eine Bildschirmseite. Die App haelt sie als Stapel; "Zurueck" nimmt die oberste weg. */
abstract class Schirm {
    App a;
    Kern k;

    abstract void zeichne(Maler m);

    /** Bedientaste gedrueckt (Pfeile, OK, Menue, Zeichen). */
    void taste(int code, int zeichen) { }

    /** true = selbst erledigt, sonst wird die Seite geschlossen. */
    boolean zurueck() {
        return false;
    }

    void geschlossen() { }

    /** Kopfzeile mit Zurueck-Pfeil; gibt die Hoehe zurueck. */
    float kopf(Maler m, String titel, String rechts) {
        float h = m.klein ? 28 : 60, x = m.klein ? 8 : 60;
        if (!m.klein) {
            m.symbol(Maler.S_ZURUECK, 30, h / 2, 24, m.f.text);
            m.zone(0, 0, 60, h, new Runnable() {
                public void run() {
                    a.zurueck();
                }
            });
        }
        float r = rechts.isEmpty() ? 0 : m.text(rechts, m.w - (m.klein ? 8 : 20), h / 2, m.klein ? 11 : 14,
                m.f.gedimmt, false, Maler.RECHTS, m.w * .5f) + 10;
        m.textPassend(titel, x, h / 2, m.klein ? 16 : 22, m.klein ? 13 : 16, m.f.text, Maler.LINKS, m.w - x - 16 - r);
        if (m.klein) m.verlauf(0, h - 1.5f, m.w, h, 0, m.f.akzent, m.f.akzent2);
        return h;
    }

    /**
     * Unterste Zeile, nur auf kleinen Geraeten, die mit Tasten bedient werden: links und rechts steht, was die
     * Taste direkt darunter tut (Menue links, Zurueck rechts), in der Mitte etwas zum Steuerkreuz.
     */
    static float fuss(Maler m, String links, String mitte, String rechts) {
        if (!m.klein) return 0;
        float h = 25, y = m.h - h / 2;
        m.flaeche(0, m.h - h, m.w, m.h, 0, Farben.alpha(m.f.feld, .8f));
        float l = taste(m, links, 4, y, true), r = taste(m, rechts, m.w - 4, y, false);
        m.text(mitte, (l + m.w - r) / 2, y, 11, m.f.gedimmt, false, Maler.MITTE, m.w - l - r - 10);
        return h;
    }

    /** Beschriftung einer Geraetetaste als kleiner Knopf; liefert den belegten Platz vom Rand aus. */
    private static float taste(Maler m, String text, float rand, float y, boolean links) {
        if (text.isEmpty()) return 4;
        float b = Math.min(m.w * .36f, m.breite(text, 12, true) + 18), l = links ? rand : rand - b;
        m.flaeche(l, y - 10, l + b, y + 10, 10, links ? Farben.alpha(m.f.akzent, .2f) : m.f.flaeche);
        m.rahmen(l, y - 10, l + b, y + 10, 10, links ? m.f.akzent : m.f.rand, 1);
        m.textPassend(text, l + b / 2, y, 12, 9, m.f.text, Maler.MITTE, b - 10);
        return b + 4;
    }
}
