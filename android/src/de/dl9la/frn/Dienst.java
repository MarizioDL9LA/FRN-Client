package de.dl9la.frn;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

/** Vordergrund-Dienst: haelt die Verbindung bei dunklem Bildschirm am Leben, solange man verbunden ist. */
public class Dienst extends Service {
    private PowerManager.WakeLock wach;
    private WifiManager.WifiLock wlan;

    @Override public void onCreate() {
        super.onCreate();
        PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
        wach = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "FRN:Verbindung");
        wach.acquire();
        WifiManager wm = (WifiManager) getApplicationContext().getSystemService(Context.WIFI_SERVICE);
        if (wm != null) {
            wlan = wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "FRN:Verbindung");
            wlan.acquire();
        }
    }

    @Override public int onStartCommand(Intent i, int flags, int id) {
        Kern kern = Kern.hole(this);
        if (i != null && "beenden".equals(i.getAction())) {
            kern.beende();
            return START_NOT_STICKY;
        }
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel k = new NotificationChannel("frn", Texte.t("Verbindung"), NotificationManager.IMPORTANCE_LOW);
            ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).createNotificationChannel(k);
            b = new Notification.Builder(this, "frn");
        } else {
            b = new Notification.Builder(this);
        }
        startForeground(1, b.setSmallIcon(R.drawable.melde).setContentTitle("FRN-Client")
                .setContentText(Texte.t("Auf Empfang. Antippen öffnet die App.")).setOngoing(true)
                .addAction(new Notification.Action.Builder(null, Texte.t("App beenden"), PendingIntent.getService(this, 1,
                        new Intent(this, Dienst.class).setAction("beenden"), PendingIntent.FLAG_IMMUTABLE)).build())
                .setContentIntent(PendingIntent.getActivity(this, 0, new Intent(this, App.class),
                        PendingIntent.FLAG_IMMUTABLE)).build());
        // Hat Android die App beendet und neu gestartet, stellt der Kern die Verbindung wieder her
        if (i == null) kern.weiterlaufen();
        if (kern.getrennt()) {                       // wurde vorher beendet, dann auch nicht als Dienst weiterlaufen
            stopSelf();
            return START_NOT_STICKY;
        }
        return START_STICKY;
    }

    /** In der App-Uebersicht weggewischt. Bei dunklem Bildschirm raeumt nur das Geraet auf, dann weiter mithoeren. */
    @Override public void onTaskRemoved(Intent i) {
        Kern k = Kern.hole(this);
        if (k.bildschirmAn() && !k.zu()) k.beende();
    }

    @Override public void onDestroy() {
        wach.release();
        if (wlan != null) wlan.release();
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent i) {
        return null;
    }
}
