package de.dl9la.frn;

import android.accessibilityservice.AccessibilityService;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.provider.Settings;
import android.view.KeyEvent;
import android.view.accessibility.AccessibilityEvent;

/**
 * Bedienungshilfe-Dienst: nur damit die angelernte Sprechtaste auch wirkt, wenn eine andere App vorne ist.
 * Bei dunklem Bildschirm bekommt auch er keine Tasten, dafuer gibt es den zweiten Weg in Tasten. Er liest keine Bildschirminhalte (canRetrieveWindowContent ist aus) und reicht
 * alle nicht angelernten Tasten unveraendert weiter.
 */
public class TastenDienst extends AccessibilityService {
    static boolean aktiv;
    private static boolean raeumt;

    /**
     * Android legt fuer Bedienungshilfen gern ein Symbol ueber alle Bilder. Hier stoert es nur. Es verschwindet, wenn
     * der Dienst kurz abgemeldet ist; eingeschaltet bleibt er dabei. Android meldet das bis zu 10 Sekunden verzoegert.
     */
    static void symbolWeg(final Kern k) {
        if (raeumt) return;
        final PackageManager p = k.ctx.getPackageManager();
        final ComponentName ich = new ComponentName(k.ctx, TastenDienst.class);
        if (p.getComponentEnabledSetting(ich) == PackageManager.COMPONENT_ENABLED_STATE_DISABLED)
            anmelden(p, ich);                               // App wurde beim Aufraeumen beendet
        if (!symbol(k) || !aktiv || k.einst.an("symbol_weg")) return;
        raeumt = true;
        k.einst.setze("symbol_weg", "1");                   // nur einmal, danach entscheidet der Nutzer
        p.setComponentEnabledSetting(ich, PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
        k.haupt.postDelayed(new Runnable() {
            private int runden;

            @Override public void run() {
                if (symbol(k) && ++runden < 20) {
                    k.haupt.postDelayed(this, 2000);
                    return;
                }
                anmelden(p, ich);
                raeumt = false;
            }
        }, 2000);
    }

    private static void anmelden(PackageManager p, ComponentName ich) {
        p.setComponentEnabledSetting(ich, PackageManager.COMPONENT_ENABLED_STATE_DEFAULT, PackageManager.DONT_KILL_APP);
    }

    private static boolean symbol(Kern k) {
        try {
            String s = Settings.Secure.getString(k.ctx.getContentResolver(), "accessibility_button_targets");
            return s != null && s.contains(k.ctx.getPackageName() + "/");
        } catch (RuntimeException e) {
            return false;                                   // dieses Android verraet es nicht
        }
    }

    @Override protected void onServiceConnected() {
        aktiv = true;
        Kern.hole(this).neu();
        Kern.hole(this).weiterlaufen();                     // Android startet Bedienungshilfen von selbst wieder
    }

    @Override protected boolean onKeyEvent(KeyEvent e) {
        return Kern.hole(this).tasten.taste(e);
    }

    @Override public void onAccessibilityEvent(AccessibilityEvent e) { }

    @Override public void onInterrupt() { }

    @Override public boolean onUnbind(Intent i) {
        aktiv = false;
        Kern k = Kern.hole(this);
        k.ptt(false);                                       // nicht mit offenem Mikrofon haengen bleiben
        k.neu();
        return super.onUnbind(i);
    }
}
