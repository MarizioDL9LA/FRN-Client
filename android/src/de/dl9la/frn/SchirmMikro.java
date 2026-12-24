package de.dl9la.frn;

import android.view.KeyEvent;

/** Mikrofon testen: Pegel ansehen und Verstaerkung einstellen, ohne zu senden. */
final class SchirmMikro extends Schirm {
    void starte() {
        k.mikroTest(true);
    }

    private int stufe() {
        return Math.max(1, Math.min(10, k.einst.zahl("mikro", 2)));
    }

    private void stelle(int d) {
        k.einst.setze("mikro", String.valueOf(Math.max(1, Math.min(10, stufe() + d))));
    }

    private void knopf(Maler m, String t, float x, float y, float r, final int d) {
        m.karte(x - r, y - r, x + r, y + r, r);
        m.text(t, x, y, r * 1.1f, m.f.akzent, true, Maler.MITTE, r * 2);
        m.zone(x - r, y - r, x + r, y + r, new Runnable() {
            public void run() {
                stelle(d);
            }
        });
    }

    @Override void zeichne(Maler m) {
        boolean kl = m.klein;
        float t = kopf(m, Texte.t("Mikrofon testen"), "");
        float b = m.h - fuss(m, Texte.t("Fertig"), Texte.t("◀▶ Verstärkung"), "");
        float x = m.w / 2, breit = Math.min(m.w - (kl ? 20 : 48), 560), y = t + (kl ? 26 : 50), g = kl ? 14 : 18;
        for (String s : m.umbruch(Texte.t("Sprich ganz normal ins Mikrofon. Es wird nichts gesendet."), g, false, breit)) {
            m.text(s, x, y, g, m.f.text, false, Maler.MITTE, breit);
            y += g * 1.35f;
        }
        y += kl ? 14 : 40;
        float db = k.ton.pegelTx, ph = kl ? 14 : 22;
        m.pegel(x - breit / 2, y, x + breit / 2, y + ph, db, m.f.hell ? m.f.rand : 0x50000000);
        y += ph + (kl ? 13 : 26);
        m.text(db <= -59 ? "…" : db >= -3 ? Texte.t("Zu laut") : db >= -30 ? Texte.t("Gut") : Texte.t("Leise"), x, y, g, m.f.gedimmt, false,
                Maler.MITTE, breit);
        y = Math.min(y + (kl ? 34 : 80), b - (kl ? 24 : 60));
        float r = kl ? 15 : 30;
        knopf(m, "–", x - (kl ? 80 : 120), y, r, -1);
        knopf(m, "+", x + (kl ? 80 : 120), y, r, 1);
        m.text(Texte.t("Verstärkung"), x, y - (kl ? 11 : 20), kl ? 11 : 14, m.f.gedimmt, false, Maler.MITTE, kl ? 120 : 170);
        m.text("× " + stufe(), x, y + (kl ? 7 : 12), kl ? 19 : 30, m.f.text, true, Maler.MITTE, 120);
        a.bewegt();
    }

    @Override void taste(int code, int zeichen) {
        if (code == KeyEvent.KEYCODE_DPAD_LEFT || code == KeyEvent.KEYCODE_DPAD_DOWN) stelle(-1);
        else if (code == KeyEvent.KEYCODE_DPAD_RIGHT || code == KeyEvent.KEYCODE_DPAD_UP) stelle(1);
        else if (code == KeyEvent.KEYCODE_DPAD_CENTER) a.zurueck();
    }

    @Override void geschlossen() {
        k.mikroTest(false);
    }
}
