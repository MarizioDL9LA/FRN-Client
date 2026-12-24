package de.dl9la.frn;

import android.content.Context;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/** Sprache der Oberflaeche. Im Programm steht Deutsch, die Uebersetzungen liegen in assets/texte.txt. */
final class Texte {
    static final String[] SPRACHEN = {"de", "en", "es"}, NAMEN = {"Deutsch", "English", "Español"};
    private static volatile String sprache = "de";
    private static volatile Map<String, String> woerter = new HashMap<String, String>();

    static String sprache() {
        return sprache;
    }

    /** wahl leer = Sprache des Geraets, wenn es sie gibt, sonst Englisch. */
    static void waehle(Context c, String wahl) {
        String s = wahl.isEmpty() ? Locale.getDefault().getLanguage() : wahl;
        int spalte = s.equals("de") ? 0 : s.equals("es") ? 2 : 1;
        Map<String, String> m = new HashMap<String, String>();
        if (spalte > 0) {
            try {
                BufferedReader r = new BufferedReader(new InputStreamReader(c.getAssets().open("texte.txt"), "UTF-8"));
                for (String z; (z = r.readLine()) != null; ) {
                    String[] t = z.split("¦");
                    if (t.length == 3) m.put(t[0].replace("\\n", "\n"), t[spalte].replace("\\n", "\n"));
                }
                r.close();
            } catch (IOException e) {
                spalte = 0;                          // dann eben Deutsch
            }
        }
        woerter = m;
        sprache = SPRACHEN[spalte];
    }

    /** Uebersetzen; Leerzeichen und Zeilenwechsel am Rand bleiben stehen. */
    static String t(String de) {
        if (sprache.equals("de")) return de;
        String kern = de.trim(), neu = woerter.get(kern);
        if (neu == null) return de;
        int vorn = de.indexOf(kern);
        return de.substring(0, vorn) + neu + de.substring(vorn + kern.length());
    }
}
