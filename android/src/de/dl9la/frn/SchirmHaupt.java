package de.dl9la.frn;

import android.os.SystemClock;
import android.view.KeyEvent;

import java.util.List;
import java.util.Map;

/** Hauptansicht: klein (P50), hochkant (Handy, Tablet) und quer (Tablet mit drei Spalten, Handy mit zwei). */
final class SchirmHaupt extends Schirm {
    static final int HALTEN = 10;                    // Sekunden bis zum Speichern, wie im PC-Client
    private final Maler.Rolle leute = new Maler.Rolle(), raumRolle = new Maler.Rolle();
    private final ChatTeil chat = new ChatTeil();

    @Override void zeichne(Maler m) {
        if (m.klein) klein(m);
        else if (m.w > m.h * 1.15f && m.w >= 600) quer(m);
        else hoch(m);
    }

    private Runnable oeffne(final Schirm s) {
        return new Runnable() {
            public void run() {
                a.oeffne(s);
            }
        };
    }

    private Ziel ziel() {
        return k.ziel != null ? k.ziel : k.einst.ziel();
    }

    private int punkt() {
        switch (k.zustand) {
            case AN: return k.status() == 0 ? Farben.GRUEN : k.status() == 1 ? Farben.GELB : Farben.GRAU;
            case AUS: return Farben.GRAU;
            default: return Farben.GELB;
        }
    }

    // ============================================================ P50
    private void klein(Maler m) {
        Farben f = m.f;
        Ziel z = ziel();
        int st = Math.min(2, k.status());
        m.kreis(12, 14, 4.5f, punkt());
        m.text(z.server, 22, 14, 12.5f, f.gedimmt, false, Maler.LINKS, m.w - 22 - 58);
        m.flaeche(m.w - 47, 5, m.w - 5, 23, 9, f.feld);
        m.text(new String[]{"QRV", "QRL", "QRT"}[st], m.w - 26, 14, 11,
                st == 0 ? f.akzent : st == 1 ? f.hell ? 0xff9a6700 : Farben.GELB : f.gedimmt, true, Maler.MITTE, 40);
        boolean breit = m.w > m.h;
        float unten = 28 + (breit ? 84 : 96);
        funk(m, 5, 28, m.w - 5, unten);
        float fuss = fuss(m, Texte.t("Menü"), k.ungelesen > 0 ? k.ungelesen + Texte.t(" Chat")
                : k.verbunden() ? k.teilnehmer.size() + Texte.t(" da") : "", Texte.t("Beenden"));
        m.zone(0, m.h - fuss, m.w / 2, m.h, oeffne(a.menues.hauptmenue()));
        m.zone(m.w / 2, m.h - fuss, m.w, m.h, oeffne(a.menues.ende()));
        teilnehmer(m, 5, unten + 4, m.w - 5, m.h - fuss - 2);
    }

    // ============================================================ Funkanzeige (RX gruen, TX rot)
    private void funk(Maler m, float l, float t, float r, float b) {
        Farben f = m.f;
        boolean kl = m.klein, rx = k.sprecher != null, tx = k.fragt;
        float in = kl ? 9 : 18, rund = kl ? 9 : 20, h = b - t, g1 = kl ? 11 : 14, platz = r - l - 2 * in;
        String art, gross, unter;
        int hell = 0xffffffff, matt = 0xd8ffffff;
        float db = -60;
        if (k.gewaehlt != null) {
            m.verlauf(l, t, r, b, rund, f.akzent, f.akzent2);
            hell = f.akzentText;
            matt = Farben.alpha(hell, .85f);
            art = Texte.t("WECHSLE ZU");
            gross = k.gewaehlt.raum;
            unter = k.gewaehlt.wo();
            for (int n = Einst.PLAETZE; n >= 1; n--)
                if (k.gewaehlt.equals(k.einst.platz(n))) unter = Texte.t("Speicher ") + n + "  ·  " + k.gewaehlt.wo();
        } else if (tx) {
            int rest = k.restSekunden();
            boolean blink = k.sendet && rest <= 10 && SystemClock.elapsedRealtime() / 400 % 2 == 0;
            m.verlauf(l, t, r, b, rund, blink ? 0xffff6b4a : f.senden, Farben.misch(f.senden, 0xff000000, .42f));
            art = "TX";
            gross = k.sendet ? Texte.t("Du sendest") : Texte.t("Bitte warten …");
            unter = k.sendet ? Texte.t("noch ") + String.format(java.util.Locale.ROOT, "%d:%02d", rest / 60, rest % 60)
                    : Texte.t("Frage Sendeerlaubnis an");
            db = k.ton.pegelTx;
        } else if (rx) {
            m.verlauf(l, t, r, b, rund, f.sprechen, Farben.misch(f.sprechen, 0xff000000, .45f));
            art = "RX";
            gross = k.sprecher;
            unter = k.sprecherOrt;
            db = k.ton.pegelRx;
        } else {
            m.karte(l, t, r, b, rund);
            hell = f.text;
            matt = f.gedimmt;
            art = k.verbunden() ? Texte.t("BEREIT") : k.getrennt() ? Texte.t("GETRENNT") : Texte.t("VERBINDE");
            gross = k.verbunden() ? ziel().raum : k.getrennt() ? Texte.t("Nicht verbunden") : Texte.t("Bitte warten …");
            unter = k.verbunden() ? k.zuletzt.isEmpty() ? k.teilnehmer.size() + Texte.t(" Teilnehmer im Raum")
                    : Texte.t("Zuletzt ") + k.zuletzt
                    : k.getrennt() && k.meldung.equals(Texte.t("Nicht verbunden")) ? m.klein ? ziel().raum : Texte.t("Zum Starten „Verbinden“ antippen") : k.meldung;
        }
        if (!k.kurz.isEmpty() && !tx) {
            unter = k.kurz;
            matt = rx ? hell : Farben.GELB;
            if (f.hell && !rx) matt = 0xff9a6700;
        }
        float y1 = t + h * (kl ? .15f : .19f);
        m.text(art, l + in, y1, g1, matt, true, Maler.LINKS, platz * .6f);
        m.text(Kern.uhr("HH:mm:ss"), r - in, y1, g1, matt, false, Maler.RECHTS, platz * .4f);
        if (kl) {                                    // mittig, links und rechts die Pfeile fuer den Raumwechsel
            float x = (l + r) / 2;
            boolean pfeile = !tx && !rx && !k.wechselGesperrt();
            if (pfeile) {
                pfeil(m, l + in + 9, t + h * .45f, -1, k.gewaehlt != null ? hell : f.akzent);
                pfeil(m, r - in - 9, t + h * .45f, 1, k.gewaehlt != null ? hell : f.akzent);
            }
            m.textPassend(gross, x, t + h * .45f, 25, 13, hell, Maler.MITTE, platz - (pfeile ? 52 : 0));
            m.text(unter, x, t + h * .72f, 12.5f, matt, false, Maler.MITTE, platz);
        } else {
            m.textPassend(gross, l + in, t + h * .45f, 30, 18, hell, Maler.LINKS, platz);
            m.text(unter, l + in, t + h * .72f, 16, matt, false, Maler.LINKS, platz);
        }
        m.pegel(l + in, b - h * .115f, r - in, b - h * .115f + (kl ? 4 : 6), db,
                rx || tx || k.gewaehlt != null ? 0x40000000 : f.hell ? f.rand : 0x50000000);
        if (rx || tx) a.bewegt();
    }

    private void pfeil(Maler m, float x, float y, final int wohin, int farbe) {
        m.kreis(x, y, 11, Farben.alpha(farbe, .16f));
        m.symbol(wohin < 0 ? Maler.S_ZURUECK : Maler.S_VOR, x, y, 14, farbe);
        m.zone(x - 16, y - 20, x + 16, y + 20, new Runnable() {
            public void run() {
                k.drehe(wohin);
            }
        });
    }

    // ============================================================ Teilnehmer
    private void teilnehmer(Maler m, float l, float t, float r, float b) {
        List<Map<String, String>> liste = k.teilnehmer;
        Farben f = m.f;
        boolean kl = m.klein;
        float zh = kl ? 25 : 58, ab = kl ? 3 : 8;
        if (liste.isEmpty()) {
            if (kl && !k.verbunden()) {
                float mitte = (t + b) / 2;
                boolean bild = b - t > 90;
                if (bild) m.symbol(Maler.S_RAUM, (l + r) / 2, mitte - 20, 46, f.rand);
                m.text(k.getrennt() ? Texte.t("Menü › Verbinden") : Texte.t("Einen Moment …"), (l + r) / 2,
                        bild ? mitte + 24 : mitte, 14, f.gedimmt, false, Maler.MITTE, r - l);
            } else if (!k.verbunden()) {
                m.symbol(Maler.S_RAUM, (l + r) / 2, (t + b) / 2 - 24, 54, f.rand);
                m.text(k.getrennt() ? Texte.t("Verbinden, um Teilnehmer zu sehen") : Texte.t("Einen Moment …"), (l + r) / 2,
                        (t + b) / 2 + 26, 15, f.gedimmt, false, Maler.MITTE, r - l);
            }
            return;
        }
        m.rolleAuf(leute, l, t, r, b, liste.size() * (zh + ab));
        float y = t - leute.y;
        for (final Map<String, String> x : liste) {
            if (y + zh > t && y < b) {
                boolean spricht = k.sprecher != null && (k.sprecherId.isEmpty() ? Kern.feld(x, "ON").equals(k.sprecher)
                        : k.sprecherId.equals(x.get("ID"))) || k.sendet && k.ich(x);
                float rund = kl ? 6 : 14, my = y + zh / 2;
                if (spricht) {
                    m.verlauf(l, y, r, y + zh, rund, Farben.misch(f.flaeche, k.sendet ? f.senden : f.sprechen, .5f),
                            Farben.misch(f.flaeche, k.sendet ? f.senden : f.sprechen, .25f));
                    m.rahmen(l, y, r, y + zh, rund, k.sendet ? f.senden : f.sprechen, 1.5f);
                } else {
                    m.karte(l, y, r, y + zh, rund);
                }
                int s = Kern.statusVon(x);
                int farbe = spricht ? Farben.ROT : s >= 2 ? Farben.GRAU : s == 1 ? Farben.GELB : Farben.GRUEN;
                m.teilnehmer(Kern.art(x), l + (kl ? 14 : 28), my, kl ? 14 : 26, farbe, Kern.darfNicht(x));
                float tx = l + (kl ? 26 : 54), platz = r - tx - (kl ? 6 : 14);
                boolean ich = k.ich(x);
                if (kl) {
                    float w = m.text(Kern.feld(x, "ON"), tx, my, 13.5f, f.text, ich || spricht, Maler.LINKS, platz);
                    if (platz - w > 60) m.text(Kern.feld(x, "CT"), r - 6, my, 11, f.gedimmt, false, Maler.RECHTS,
                            platz - w - 10);
                } else {
                    String art = Kern.art(x) == 0 ? "" : Kern.feld(x, "BC");
                    float w = art.isEmpty() ? 0 : m.text(art, r - 14, my - 11, 13, f.akzent, false, Maler.RECHTS,
                            platz * .4f) + 8;
                    m.text(Kern.feld(x, "ON") + (ich ? Texte.t(" (du)") : ""), tx, my - 11, 17, f.text, true, Maler.LINKS, platz - w);
                    String unter = Kern.feld(x, "CT"), d = Kern.feld(x, "DS");
                    m.text(unter + (unter.isEmpty() || d.isEmpty() ? "" : "  ·  ") + d, tx, my + 13, 13, f.gedimmt, false,
                            Maler.LINKS, platz);
                }
                m.zone(l, y, r, y + zh, new Runnable() {
                    public void run() {
                        a.oeffne(a.menues.teilnehmer(x));
                    }
                });
            }
            y += zh + ab;
        }
        m.rolleZu(leute);
    }

    // ============================================================ Touch-Geraete
    private void kopfzeile(Maler m, float l, float r, float h) {
        Farben f = m.f;
        final Ziel z = ziel();
        m.symbol(Maler.S_MENUE, l + 28, h / 2, 24, f.text);
        m.zone(l, 0, l + 56, h, oeffne(a.menues.hauptmenue()));
        String[] s = {"QRV", "QRL", "QRT"};
        int st = Math.min(2, k.status());
        float sb = 66, sx = r - 14 - sb;
        m.flaeche(sx, h / 2 - 16, r - 14, h / 2 + 16, 16, f.feld);
        m.rahmen(sx, h / 2 - 16, r - 14, h / 2 + 16, 16, f.rand, 1);
        m.kreis(sx + 15, h / 2, 5, st == 0 ? Farben.GRUEN : st == 1 ? Farben.GELB : Farben.GRAU);
        m.text(s[st], sx + 26, h / 2, 14, f.text, true, Maler.LINKS, 40);
        m.zone(sx - 6, 0, r, h, oeffne(a.menues.status()));
        float x = l + 60, platz = sx - x - 10;
        float b = m.text(z.raum, x, h / 2 - 9, 19, f.text, true, Maler.LINKS, platz - 18);
        m.symbol(Maler.S_VOR, x + b + 12, h / 2 - 8, 14, f.gedimmt);
        m.kreis(x + 4, h / 2 + 13, 4, punkt());
        m.text(z.server, x + 14, h / 2 + 13, 13, f.gedimmt, false, Maler.LINKS, platz - 14);
        m.zone(x - 4, 0, sx - 8, h, oeffne(a.menues.raeume()));
    }

    private void verbindenKnopf(Maler m, float l, float t, float r, float b) {
        boolean aus = k.getrennt();
        if (aus) m.verlauf(l, t, r, b, 14, m.f.akzent, m.f.akzent2);
        else m.karte(l, t, r, b, 14);
        m.textPassend(aus ? Texte.t("Verbinden") : k.zustand == Kern.Zustand.AN ? Texte.t("Trennen") : Texte.t("Abbrechen"), (l + r) / 2, (t + b) / 2,
                17, 11, aus ? m.f.akzentText : m.f.text, Maler.MITTE, r - l - 12);
        m.zone(l, t, r, b, new Runnable() {
            public void run() {
                a.menues.verbindenOderTrennen();
            }
        });
    }

    private void hoch(Maler m) {
        float rand = 14, ph = m.h < 560 ? 104 : 136;
        kopfzeile(m, 0, m.w, 64);
        funk(m, rand, 66, m.w - rand, 190);
        float t = 200, unten = m.h - ph - 4;
        float sp = 2 * 50;
        teilnehmer(m, rand, t, m.w - rand, unten - sp - 6);
        speicher(m, rand, unten - sp, m.w - rand, unten - 4, 3);
        // Sprechtaste, links Verbinden, rechts Chat
        float rs = ph / 2 - 10, y = m.h - ph / 2 - 2, x = m.w / 2;
        sprechtaste(m, x, y, rs);
        float seite = x - rs - 14 - rand;
        verbindenKnopf(m, rand, y - 25, rand + Math.min(seite, 150), y + 25);
        float cl = m.w - rand - Math.min(seite, 150);
        m.karte(cl, y - 25, m.w - rand, y + 25, 14);
        boolean mitBild = seite >= 84;               // schmal (grosse Schrift): nur das Wort
        if (mitBild) m.symbol(Maler.S_CHAT, (cl + m.w - rand) / 2 - 24, y, 20, m.f.text);
        m.textPassend(Texte.t("Chat"), (cl + m.w - rand) / 2 + (mitBild ? 12 : 0), y, 17, 11, m.f.text, Maler.MITTE,
                Math.min(seite - 12, 50));
        if (k.ungelesen > 0) abzeichen(m, m.w - rand - 6, y - 23);
        m.zone(cl, y - 25, m.w - rand, y + 25, oeffne(new SchirmChat()));
    }

    private void abzeichen(Maler m, float x, float y) {
        m.kreis(x, y, 11, m.f.senden);
        m.text(k.ungelesen > 9 ? "9+" : "" + k.ungelesen, x, y, 12, 0xffffffff, true, Maler.MITTE, 22);
    }

    private void quer(Maler m) {
        boolean drei = m.w >= 900 && m.h >= 480;
        float rand = 14, links = drei ? Math.min(270, m.w * .25f) : 0, rechts = drei ? Math.min(360, m.w * .3f) : Math.min(340, m.w * .42f);
        float ml = links == 0 ? 0 : links + rand, mr = m.w - rechts - rand;
        kopfzeile(m, ml, m.w, 64);
        if (drei) {                                  // links: Speicherplaetze und Raeume
            m.text(Texte.t("SPEICHERPLÄTZE"), rand + 4, 22, 13, m.f.akzent, true, Maler.LINKS, links);
            speicher(m, rand, 38, links + 4, 38 + 3 * 50, 2);
            float t = 38 + 3 * 50 + 12;
            m.text(Texte.t("RÄUME"), rand + 4, t + 8, 13, m.f.akzent, true, Maler.LINKS, links);
            raumliste(m, rand, t + 26, links + 4, m.h - 76);
            verbindenKnopf(m, rand, m.h - 66, links + 4, m.h - 14);
        }
        if (drei) {
            funk(m, ml, 70, mr, 200);
            teilnehmer(m, ml, 212, mr, m.h - 10);
            float ph = 170;
            chat.zeichne(m, a, k, mr + rand, 70, m.w - rand, m.h - ph - 8, true);
            sprechtaste(m, (mr + rand + m.w - rand) / 2, m.h - ph / 2 - 6, ph / 2 - 14);
        } else {                                     // Handy quer
            float kh = 42, cb = m.h - 8, x = mr + rand;
            teilnehmer(m, rand, 68, mr, m.h - 8);
            funk(m, x, 68, m.w - rand, 68 + Math.min(112, m.h * .3f));
            float t = 68 + Math.min(112, m.h * .3f) + 6;
            float mitte = (x + m.w - rand) / 2;
            verbindenKnopf(m, x, cb - kh, mitte - 4, cb);
            m.karte(mitte + 4, cb - kh, m.w - rand, cb, 14);
            m.text(Texte.t("Chat"), (mitte + 4 + m.w - rand) / 2, cb - kh / 2, 17, m.f.text, true, Maler.MITTE, 80);
            if (k.ungelesen > 0) abzeichen(m, m.w - rand - 6, cb - kh + 2);
            m.zone(mitte + 4, cb - kh, m.w - rand, cb, oeffne(new SchirmChat()));
            float hoehe = cb - kh - 6 - t;
            sprechtaste(m, mitte, t + hoehe / 2, hoehe / 2 - 4);
        }
    }

    private void raumliste(Maler m, float l, float t, float r, float b) {
        List<String> raeume = k.raeume;
        float zh = 46;
        m.rolleAuf(raumRolle, l, t, r, b, raeume.size() * (zh + 6));
        float y = t - raumRolle.y;
        boolean gesperrt = k.wechselGesperrt();
        final Ziel z = ziel();
        for (final String n : raeume) {
            boolean an = k.verbunden() && n.equals(z.raum);
            if (y + zh > t && y < b) {
                if (an) m.auswahl(l, y, r - 4, y + zh, 12);
                else m.karte(l, y, r - 4, y + zh, 12);
                m.text(n, l + 14, y + zh / 2, 16, gesperrt ? m.f.gedimmt : m.f.text, an, Maler.LINKS, r - l - 32);
                m.zone(l, y, r - 4, y + zh, new Runnable() {
                    public void run() {
                        a.menues.verbinde(new Ziel(z.server, z.port, n));
                    }
                });
            }
            y += zh + 6;
        }
        m.rolleZu(raumRolle);
        if (raeume.isEmpty()) m.text(Texte.t("Erscheinen nach dem Verbinden"), l + 4, t + 14, 13, m.f.gedimmt, false, Maler.LINKS, r - l);
    }

    // ============================================================ Sprechtaste auf dem Bildschirm
    private void sprechtaste(Maler m, float x, float y, float radius) {
        Farben f = m.f;
        boolean kann = k.verbunden() && k.status() == 0;
        int farbe = !kann ? f.rand : k.fragt ? f.senden : f.sprechen;
        if (k.fragt) {
            float puls = (float) Math.sin(SystemClock.elapsedRealtime() / 220.0) * 3;
            m.schein(x, y, radius + 10 + puls, Farben.alpha(farbe, .35f));
        }
        m.verlauf(x - radius, y - radius, x + radius, y + radius, radius, Farben.misch(farbe, 0xffffffff, .16f),
                Farben.misch(farbe, 0xff000000, .3f));
        m.rahmen(x - radius, y - radius, x + radius, y + radius, radius, Farben.misch(farbe, 0xffffffff, .35f), 2);
        int hell = kann ? 0xffffffff : f.gedimmt;
        m.symbol(Maler.S_MIKRO, x, y - radius * .22f, radius * .72f, hell);
        String t = k.sendet ? String.format(java.util.Locale.ROOT, "%d:%02d", k.restSekunden() / 60, k.restSekunden() % 60)
                : k.fragt ? Texte.t("Warte …") : Texte.t("SPRECHEN");
        m.textPassend(t, x, y + radius * .5f, radius * .27f, 8, hell, Maler.MITTE, radius * 1.45f);
        Maler.Zone z = new Maler.Zone() {
            @Override void runter() {
                k.ptt(true);
            }

            @Override void losgelassen() {
                k.ptt(false);
            }

            @Override boolean haelt() {
                return true;
            }
        };
        z.rund = radius;
        m.zone(x - radius, y - radius, x + radius, y + radius, z);
    }

    // ============================================================ Speicherplaetze
    private int haeltPlatz;
    private long haeltSeit;

    private void speicher(Maler m, float l, float t, float r, float b, int spalten) {
        Farben f = m.f;
        int reihen = Einst.PLAETZE / spalten;
        float g = 6, bw = (r - l - g * (spalten - 1)) / spalten, bh = (b - t - g * (reihen - 1)) / reihen;
        boolean gesperrt = k.wechselGesperrt();
        for (int i = 0; i < Einst.PLAETZE; i++) {
            final int n = i + 1;
            final Ziel z = k.einst.platz(n);
            float x = l + i % spalten * (bw + g), y = t + i / spalten * (bh + g);
            boolean an = z != null && k.verbunden() && z.equals(k.ziel);
            String name = z == null ? Texte.t("Speicher ") + n : k.einst.platzName(n);
            if (an) m.verlauf(x, y, x + bw, y + bh, 11, f.akzent, f.akzent2);
            else if (z != null) m.verlauf(x, y, x + bw, y + bh, 11, Farben.misch(f.flaeche, f.akzent, .34f),
                    Farben.misch(f.flaeche, f.akzent, .14f));
            else m.rahmen(x, y, x + bw, y + bh, 11, f.rand, 1);
            boolean haelt = false;
            if (haeltPlatz == n) {
                long d = SystemClock.elapsedRealtime() - haeltSeit;
                if (d > 1000) {
                    haelt = true;
                    name = Texte.t("Speichern in ") + Math.max(1, HALTEN - d / 1000) + " s";
                    m.flaeche(x, y, x + bw * Math.min(1, d / (HALTEN * 1000f)), y + bh, 11, Farben.alpha(f.akzent, .4f));
                }
                if (d > HALTEN * 1000L) {
                    haeltPlatz = 0;
                    k.einst.platzSetzen(n, ziel());
                    k.meldeKurz(Texte.t("Speicher ") + n + ": " + ziel().raum + ", " + ziel().wo() + Texte.t(" gespeichert"));
                    k.spiele("quittung");
                }
                a.bewegt();
            }
            boolean zwei = z != null && !haelt;      // mit Server, denn Raeume heissen auf mehreren Servern gleich
            int farbe = an ? f.akzentText : z == null || gesperrt ? f.gedimmt : f.text;
            m.textPassend(name, x + bw / 2, y + bh / 2 - (zwei ? 8 : 0), 14, 11, farbe, Maler.MITTE, bw - 10);
            if (zwei) m.text(z.wo(), x + bw / 2, y + bh / 2 + 9, Math.max(9, Math.min(11.5f, 11.5f * (bw - 8)
                    / m.breite(z.wo(), 11.5f, false))), an ? Farben.alpha(farbe, .85f) : f.gedimmt, false, Maler.MITTE, bw - 8);
            m.zone(x, y, x + bw, y + bh, new Maler.Zone() {
                @Override void runter() {
                    haeltPlatz = n;
                    haeltSeit = SystemClock.elapsedRealtime();
                }

                @Override void getippt() {
                    if (haeltPlatz != n || SystemClock.elapsedRealtime() - haeltSeit > 1000) return;
                    if (z == null) k.meldeKurz(Texte.t("Leer. ") + HALTEN + Texte.t(" Sekunden halten = diesen Raum speichern"));
                    else a.menues.verbinde(z);
                }

                @Override void losgelassen() {
                    haeltPlatz = 0;
                }
            });
        }
    }

    // ============================================================ Tasten
    @Override void taste(int code, int zeichen) {
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_CENTER: case KeyEvent.KEYCODE_MENU:
                a.oeffne(a.menues.hauptmenue());
                break;
            case KeyEvent.KEYCODE_DPAD_UP: leute.um(-56); break;
            case KeyEvent.KEYCODE_DPAD_DOWN: leute.um(56); break;
            case KeyEvent.KEYCODE_DPAD_LEFT: k.drehe(-1); break;
            case KeyEvent.KEYCODE_DPAD_RIGHT: k.drehe(1); break;
            default:
        }
    }

    @Override boolean zurueck() {
        if (a.maler.klein) {                         // Funkgeraet: fragen, ob beenden oder weiter mithoeren
            a.oeffne(a.menues.ende());
            return true;
        }
        a.moveTaskToBack(true);                      // Verbindung bleibt bestehen
        return true;
    }
}
