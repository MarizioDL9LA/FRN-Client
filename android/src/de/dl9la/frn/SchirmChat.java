package de.dl9la.frn;

import android.view.KeyEvent;

final class SchirmChat extends Schirm {
    private final ChatTeil teil = new ChatTeil();

    @Override void zeichne(Maler m) {
        float t = kopf(m, Texte.t("Chat"), k.verbunden() ? k.ziel.raum : "");
        float b = m.h - fuss(m, Texte.t("Schreiben"), Texte.t("▲▼ blättern"), Texte.t("Zurück"));
        float breit = Math.min(m.w, 760);
        teil.zeichne(m, a, k, (m.w - breit) / 2, t, (m.w + breit) / 2, b, false);
    }

    @Override void taste(int code, int zeichen) {
        if (code == KeyEvent.KEYCODE_DPAD_UP) teil.rolle.um(-50);
        else if (code == KeyEvent.KEYCODE_DPAD_DOWN) teil.rolle.um(50);
        else if (code == KeyEvent.KEYCODE_DPAD_CENTER) a.menues.chatSchreiben("", "");
    }
}
