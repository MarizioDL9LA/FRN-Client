package de.dl9la.frn;

import android.app.ActivityManager;
import android.app.AlarmManager;
import android.app.ApplicationExitInfo;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.SystemClock;
import android.provider.Settings;

import java.util.List;
import java.util.Locale;

/**
 * Passt auf, dass die App bei dunklem Bildschirm am Leben bleibt. Manche Hersteller beenden Apps trotz Vordergrund-Dienst.
 * Ein Wecker schaut alle zehn Minuten nach und verbindet notfalls neu, und beim naechsten Oeffnen steht der Grund da.
 */
public class Wache extends BroadcastReceiver {
    private static final long ABSTAND = 10 * 60 * 1000L;

    @Override public void onReceive(Context c, Intent i) {
        Kern.hole(c).weiterlaufen();
    }

    /** an = es soll eine Verbindung bestehen. Das Merkmal ueberlebt, wenn Android die App abschiesst. */
    static void stelle(Context c, Einst e, boolean an) {
        e.sofort("lief", an ? kennzeichen(c) : "");
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        PendingIntent p = PendingIntent.getBroadcast(c, 8, new Intent(c, Wache.class),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        if (an) am.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, SystemClock.elapsedRealtime() + ABSTAND, p);
        else am.cancel(p);
    }

    /** Nach Update oder Neustart des Geraets ist das Ende der App normal, dann passt das Kennzeichen nicht mehr. */
    private static String kennzeichen(Context c) {
        return Kern.VERSION + "|" + Settings.Global.getInt(c.getContentResolver(), Settings.Global.BOOT_COUNT, 0);
    }

    /** Warum lief die App nicht mehr, obwohl sie verbunden sein sollte? null = alles in Ordnung. */
    static String beendet(Context c, Einst e) {
        String absturz = e.s("absturz");
        if (!absturz.isEmpty()) e.setze("absturz", "");
        if (!kennzeichen(c).equals(e.s("lief"))) return null;
        if (!absturz.isEmpty()) return Texte.t("Fehler in der App: ") + absturz;
        String g = Build.VERSION.SDK_INT >= 30 ? Grund.lies(c) : null;
        return g != null ? g : Texte.t("Android nennt keinen Grund");
    }

    /** Eigene Klasse, weil es die Abfrage erst ab Android 11 gibt. */
    private static final class Grund {
        static String lies(Context c) {
            List<ApplicationExitInfo> l;
            try {
                l = ((ActivityManager) c.getSystemService(Context.ACTIVITY_SERVICE)).getHistoricalProcessExitReasons(null, 0, 1);
            } catch (RuntimeException e) {
                return null;
            }
            if (l.isEmpty()) return null;
            ApplicationExitInfo x = l.get(0);
            String zusatz = " (" + x.getReason() + (x.getDescription() == null ? "" : ", " + x.getDescription()) + ")";
            return android.text.format.DateFormat.format("dd.MM. HH:mm", x.getTimestamp()) + ", " + art(x.getReason()) + zusatz;
        }

        private static String art(int r) {
            switch (r) {
                case ApplicationExitInfo.REASON_LOW_MEMORY: return Texte.t("zu wenig Arbeitsspeicher");
                case ApplicationExitInfo.REASON_CRASH:
                case ApplicationExitInfo.REASON_CRASH_NATIVE:
                case ApplicationExitInfo.REASON_ANR:
                case ApplicationExitInfo.REASON_INITIALIZATION_FAILURE: return Texte.t("Fehler in der App");
                case ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE: return Texte.t("zu viel Stromverbrauch");
                case ApplicationExitInfo.REASON_USER_REQUESTED:
                case ApplicationExitInfo.REASON_USER_STOPPED: return Texte.t("von Hand oder vom Stromsparen gestoppt");
                default: return Texte.t("vom System beendet");
            }
        }
    }

    // ============================================================ Stromsparen der Hersteller
    /** Hersteller-Kennung im Geraet, dahinter Paket und Seite. Gibt es eine Seite nicht, kommt die naechste dran. */
    private static final String[][] SEITEN = {
            {"xiaomi|redmi|poco", "com.miui.securitycenter/com.miui.permcenter.autostart.AutoStartManagementActivity"},
            {"huawei|honor", "com.huawei.systemmanager/.startupmgr.ui.StartupNormalAppListActivity",
                    "com.hihonor.systemmanager/.startupmgr.ui.StartupNormalAppListActivity",
                    "com.huawei.systemmanager/.optimize.process.ProtectActivity"},
            {"samsung", "com.samsung.android.lool/com.samsung.android.sm.battery.ui.BatteryActivity",
                    "com.samsung.android.lool/com.samsung.android.sm.ui.battery.BatteryActivity"},
            {"oppo|realme|oneplus", "com.coloros.safecenter/.permission.startup.StartupAppListActivity",
                    "com.coloros.safecenter/.startupapp.StartupAppListActivity",
                    "com.oneplus.security/.chainlaunch.view.ChainLaunchAppListActivity"},
            {"vivo", "com.vivo.permissionmanager/.activity.BgStartUpManagerActivity",
                    "com.iqoo.secure/.ui.phoneoptimize.BgStartUpManager"},
            {"asus", "com.asus.mobilemanager/.autostart.AutoStartActivity"},
            {"lenovo", "com.lenovo.powersetting/.ui.Settings$HighPowerApplicationsActivity"},
    };

    private static boolean ist(String muster) {
        return (Build.MANUFACTURER + " " + Build.BRAND).toLowerCase(Locale.ROOT).matches(".*(" + muster + ").*");
    }

    static String anleitung() {
        if (ist("xiaomi|redmi|poco")) return Texte.t("Schalte FRN-Client in der Liste „Autostart“ ein. Wähle danach auf der App-Seite "
                + "bei Akku „Keine Beschränkungen“.");
        if (ist("huawei|honor")) return Texte.t("Schalte bei FRN-Client die automatische Verwaltung aus und dann alle drei Schalter ein.");
        if (ist("samsung")) return Texte.t("Öffne dort die Grenzen für die Hintergrundnutzung. Nimm FRN-Client in die Liste der Apps auf, "
                + "die nie in den Standby gehen, und schalte „Nicht genutzte Apps in den Standby“ aus.");
        return Texte.t("Erlaube FRN-Client den Autostart und den Betrieb im Hintergrund. Gibt es eine Stromspar-Liste oder „DuraSpeed“, "
                + "nimm FRN-Client dort heraus oder schalte es ganz aus.");
    }

    static void seiteOeffnen(App a) {
        for (String[] s : SEITEN) {
            if (!ist(s[0])) continue;
            for (int i = 1; i < s.length; i++) {
                try {
                    a.startActivity(new Intent().setComponent(ComponentName.unflattenFromString(s[i])));
                    return;
                } catch (RuntimeException e) {
                    // gibt es auf diesem Geraet nicht
                }
            }
        }
        appSeite(a);
    }

    static void appSeite(App a) {
        a.starte(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + a.getPackageName())));
    }

    static boolean eingeschraenkt(Context c) {
        return Build.VERSION.SDK_INT >= 28 && ((ActivityManager) c.getSystemService(Context.ACTIVITY_SERVICE)).isBackgroundRestricted();
    }
}
