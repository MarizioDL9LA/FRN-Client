package de.dl9la.frn;

import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;

import java.util.ArrayList;
import java.util.List;

/** Zeichenhilfen. Alle Masse in Einheiten; die Leinwand ist passend zum Bildschirm vergroessert. */
final class Maler {
    /** Flaeche, die auf Beruehrung reagiert. */
    static class Zone {
        final RectF r = new RectF();
        float rund = 12;

        void runter() { }

        void getippt() { }

        void losgelassen() { }

        boolean haelt() {                            // true = Wischen bricht nicht ab (Sprechtaste)
            return false;
        }
    }

    /** Merkt sich, wie weit ein Bereich gerollt ist. */
    static final class Rolle {
        float y, max;
        final RectF r = new RectF();
        boolean amEnde;                              // beim Wachsen unten bleiben (Chat)

        void um(float d) {
            y = Math.max(0, Math.min(max, y + d));
        }
    }

    final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
    final List<Zone> zonen = new ArrayList<Zone>();
    final List<Rolle> rollen = new ArrayList<Rolle>();
    Canvas c;
    Farben f;
    float w, h;
    boolean klein;                                   // P50 und aehnliche: kleiner Bildschirm, Tastenbedienung
    boolean fokus;                                   // Auswahlrahmen zeigen
    private RectF grenze;
    private static final Typeface FETT = Typeface.create("sans-serif-medium", Typeface.BOLD),
            NORMAL = Typeface.create("sans-serif", Typeface.NORMAL);

    void beginne(Canvas c, float w, float h) {
        this.c = c;
        this.w = w;
        this.h = h;
        zonen.clear();
        rollen.clear();
        grenze = null;
        p.setColor(0xff000000);                      // sonst bleibt die Deckkraft des letzten Pinsels
        p.setShader(new LinearGradient(0, 0, 0, h, Farben.misch(f.hintergrund, f.flaeche, .55f),
                Farben.misch(f.hintergrund, f.hell ? 0xffffffff : 0xff000000, .12f), Shader.TileMode.CLAMP));
        p.setStyle(Paint.Style.FILL);
        c.drawRect(0, 0, w, h, p);
        p.setShader(null);
    }

    // ------------------------------------------------------------ Flaechen
    void flaeche(float l, float t, float r, float b, float rund, int farbe) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(farbe);
        c.drawRoundRect(l, t, r, b, rund, rund, p);
    }

    void verlauf(float l, float t, float r, float b, float rund, int oben, int unten) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(0xff000000);
        p.setShader(new LinearGradient(l, t, l + (r - l) * .35f, b, oben, unten, Shader.TileMode.CLAMP));
        c.drawRoundRect(l, t, r, b, rund, rund, p);
        p.setShader(null);
    }

    void rahmen(float l, float t, float r, float b, float rund, int farbe, float dick) {
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(dick);
        p.setColor(farbe);
        c.drawRoundRect(l + dick / 2, t + dick / 2, r - dick / 2, b - dick / 2, rund, rund, p);
        p.setStyle(Paint.Style.FILL);
    }

    void karte(float l, float t, float r, float b, float rund) {
        verlauf(l, t, r, b, rund, Farben.misch(f.flaeche, f.feld, .7f), f.flaeche);
        rahmen(l, t, r, b, rund, f.rand, 1);
    }

    /** Hervorgehobene Karte (Auswahl). */
    void auswahl(float l, float t, float r, float b, float rund) {
        verlauf(l, t, r, b, rund, Farben.misch(f.markierung, f.akzent, .18f), f.markierung);
        rahmen(l, t, r, b, rund, f.akzent, klein ? 2 : 1.5f);
    }

    void schein(float x, float y, float radius, int farbe) {
        p.setColor(0xff000000);
        p.setShader(new RadialGradient(x, y, radius, new int[]{farbe, farbe, farbe & 0xffffff},
                new float[]{0, .55f, 1}, Shader.TileMode.CLAMP));
        c.drawCircle(x, y, radius, p);
        p.setShader(null);
    }

    void kreis(float x, float y, float radius, int farbe) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(farbe);
        c.drawCircle(x, y, radius, p);
    }

    void pegel(float l, float t, float r, float b, float db, int leer) {
        float rund = (b - t) / 2, a = Math.max(0, Math.min(1, (db + 50) / 50));
        flaeche(l, t, r, b, rund, leer);
        if (a < .02f) return;
        int farbe = db >= -3 ? 0xffe5534b : db >= -12 ? 0xffd4a72c : 0xff3fb950;
        flaeche(l, t, Math.max(l + 2 * rund, l + (r - l) * a), b, rund, farbe);
    }

    // ------------------------------------------------------------ Text
    static final int LINKS = 0, MITTE = 1, RECHTS = 2;

    float breite(String t, float gr, boolean fett) {
        p.setTypeface(fett ? FETT : NORMAL);
        p.setTextSize(gr);
        return p.measureText(t);
    }

    /** Eine Zeile, senkrecht um y zentriert, bei Platzmangel mit "…" gekuerzt. Gibt die Breite zurueck. */
    float text(String t, float x, float y, float gr, int farbe, boolean fett, int lage, float platz) {
        float b = breite(t, gr, fett);
        if (b > platz) {
            int n = p.breakText(t, true, Math.max(0, platz - p.measureText("…")), null);
            t = t.substring(0, n).trim() + "…";
            b = p.measureText(t);
        }
        p.setStyle(Paint.Style.FILL);
        p.setColor(farbe);
        Paint.FontMetrics m = p.getFontMetrics();
        c.drawText(t, lage == LINKS ? x : lage == MITTE ? x - b / 2 : x - b, y - (m.ascent + m.descent) / 2, p);
        return b;
    }

    /** Text so gross wie moeglich (hoechstens gr), damit er ohne Kuerzen in den Platz passt. */
    void textPassend(String t, float x, float y, float gr, float mindestens, int farbe, int lage, float platz) {
        while (gr > mindestens && breite(t, gr, true) > platz) gr -= 1;
        text(t, x, y, gr, farbe, true, lage, platz);
    }

    List<String> umbruch(String t, float gr, boolean fett, float platz) {
        List<String> l = new ArrayList<String>();
        breite("", gr, fett);
        for (String absatz : t.split("\n", -1)) {
            String rest = absatz;
            do {
                int n = p.breakText(rest, true, platz, null);
                if (n < rest.length()) {
                    int leer = rest.lastIndexOf(' ', n);
                    if (leer > 0) n = leer + 1;
                }
                n = Math.max(n, Math.min(1, rest.length()));
                l.add(rest.substring(0, n).trim());
                rest = rest.substring(n);
            } while (!rest.isEmpty());
        }
        return l;
    }

    // ------------------------------------------------------------ Beruehren und Rollen
    void zone(float l, float t, float r, float b, Zone z) {
        z.r.set(l, t, r, b);
        if (grenze != null && !z.r.intersect(grenze)) return;
        zonen.add(z);
    }

    void zone(float l, float t, float r, float b, final Runnable a) {
        zone(l, t, r, b, new Zone() {
            @Override void getippt() {
                a.run();
            }
        });
    }

    /** Beginnt einen rollbaren Bereich; danach um -rolle.y versetzt zeichnen. */
    void rolleAuf(Rolle ro, float l, float t, float r, float b, float inhalt) {
        float neu = Math.max(0, inhalt - (b - t));
        if (ro.amEnde && (ro.y >= ro.max - 1 || ro.max == 0)) ro.y = neu;
        ro.max = neu;
        ro.um(0);
        ro.r.set(l, t, r, b);
        rollen.add(ro);
        grenze = ro.r;
        c.save();
        c.clipRect(l, t, r, b);
    }

    void rolleZu(Rolle ro) {
        c.restore();
        grenze = null;
        if (ro.max <= 0) return;                     // schmaler Rollbalken
        float hoehe = ro.r.height(), g = Math.max(14, hoehe * hoehe / (hoehe + ro.max));
        float t = ro.r.top + (hoehe - g) * ro.y / ro.max;
        flaeche(ro.r.right - 3, t, ro.r.right, t + g, 1.5f, Farben.alpha(f.gedimmt, .6f));
    }

    // ------------------------------------------------------------ Symbole (g = Kantenlaenge)
    private void strich(int farbe, float dick) {
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(dick);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStrokeJoin(Paint.Join.ROUND);
        p.setColor(farbe);
    }

    static final int S_MENUE = 0, S_ZURUECK = 1, S_CHAT = 2, S_RAUM = 3, S_MIKRO = 4, S_VOR = 5, S_WELT = 6;

    void symbol(int art, float x, float y, float g, int farbe) {
        float d = g / 11;
        strich(farbe, d);
        float a = g / 2;
        Path w = new Path();
        switch (art) {
            case S_MENUE:
                for (int i = -1; i <= 1; i++) c.drawLine(x - a * .75f, y + i * a * .55f, x + a * .75f, y + i * a * .55f, p);
                break;
            case S_ZURUECK:
                w.moveTo(x + a * .3f, y - a * .65f);
                w.lineTo(x - a * .35f, y);
                w.lineTo(x + a * .3f, y + a * .65f);
                c.drawPath(w, p);
                break;
            case S_WELT: {
                float r = a * .88f;
                c.drawCircle(x, y, r, p);
                c.drawOval(new RectF(x - r * .45f, y - r, x + r * .45f, y + r), p);
                c.drawLine(x - r, y, x + r, y, p);
                break;
            }
            case S_VOR:
                w.moveTo(x - a * .3f, y - a * .55f);
                w.lineTo(x + a * .25f, y);
                w.lineTo(x - a * .3f, y + a * .55f);
                c.drawPath(w, p);
                break;
            case S_CHAT:
                c.drawRoundRect(x - a * .85f, y - a * .75f, x + a * .85f, y + a * .4f, a * .3f, a * .3f, p);
                w.moveTo(x - a * .4f, y + a * .4f);
                w.lineTo(x - a * .45f, y + a * .85f);
                w.lineTo(x + a * .05f, y + a * .4f);
                c.drawPath(w, p);
                break;
            case S_RAUM:                             // Sendemast mit Wellen
                c.drawLine(x, y - a * .15f, x, y + a * .85f, p);
                c.drawLine(x - a * .4f, y + a * .85f, x + a * .4f, y + a * .85f, p);
                for (int i = 1; i <= 2; i++) {
                    float r = a * (.2f + .3f * i);
                    RectF o = new RectF(x - r, y - a * .2f - r, x + r, y - a * .2f + r);
                    c.drawArc(o, -45, 90, false, p);
                    c.drawArc(o, 135, 90, false, p);
                }
                kreis(x, y - a * .2f, a * .15f, farbe);
                break;
            case S_MIKRO:
                p.setStyle(Paint.Style.FILL);
                c.drawRoundRect(x - a * .32f, y - a * .9f, x + a * .32f, y + a * .2f, a * .32f, a * .32f, p);
                strich(farbe, d);
                c.drawArc(new RectF(x - a * .6f, y - a * .65f, x + a * .6f, y + a * .5f), 0, 180, false, p);
                c.drawLine(x, y + a * .5f, x, y + a * .85f, p);
                c.drawLine(x - a * .3f, y + a * .85f, x + a * .3f, y + a * .85f, p);
                break;
            default:
        }
        p.setStyle(Paint.Style.FILL);
    }

    /** Teilnehmer-Symbol: 0 PC, 1 Gateway, 2 Crosslink, 3 Parrot. */
    void teilnehmer(int art, float x, float y, float g, int farbe, boolean verboten) {
        c.save();
        c.translate(x - g / 2, y - g / 2);
        c.scale(g / 18, g / 18);
        int dunkel = 0x5a000000;
        if (art == 0) {
            flaeche(2, 3, 16, 12, 2, farbe);
            flaeche(4, 5, 14, 10, .5f, dunkel);
            flaeche(8, 12, 10, 14, 0, farbe);
            flaeche(5, 14, 13, 16, 1, farbe);
        } else if (art == 1) {
            flaeche(6, 1, 8, 8, 1, farbe);
            flaeche(5, 6, 13, 17, 2, farbe);
            flaeche(7, 8, 11, 11, .5f, dunkel);
        } else if (art == 2) {
            flaeche(1, 6, 7, 16, 1, farbe);
            flaeche(11, 6, 17, 16, 1, farbe);
            flaeche(2, 2, 3, 6, 0, farbe);
            flaeche(15, 2, 16, 6, 0, farbe);
            flaeche(7, 10, 11, 12, 0, farbe);
        } else {
            flaeche(1, 2, 17, 13, 4, farbe);
            Path w = new Path();
            w.moveTo(5, 12);
            w.lineTo(9, 12);
            w.lineTo(4, 17);
            w.close();
            c.drawPath(w, p);
        }
        if (verboten) {
            strich(0xffe5534b, 2.2f);
            c.drawCircle(9, 9, 7, p);
            c.drawLine(4.5f, 4.5f, 13.5f, 13.5f, p);
            p.setStyle(Paint.Style.FILL);
        }
        c.restore();
    }
}
