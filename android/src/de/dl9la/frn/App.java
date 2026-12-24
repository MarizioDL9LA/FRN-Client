package de.dl9la.frn;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Canvas;
import android.media.AudioManager;
import android.os.Bundle;
import android.os.SystemClock;
import android.text.InputFilter;
import android.text.InputType;
import android.text.Spanned;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.VelocityTracker;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.WindowManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.OverScroller;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;

/** Das einzige Fenster der App. Zeichnet die oberste Seite des Stapels und verteilt Tasten und Beruehrungen. */
public class App extends Activity implements Kern.Beobachter {
    Kern kern;
    Menues menues;
    final Maler maler = new Maler();
    boolean sichtbar;
    private final List<Schirm> stapel = new ArrayList<Schirm>();
    private Flaeche flaeche;
    private float einheit = 1;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        kern = Kern.hole(this);
        menues = new Menues(this, kern);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        flaeche = new Flaeche();
        setContentView(flaeche);
        maler.fokus = getResources().getConfiguration().touchscreen == Configuration.TOUCHSCREEN_NOTOUCH;
        farbenNeu();
        kern.beobachter = this;
        oeffne(new SchirmHaupt());
        if (b != null) return;                       // nur nach Drehung oder Rueckkehr: nichts von selbst starten
        List<String> fehlt = new ArrayList<String>();
        fehlt.add(Manifest.permission.RECORD_AUDIO);
        if (checkSelfPermission(fehlt.get(0)) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(fehlt.toArray(new String[0]), 1);
        else ersterStart();
    }

    @Override public void onRequestPermissionsResult(int nr, String[] p, int[] r) {
        if (r.length > 0 && r[0] != PackageManager.PERMISSION_GRANTED)
            hinweis(Texte.t("Mikrofon"), Texte.t("Ohne Mikrofon kannst du nur zuhören. Erlauben kannst du es später in den "
                    + "Android-Einstellungen unter Apps › FRN-Client › Berechtigungen."));
        ersterStart();
    }

    private void ersterStart() {
        Einst e = kern.einst;
        if (!e.zugangKomplett()) {
            oeffne(menues.zugang());
            oeffne(new SchirmFrage(Texte.t("Willkommen!"), Texte.t("Trage zuerst deine FRN-Zugangsdaten ein.\n\nNoch kein Passwort? Dann alles "
                    + "andere ausfüllen und unten „Passwort anfordern“ wählen. Es kommt per E-Mail."), "", null));
        } else {
            if (e.an("auto_verbinden") && kern.getrennt()) kern.verbinde(e.ziel());
            einmalFragen();
        }
        menues.updateSuchen(false);                  // immer; wer nichts installieren will, geht zurueck
    }

    /** Nach dem Einrichten, zurueck auf der Hauptseite: je einmal Sprechtaste und Dauerbetrieb anbieten. */
    private void einmalFragen() {
        kern.haupt.removeCallbacks(fragen);
        kern.haupt.postDelayed(fragen, 600);
    }

    private final Runnable fragen = new Runnable() {
        @Override public void run() {
            Einst e = kern.einst;
            if (stapel.size() != 1 || !sichtbar || !e.zugangKomplett()) return;
            if (maler.klein && e.s("taste_ptt").isEmpty() && !e.an("ptt_gefragt")) {
                e.setze("ptt_gefragt", "1");
                oeffne(new SchirmFrage(Texte.t("Sprechtaste"), Texte.t("Zum Schluss muss die App deine Sprechtaste (PTT) kennenlernen. "
                        + "Das dauert nur einen Moment."), Texte.t("Anlernen"), new Runnable() {
                    public void run() {
                        menues.anlernen(Texte.t("Sprechtaste anlernen"), "taste_ptt");
                    }
                }));
            } else if (!e.an("akku_gefragt")) {
                e.setze("akku_gefragt", "1");
                menues.akkuFragen();
            }
        }
    };

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        if (!"installiert".equals(i.getAction())) return;
        int s = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (s == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent f = i.getParcelableExtra(Intent.EXTRA_INTENT);
            if (f != null) starte(f);
        } else if (s != PackageInstaller.STATUS_SUCCESS && s != PackageInstaller.STATUS_FAILURE_ABORTED) {
            abgelehnt = String.valueOf(i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
            installerOeffnen();                      // dann eben ueber den Installer des Geraets
        }
    }

    private boolean installerGleich, installerOffen;
    private String abgelehnt = "";

    /** Das geladene Update dem Installer des Geraets geben. Aus dem Hintergrund darf man nichts oeffnen, dann spaeter. */
    void installerOeffnen() {
        installerGleich = !sichtbar;
        if (installerGleich) return;
        try {
            startActivity(UpdateDatei.installer(this));
            installerOffen = true;
        } catch (RuntimeException e) {               // kein Installer da
            nichtInstalliert();
        }
    }

    /** Wer hier noch ankommt, laeuft weiter mit der alten Version: abgebrochen oder abgelehnt. */
    private void nichtInstalliert() {
        menues.downloadSeite(Texte.t("Die neue Version wurde nicht installiert.") + (abgelehnt.isEmpty() ? "" : "\n\n" + abgelehnt));
        abgelehnt = "";
    }

    @Override protected void onResume() {
        super.onResume();
        sichtbar = true;
        kern.beobachter = this;
        String t = kern.hintergrundFehlerAbholen();
        if (t != null) hinweis(Texte.t("Hinweis"), t);
        bedient = SystemClock.elapsedRealtime();
        kern.haupt.removeCallbacks(ruhe);
        ruhe.run();
        TastenDienst.symbolWeg(kern);
        if (installerGleich) {
            installerOeffnen();
        } else if (installerOffen) {
            installerOffen = false;
            nichtInstalliert();
        }
        flaeche.invalidate();
    }

    @Override protected void onPause() {
        super.onPause();
        sichtbar = false;
        kern.haupt.removeCallbacks(ruhe);
        schwarz(false);
    }

    // ============================================================ Abdunkeln statt ausschalten
    /** Ab Werk auf Funkgeraeten an, auf Handy und Tablet aus. */
    boolean abdunkeln() {
        String s = kern.einst.s("abdunkeln");
        return s.isEmpty() ? maler.klein : s.equals("1");
    }

    private long bedient;
    private int weckTaste = -1;                      // hat nur den Bildschirm geweckt
    private boolean schwarz;

    /** Manche Geraete sperren ihre Tasten, sobald der Bildschirm aus ist. Dann bleibt er an, aber ganz schwarz. */
    private final Runnable ruhe = new Runnable() {
        @Override public void run() {
            boolean will = abdunkeln() && !kern.getrennt();
            if (kern.fragt) bedient = SystemClock.elapsedRealtime();
            if (will) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            schwarz(will && SystemClock.elapsedRealtime() - bedient > 20000);
            kern.haupt.postDelayed(this, 1000);
        }
    };

    private void schwarz(boolean s) {
        if (s == schwarz) return;
        schwarz = s;
        WindowManager.LayoutParams p = getWindow().getAttributes();
        p.screenBrightness = s ? WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_OFF
                : WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE;
        p.buttonBrightness = p.screenBrightness;            // Tastenbeleuchtung
        getWindow().setAttributes(p);
        flaeche.setSystemUiVisibility(s ? View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY : View.SYSTEM_UI_FLAG_VISIBLE);   // auch Uhr und Akku weg
        flaeche.invalidate();
    }

    /** true = war schwarz und ist jetzt wieder an; der Druck selbst soll dann nichts ausloesen. */
    private boolean geweckt() {
        bedient = SystemClock.elapsedRealtime();
        boolean war = schwarz;
        schwarz(false);
        return war;
    }

    @Override public void onWindowFocusChanged(boolean da) {
        super.onWindowFocusChanged(da);
        // Loslassen kaeme jetzt nicht mehr an: nicht mit offenem Mikrofon haengen bleiben
        if (!da && !TastenDienst.aktiv && !kern.einst.an("einrasten")) kern.ptt(false);
    }

    @Override protected void onDestroy() {
        kern.haupt.removeCallbacks(fragen);
        for (Schirm s : stapel) s.geschlossen();
        if (kern.beobachter == this) kern.beobachter = null;
        super.onDestroy();
    }

    // ============================================================ Seiten
    void oeffne(Schirm s) {
        s.a = this;
        s.k = kern;
        stapel.add(s);
        geaendert();
    }

    void schliesse(Schirm s) {
        if (stapel.size() > 1 && stapel.remove(s)) s.geschlossen();
        if (stapel.size() == 1) einmalFragen();
        geaendert();
    }

    void zurueck() {
        Schirm s = oben();
        if (!s.zurueck()) schliesse(s);
        geaendert();
    }

    void zurHauptseite() {
        while (stapel.size() > 1) stapel.remove(stapel.size() - 1).geschlossen();
        einmalFragen();
        geaendert();
    }

    Schirm oben() {
        return stapel.get(stapel.size() - 1);
    }

    /** Text eingeben: auf Tastengeraeten mit der eigenen Tastatur, bei Touch mit der gewohnten des Geraets. */
    void eingabe(String titel, String start, final String feld, final int max, final SchirmTastatur.Fertig fertig) {
        if (maler.klein) {
            oeffne(new SchirmTastatur(titel, start, feld, max, fertig));
            return;
        }
        final EditText t = new EditText(this);
        int art = InputType.TYPE_CLASS_TEXT;
        if (feld.equals("email")) art |= InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS;
        else if (feld.equals("passwort")) art |= InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD;
        else if (feld.equals("server")) art |= InputType.TYPE_TEXT_VARIATION_URI;
        else if (feld.equals("rufzeichen")) art |= InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS;
        else if (feld.equals("chat")) art |= InputType.TYPE_TEXT_FLAG_CAP_SENTENCES | InputType.TYPE_TEXT_FLAG_AUTO_CORRECT;
        else art |= InputType.TYPE_TEXT_FLAG_CAP_WORDS;
        t.setInputType(art);
        t.setFilters(new InputFilter[]{new InputFilter() {
            @Override public CharSequence filter(CharSequence s, int von, int bis, Spanned d, int a, int b) {
                String roh = s.subSequence(von, bis).toString();
                StringBuilder neu = new StringBuilder();
                for (int i = 0; i < roh.length(); i++) neu.append(Einst.pruefe(feld, roh.substring(i, i + 1)));
                return neu.toString().equals(roh) ? null : neu.toString();
            }
        }, new InputFilter.LengthFilter(max)});
        t.setText(start);
        t.setSelection(t.getText().length());
        t.setSingleLine(!feld.equals("chat"));
        FrameLayout r = new FrameLayout(this);
        int p = Math.round(20 * getResources().getDisplayMetrics().density);
        r.setPadding(p, p / 2, p, 0);
        r.addView(t);
        final AlertDialog d = new AlertDialog.Builder(this).setTitle(titel).setView(r)
                .setNegativeButton(Texte.t("Abbrechen"), null)
                .setPositiveButton(feld.equals("chat") ? Texte.t("Senden") : Texte.t("Fertig"), new DialogInterface.OnClickListener() {
                    @Override public void onClick(DialogInterface x, int w) {
                        fertig.text(t.getText().toString().trim());
                        geaendert();
                    }
                }).create();
        if (d.getWindow() != null) d.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        d.show();
        t.requestFocus();
    }

    boolean starte(Intent i) {
        try {
            startActivity(i);
            return true;
        } catch (RuntimeException e) {               // diese Einstellungsseite gibt es auf dem Geraet nicht
            hinweis(Texte.t("Geht hier nicht"), Texte.t("Diese Android-Seite gibt es auf dem Gerät nicht. Bitte in den "
                    + "Android-Einstellungen von Hand suchen."));
            return false;
        }
    }

    String datei(String name) {
        try {
            InputStream e = getAssets().open(name);
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            byte[] p = new byte[8192];
            for (int n; (n = e.read(p)) > 0; ) b.write(p, 0, n);
            e.close();
            return b.toString("UTF-8");
        } catch (IOException e) {
            return Texte.t("Datei fehlt: ") + name;
        }
    }

    void farbenNeu() {
        maler.f = new Farben(kern.einst.s("farbmodus"));
        int grund = Farben.misch(maler.f.hintergrund, maler.f.flaeche, .55f);
        getWindow().setStatusBarColor(grund);
        getWindow().setNavigationBarColor(maler.f.hell ? 0xff000000 : maler.f.hintergrund);
        getWindow().getDecorView().setSystemUiVisibility(maler.f.hell ? View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR : 0);
        geaendert();
    }

    void groesseNeu() {
        flaeche.messen(flaeche.getWidth(), flaeche.getHeight());
        geaendert();
    }

    String bildschirm() {
        return flaeche.getWidth() + "×" + flaeche.getHeight() + ", " + getResources().getDisplayMetrics().densityDpi + " dpi";
    }

    // ============================================================ Meldungen vom Kern
    @Override public void geaendert() {
        if (kern.fragt || kern.gewaehlt != null) geweckt();
        if (flaeche != null) flaeche.invalidate();
    }

    @Override public void hinweis(String titel, String text, int sekunden) {
        final Schirm s = new SchirmFrage(titel, text, "", null);
        oeffne(s);
        if (sekunden > 0) kern.haupt.postDelayed(new Runnable() {
            @Override public void run() {
                if (stapel.contains(s)) schliesse(s);
            }
        }, sekunden * 1000L);
    }

    private void hinweis(String titel, String text) {
        hinweis(titel, text, 0);
    }

    @Override public boolean drehknopf(int richtung) {
        if (!sichtbar || oben() instanceof SchirmHaupt) return false;
        boolean quer = oben() instanceof SchirmTastatur || oben() instanceof SchirmFrage;
        oben().taste(richtung > 0 ? quer ? KeyEvent.KEYCODE_DPAD_RIGHT : KeyEvent.KEYCODE_DPAD_DOWN
                : quer ? KeyEvent.KEYCODE_DPAD_LEFT : KeyEvent.KEYCODE_DPAD_UP, 0);
        geaendert();
        return true;
    }

    /** Es bewegt sich etwas (Pegel, Zaehler): bald neu zeichnen. */
    void bewegt() {
        flaeche.bewegt = true;
    }

    // ============================================================ Tasten
    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        boolean war = geweckt();
        if (war) weckTaste = e.getKeyCode();
        if (kern.tasten.taste(e)) return true;
        if (e.getKeyCode() == weckTaste) {
            if (e.getAction() == KeyEvent.ACTION_UP) weckTaste = -1;
            return true;
        }
        int c = e.getKeyCode();
        if (c == KeyEvent.KEYCODE_ENTER || c == KeyEvent.KEYCODE_NUMPAD_ENTER) c = KeyEvent.KEYCODE_DPAD_CENTER;
        // Die Tasten links und rechts unter dem Bildschirm; links tut, was unten links steht
        if (c == KeyEvent.KEYCODE_SOFT_LEFT) c = KeyEvent.KEYCODE_MENU;
        if (c == KeyEvent.KEYCODE_SOFT_RIGHT) c = KeyEvent.KEYCODE_BACK;
        if (c == KeyEvent.KEYCODE_MENU && !(oben() instanceof SchirmTastatur)) c = KeyEvent.KEYCODE_DPAD_CENTER;
        int zeichen = e.getUnicodeChar();
        boolean unser = c == KeyEvent.KEYCODE_DPAD_CENTER || c == KeyEvent.KEYCODE_DPAD_UP || c == KeyEvent.KEYCODE_DPAD_DOWN
                || c == KeyEvent.KEYCODE_DPAD_LEFT || c == KeyEvent.KEYCODE_DPAD_RIGHT || c == KeyEvent.KEYCODE_MENU
                || c == KeyEvent.KEYCODE_BACK
                || oben() instanceof SchirmTastatur && (c == KeyEvent.KEYCODE_DEL || zeichen >= 32);
        if (!unser) return super.dispatchKeyEvent(e);
        if (e.getAction() != KeyEvent.ACTION_DOWN) return true;
        if (c == KeyEvent.KEYCODE_BACK) {
            // Dauerdruck darf Zeichen loeschen, aber nicht durch alle Seiten fallen
            if (e.getRepeatCount() == 0 || oben() instanceof SchirmTastatur) zurueck();
        } else if (e.getRepeatCount() == 0 || c != KeyEvent.KEYCODE_DPAD_CENTER && c != KeyEvent.KEYCODE_MENU) {
            maler.fokus = true;
            oben().taste(c, zeichen);
        }
        geaendert();
        return true;
    }

    // ============================================================ Zeichenflaeche
    private final class Flaeche extends View {
        boolean bewegt;
        private Maler.Zone zone;
        private Maler.Rolle rolle;
        private float startX, startY, letztesY;
        private boolean wischt, weckFinger;
        private final OverScroller schwung = new OverScroller(App.this);
        private Maler.Rolle schwungRolle;
        private VelocityTracker tempo;
        private final float schwelle = ViewConfiguration.get(App.this).getScaledTouchSlop();
        private final Runnable nochmal = new Runnable() {
            @Override public void run() {
                invalidate();
            }
        };

        Flaeche() {
            super(App.this);
            setFocusable(true);
            setFocusableInTouchMode(true);
        }

        @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
            messen(w, h);
        }

        void messen(int w, int h) {
            if (w == 0 || h == 0) return;
            float d = getResources().getDisplayMetrics().density, kurz = Math.min(w, h), lang = Math.max(w, h);
            boolean ohneTouch = getResources().getConfiguration().touchscreen == Configuration.TOUCHSCREEN_NOTOUCH;
            // Kleiner Bildschirm (P50: 320 x 240) oder Tastengeraet: eigene Ansicht mit grosser Schrift
            maler.klein = lang / d < 480 || kurz / d < 300 || ohneTouch && lang <= 1000 && kurz / d < 500;
            if (maler.klein) einheit = kurz / 240f;
            else if (kurz / d >= 600 && h > w) einheit = Math.max(d, w / 600f);      // Tablet hochkant: alles groesser
            else einheit = Math.min(d, kurz / 340f);                                  // schmale Handys: etwas kleiner
            if (!maler.klein) einheit = Math.min(einheit * kern.einst.zahl("groesse", 100) / 100f, kurz / 300f);
        }

        @Override protected void onDraw(Canvas c) {
            if (schwarz) {
                c.drawColor(0xff000000);
                return;
            }
            bewegt = false;
            if (schwungRolle != null) {
                if (schwung.computeScrollOffset()) {
                    schwungRolle.y = Math.max(0, Math.min(schwungRolle.max, schwung.getCurrY() / einheit));
                    postInvalidateOnAnimation();
                } else {
                    schwungRolle = null;
                }
            }
            c.save();
            c.scale(einheit, einheit);
            maler.beginne(c, getWidth() / einheit, getHeight() / einheit);
            Schirm s = oben();
            if (s instanceof SchirmFrage && stapel.size() > 1) {   // Fragen liegen ueber der Seite darunter
                stapel.get(stapel.size() - 2).zeichne(maler);
                maler.zonen.clear();
                maler.rollen.clear();
                maler.flaeche(0, 0, maler.w, maler.h, 0, 0x99000000);
            }
            s.zeichne(maler);
            if (zone != null && !wischt && !zone.haelt())
                maler.flaeche(zone.r.left, zone.r.top, zone.r.right, zone.r.bottom, zone.rund, 0x28ffffff);
            c.restore();
            removeCallbacks(nochmal);
            if (sichtbar) postDelayed(nochmal, bewegt ? 50 : 1000 - System.currentTimeMillis() % 1000 + 5);
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (geweckt()) weckFinger = true;
            if (weckFinger) {
                if (e.getActionMasked() == MotionEvent.ACTION_UP || e.getActionMasked() == MotionEvent.ACTION_CANCEL)
                    weckFinger = false;
                return true;
            }
            float x = e.getX() / einheit, y = e.getY() / einheit;
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    maler.fokus = false;
                    schwungRolle = null;
                    wischt = false;
                    zone = null;
                    rolle = null;
                    startX = e.getX();
                    startY = letztesY = e.getY();
                    for (Maler.Zone z : maler.zonen) if (z.r.contains(x, y)) zone = z;
                    for (Maler.Rolle r : maler.rollen) if (r.r.contains(x, y)) rolle = r;
                    tempo = VelocityTracker.obtain();
                    tempo.addMovement(e);
                    if (zone != null) zone.runter();
                    break;
                case MotionEvent.ACTION_MOVE:
                    if (tempo != null) tempo.addMovement(e);
                    if (zone != null && zone.haelt()) break;
                    if (!wischt && Math.hypot(e.getX() - startX, e.getY() - startY) > schwelle) {
                        wischt = true;
                        if (zone != null) zone.losgelassen();
                    }
                    if (wischt && rolle != null) rolle.um((letztesY - e.getY()) / einheit);
                    letztesY = e.getY();
                    break;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL: {
                    Maler.Zone z = zone;
                    zone = null;
                    boolean echt = e.getActionMasked() == MotionEvent.ACTION_UP;
                    if (z != null && !wischt) {
                        if (echt && z.r.contains(x, y)) {
                            if (!z.haelt()) playSoundEffect(android.view.SoundEffectConstants.CLICK);
                            z.getippt();
                        }
                        z.losgelassen();
                    } else if (wischt && echt && rolle != null && tempo != null) {
                        tempo.computeCurrentVelocity(1000);
                        schwungRolle = rolle;
                        schwung.fling(0, Math.round(rolle.y * einheit), 0, Math.round(-tempo.getYVelocity()), 0, 0, 0,
                                Math.round(rolle.max * einheit));
                    }
                    if (tempo != null) tempo.recycle();
                    tempo = null;
                    break;
                }
                default:
            }
            invalidate();
            return true;
        }
    }
}
