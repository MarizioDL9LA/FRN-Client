package de.dl9la.frn;

import java.util.List;

/** Eine Geraetetaste anlernen: druecken, fertig. */
final class SchirmAnlernen extends Schirm {
    private final String was, feld;
    private String erkannt = "", hinweis = "";
    private boolean fertig, losgelassen;

    SchirmAnlernen(String was, String feld) {
        this.was = was;
        this.feld = feld;
    }

    void starte() {
        k.ptt(false);
        k.tasten.lernen(new Tasten.Lerner() {
            public void taste(String kennung, boolean runter) {
                gedrueckt(kennung, runter);
            }
        });
    }

    private void gedrueckt(String kennung, boolean runter) {
        if (runter && !fertig) {
            for (String anderes : new String[]{"taste_ptt", "taste_vor", "taste_zurueck"})   // nichts doppelt belegen
                if (!anderes.equals(feld) && kennung.equals(k.einst.s(anderes))) k.einst.setze(anderes, "");
            k.einst.setze(feld, kennung);
            if (feld.equals("taste_ptt")) Tasten.vergesse(k.einst);
            erkannt = kennung;
            fertig = true;
            hinweis = Texte.t("Gespeichert. Jetzt loslassen.");
            k.spiele("quittung");
        } else if (runter && feld.equals("taste_ptt") && !losgelassen && kennung.startsWith("b") != erkannt.startsWith("b")
                && (kennung + erkannt).indexOf('#') > 0) {      // dieselbe Taste kommt auf beiden Wegen an
            String ruf = kennung.startsWith("b") ? kennung : erkannt;
            if (!kennung.startsWith("b")) erkannt = kennung;
            k.einst.setze(feld, erkannt);
            k.einst.setze("taste_ptt_ruf", ruf);
            k.einst.setze("taste_ptt_ruf_aus", ruf);
        } else if (!runter && fertig) {
            losgelassen = true;
            if (feld.equals("taste_ptt") && erkannt.startsWith("b") && erkannt.indexOf('#') < 0 && kennung.startsWith("b") && !kennung.equals(erkannt))
                k.einst.setze("taste_ptt_aus", kennung);
            hinweis = Texte.t("Fertig! Weiter mit OK oder Zurück.");
        }
        k.neu();
    }

    @Override void zeichne(Maler m) {
        float t = kopf(m, was, ""), x = m.w / 2;
        float b = m.h - fuss(m, fertig ? Texte.t("Fertig") : "", "", fertig ? "" : Texte.t("Abbrechen"));
        boolean kl = m.klein;
        float mitte = t + (b - t) * .33f, r = Math.min(kl ? 30 : 64, (b - t) * .2f);
        int farbe = fertig ? m.f.sprechen : m.f.akzent;
        float puls = fertig ? 0 : (float) Math.sin(android.os.SystemClock.elapsedRealtime() / 300.0) * 4;
        m.schein(x, mitte, r * 1.5f + puls, Farben.alpha(farbe, .3f));
        m.verlauf(x - r, mitte - r, x + r, mitte + r, r, farbe, Farben.misch(farbe, 0xff000000, .3f));
        m.symbol(Maler.S_MIKRO, x, mitte, r, 0xffffffff);
        float g = kl ? 14 : 19, y = mitte + r * 1.5f + g;
        String text = fertig ? Texte.t("Erkannt: ") + Tasten.name(erkannt) + "\n" + hinweis
                : Texte.t("Drücke jetzt die Taste am Gerät, die du dafür nehmen möchtest.\n")
                + (TastenDienst.aktiv ? "" : Texte.t("Tut sich nichts? Dann zuerst „Auch außerhalb der App“ einschalten."));
        List<String> l = m.umbruch(text, g, false, Math.min(m.w - 20, 560));
        for (String s : l) {
            m.text(s, x, y, g, m.f.text, false, Maler.MITTE, m.w - 12);
            y += g * 1.35f;
        }
        if (!fertig) a.bewegt();
        else if (!kl) {
            m.verlauf(x - 90, y + 10, x + 90, y + 62, 16, m.f.akzent, m.f.akzent2);
            m.text(Texte.t("Fertig"), x, y + 36, 18, m.f.akzentText, true, Maler.MITTE, 160);
            m.zone(x - 90, y + 10, x + 90, y + 62, new Runnable() {
                public void run() {
                    a.zurueck();
                }
            });
        }
    }

    @Override void taste(int code, int zeichen) {
        if (fertig && code == android.view.KeyEvent.KEYCODE_DPAD_CENTER) a.zurueck();
    }

    @Override void geschlossen() {
        k.tasten.lernen(null);
        if (fertig && feld.equals("taste_ptt") && !TastenDienst.aktiv) a.menues.dienstAnbieten();
    }
}
