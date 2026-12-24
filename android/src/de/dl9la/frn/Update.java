package de.dl9la.frn;

import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Neue Version bei GitHub suchen, laden und installieren. Android laesst nur Pakete zu, die mit
 * demselben Schluessel unterschrieben sind wie die installierte App.
 */
final class Update {
    static String quelle = "https://api.github.com/repos/MarizioDL9LA/FRN-Client/releases?per_page=30";
    static final String SEITE = "https://github.com/MarizioDL9LA/FRN-Client/releases/latest";
    static final Pattern DATEI = Pattern.compile("FRN-Client-(\\d+\\.\\d+\\.\\d+)-Android\\.apk");

    String version, adresse;

    interface Fortschritt {
        void prozent(int p);
    }

    static int vergleiche(String a, String b) {
        String[] x = a.split("\\."), y = b.split("\\.");
        for (int i = 0; i < Math.max(x.length, y.length); i++) {
            int d = (i < x.length ? Integer.parseInt(x[i]) : 0) - (i < y.length ? Integer.parseInt(y[i]) : 0);
            if (d != 0) return d;
        }
        return 0;
    }

    /** Neueste Android-Version aus der Release-Liste, oder null, wenn nichts Neueres da ist. */
    static Update auswerten(String json, String eigene) throws JSONException {
        Update u = null;
        JSONArray l = new JSONArray(json);
        for (int i = 0; i < l.length(); i++) {
            JSONObject r = l.getJSONObject(i);
            if (r.optBoolean("draft") || r.optBoolean("prerelease")) continue;
            JSONArray d = r.optJSONArray("assets");
            for (int k = 0; d != null && k < d.length(); k++) {
                Matcher m = DATEI.matcher(d.getJSONObject(k).optString("name"));
                if (!m.matches() || vergleiche(m.group(1), u == null ? eigene : u.version) <= 0) continue;
                u = new Update();
                u.version = m.group(1);
                u.adresse = d.getJSONObject(k).optString("browser_download_url");
            }
        }
        return u != null && u.adresse.startsWith("https://") ? u : null;
    }

    private static HttpURLConnection oeffne(String adr) throws IOException {
        HttpURLConnection v = (HttpURLConnection) new URL(adr).openConnection();
        v.setConnectTimeout(15000);
        v.setReadTimeout(30000);
        v.setRequestProperty("User-Agent", "FRN-Client");
        if (v.getResponseCode() != 200) {
            int c = v.getResponseCode();
            v.disconnect();
            throw new IOException(Texte.t("GitHub antwortet mit Fehler ") + c);
        }
        return v;
    }

    static Update suche() throws IOException {
        HttpURLConnection v = oeffne(quelle);
        try {
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            kopiere(v.getInputStream(), b, 0, null);
            return auswerten(b.toString("UTF-8"), Kern.VERSION);
        } catch (JSONException e) {
            throw new IOException(Texte.t("Unerwartete Antwort von GitHub"));
        } finally {
            v.disconnect();
        }
    }

    private static void kopiere(InputStream ein, OutputStream aus, int gesamt, Fortschritt f) throws IOException {
        byte[] b = new byte[32768];
        long n = 0;
        for (int k; (k = ein.read(b)) > 0; ) {
            aus.write(b, 0, k);
            n += k;
            if (f != null && gesamt > 0) f.prozent((int) (n * 100 / gesamt));
        }
        if (gesamt > 0 && n != gesamt) throw new IOException(Texte.t("Download unvollständig"));
    }

    void laden(Context c, Fortschritt f) throws IOException {
        HttpURLConnection v = oeffne(adresse);
        try {
            OutputStream aus = new FileOutputStream(UpdateDatei.datei(c));
            try {
                kopiere(v.getInputStream(), aus, v.getContentLength(), f);
            } finally {
                aus.close();
            }
        } finally {
            v.disconnect();
        }
    }

    /** Xiaomi (MIUI) lehnt Installationen ab, die eine App selbst einreicht; dort geht nur der Installer des Geraets. */
    static boolean selbstMoeglich() {
        return !(Build.MANUFACTURER + " " + Build.BRAND).toLowerCase(Locale.ROOT).matches(".*(xiaomi|redmi|poco).*");
    }

    /** Das geladene Paket Android uebergeben; Android fragt dann noch einmal nach. Antwort kommt in App.onNewIntent. */
    static void einreichen(Context c) throws IOException {
        PackageInstaller pi = c.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams p =
                new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        p.setAppPackageName(c.getPackageName());
        PackageInstaller.Session s = pi.openSession(pi.createSession(p));
        boolean fertig = false;
        try {
            InputStream ein = new FileInputStream(UpdateDatei.datei(c));
            OutputStream aus = s.openWrite("app", 0, UpdateDatei.datei(c).length());
            try {
                kopiere(ein, aus, 0, null);
                s.fsync(aus);
            } finally {
                aus.close();
                ein.close();
            }
            Intent i = new Intent(c, App.class).setAction("installiert");
            s.commit(PendingIntent.getActivity(c, 7, i, PendingIntent.FLAG_UPDATE_CURRENT
                    | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0)).getIntentSender());
            fertig = true;
        } finally {
            if (!fertig) s.abandon();
            s.close();
        }
    }
}
