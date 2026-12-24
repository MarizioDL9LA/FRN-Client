package de.dl9la.frn;

import java.util.List;

/** Chatverlauf mit Eingabezeile; eigener Bildschirm oder Spalte auf dem Tablet. */
final class ChatTeil {
    final Maler.Rolle rolle = new Maler.Rolle();

    ChatTeil() {
        rolle.amEnde = true;
    }

    void zeichne(Maler m, final App a, final Kern k, float l, float t, float r, float b, boolean rahmen) {
        Farben f = m.f;
        boolean kl = m.klein;
        if (k.ungelesen > 0 && a.sichtbar) k.ungelesen = 0;
        if (rahmen) m.karte(l, t, r, b, 18);
        float in = kl ? 5 : 12, eh = kl ? 28 : 48, g = kl ? 13 : 15.5f, zeile = g * 1.32f, platz = r - l - 2 * in;
        float blase = platz * (kl ? .96f : .88f), ip = kl ? 6 : 11;
        float hoehe = 0;
        java.util.ArrayList<List<String>> texte = new java.util.ArrayList<List<String>>();
        int ab = Math.max(0, k.chat.size() - 80);
        for (int i = ab; i < k.chat.size(); i++) {
            Kern.Nachricht n = k.chat.get(i);
            List<String> s = m.umbruch(n.art == 2 ? n.zeit + "  " + n.text : n.text, n.art == 2 ? g * .85f : g, false,
                    n.art == 2 ? platz - 4 : blase - 2 * ip);
            texte.add(s);
            hoehe += hoeheVon(n, s, g, zeile, ip) + (kl ? 4 : 7);
        }
        m.rolleAuf(rolle, l + in, t + (rahmen ? 8 : 4), r - in, b - eh - 2 * (kl ? 2 : 8), hoehe);
        float y = rolle.r.top - rolle.y;
        String ich = k.einst.rufName();
        for (int i = 0; i < texte.size(); i++) {
            Kern.Nachricht n = k.chat.get(ab + i);
            float h = hoeheVon(n, texte.get(i), g, zeile, ip);
            if (y + h > rolle.r.top && y < rolle.r.bottom) {
                if (n.art == 2) {
                    float ty = y + zeile / 2;
                    for (String s : texte.get(i)) {
                        m.text(s, l + in + 2, ty, g * .85f, f.gedimmt, false, Maler.LINKS, platz);
                        ty += zeile;
                    }
                } else {
                    boolean eigen = n.von.equals(ich) || n.art == 1 && n.von.startsWith(Texte.t("an "));
                    float x = eigen ? r - in - blase - 4 : l + in, rund = kl ? 7 : 14;
                    int lila = f.hell ? 0xff8a3fb8 : 0xffc792ea;
                    m.flaeche(x, y, x + blase, y + h, rund, eigen ? f.markierung : f.feld);
                    if (n.art == 1) m.rahmen(x, y, x + blase, y + h, rund, lila, 1);
                    float zb = m.text(n.zeit, x + blase - ip, y + ip * .7f + g * .5f, g * .78f, f.gedimmt, false, Maler.RECHTS, 60);
                    m.text((n.art == 1 ? Texte.t("privat · ") : "") + n.von, x + ip, y + ip * .7f + g * .5f, g * .86f,
                            n.art == 1 ? lila : f.akzent, true, Maler.LINKS, blase - 2 * ip - zb - 6);
                    float ty = y + ip * .7f + zeile * 1.4f;
                    for (String s : texte.get(i)) {
                        m.text(s, x + ip, ty, g, f.text, false, Maler.LINKS, blase);
                        ty += zeile;
                    }
                }
            }
            y += h + (kl ? 4 : 7);
        }
        m.rolleZu(rolle);
        if (texte.isEmpty()) m.text(Texte.t("Noch keine Nachrichten"), (l + r) / 2, (t + b - eh) / 2, kl ? 13 : 15, f.gedimmt, false,
                Maler.MITTE, platz);
        float et = b - eh - (kl ? 2 : in);
        boolean an = k.verbunden();
        if (m.fokus && kl) m.auswahl(l + in, et, r - in, et + eh, 7);
        else {
            m.flaeche(l + in, et, r - in, et + eh, kl ? 7 : 24, f.feld);
            m.rahmen(l + in, et, r - in, et + eh, kl ? 7 : 24, f.rand, 1);
        }
        m.text(an ? Texte.t("Nachricht schreiben …") : Texte.t("Zum Schreiben erst verbinden"), l + in + (kl ? 9 : 20), et + eh / 2, kl ? 13 : 16,
                m.fokus && kl && an ? f.text : f.gedimmt, false, Maler.LINKS, platz - 30);
        m.zone(l + in, et, r - in, et + eh, new Runnable() {
            public void run() {
                a.menues.chatSchreiben("", "");
            }
        });
    }

    private static float hoeheVon(Kern.Nachricht n, List<String> s, float g, float zeile, float ip) {
        return n.art == 2 ? s.size() * zeile : s.size() * zeile + zeile * .9f + ip * 1.4f;
    }
}
