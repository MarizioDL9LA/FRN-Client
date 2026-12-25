package de.dl9la.frn;

import android.content.Context;
import android.content.SharedPreferences;

import java.util.ArrayList;
import java.util.List;

/** Einstellungen. Liegen im privaten Bereich der App, andere Apps kommen nicht heran. */
final class Einst {
    private final SharedPreferences p;

    Einst(Context c) {
        p = c.getSharedPreferences("frn", Context.MODE_PRIVATE);
    }

    private static String standard(String k) {
        switch (k) {
            case "server": return Kern.STARTSERVER;
            case "port": return "10024";
            case "raum": return "World";
            case "land": return "Germany";
            case "beschreibung": return "FRN-Client (Android)";
            case "sysman": return "sysman.freeradionetwork.de:10025";
            case "mikro": return "2";
            case "status": return "0";
            case "ton_laut": case "groesse": return "100";
            case "neu_verbinden": case "auto_verbinden": case "toene": case "stundenansage": return "1";
            case "farbmodus": return "Türkisblau";
            default: return "";
        }
    }

    String s(String k) {
        String w = p.getString(k, standard(k));
        return k.equals("passwort") ? gross(w) : w;  // auch frueher klein gespeicherte
    }

    /** Der FRN-Server nimmt Passwoerter nur in Grossbuchstaben an. */
    private static String gross(String w) {
        return w.toUpperCase(java.util.Locale.ROOT);
    }

    boolean an(String k) {
        return "1".equals(s(k));
    }

    /** FRN-uebliche Feldlaengen, gleich wie im PC-Client. */
    static int laenge(String k) {
        switch (k) {
            case "rufzeichen": return 15;
            case "name": case "passwort": return 20;
            case "email": return 60;
            case "stadt": case "stadtteil": return 23;
            case "beschreibung": return 50 - KENNUNG.length() - 1;
            case "port": return 5;
            case "info": return 1000;
            default: return 60;
        }
    }

    /** Unerlaubte Zeichen entfernen: Rufzeichen nur A-Z, 0-9 und /, immer gross. Passwort immer gross. */
    static String pruefe(String k, String w) {
        if (k.equals("rufzeichen")) w = gross(w).replaceAll("[^A-Z0-9/]", "");
        else if (k.equals("passwort")) w = gross(w);
        else if (k.equals("port")) w = w.replaceAll("[^0-9]", "");
        else if (k.equals("email")) w = w.replaceAll("\\s", "");
        return w.length() > laenge(k) ? w.substring(0, laenge(k)) : w;
    }

    static final String KENNUNG = "[DL9LA " + Kern.VERSION + "]";

    int zahl(String k, int sonst) {
        try {
            return Integer.parseInt(s(k).trim());
        } catch (NumberFormatException e) {
            return sonst;
        }
    }

    void setze(String k, String w) {
        p.edit().putString(k, w).apply();
    }

    /** Wartet, bis es wirklich gespeichert ist. */
    void sofort(String k, String w) {
        p.edit().putString(k, w).commit();
    }

    void umschalten(String k) {
        setze(k, an(k) ? "0" : "1");
    }

    String rufName() {
        return verbinde(s("rufzeichen"), ", ", s("name"));
    }

    String stadtTeil() {
        return verbinde(s("stadt"), " - ", s("stadtteil"));
    }

    private static String verbinde(String a, String mitte, String b) {
        a = a.trim();
        b = b.trim();
        return a.isEmpty() ? b : b.isEmpty() ? a : a + mitte + b;
    }

    /** Was andere sehen: Programm und Version fest vorne, dahinter der eigene Text (gesamt 50 Zeichen). */
    String beschreibung() {
        String t = (KENNUNG + " " + s("beschreibung").trim()).trim();
        return t.length() > 50 ? t.substring(0, 50) : t;
    }

    // ---------- Konten: das aktive steht in den normalen Feldern, die anderen unter "konto.<Name>.<Feld>"
    private static final String[] KONTO_FELDER = {"rufzeichen", "name", "email", "passwort", "stadt", "stadtteil", "land",
            "beschreibung", "sysman"};

    List<String> konten() {
        List<String> l = zeilen("konten");
        if (l.isEmpty()) l.add(konto());
        return l;
    }

    String konto() {
        String n = s("konto");
        return n.isEmpty() ? "Standard" : n;
    }

    private void kontoSichern(String name) {
        SharedPreferences.Editor x = p.edit();
        for (String f : KONTO_FELDER) x.putString("konto." + name + "." + f, s(f));
        x.apply();
    }

    private void kontoLaden(String name) {
        SharedPreferences.Editor x = p.edit();
        for (String f : KONTO_FELDER) x.putString(f, p.getString("konto." + name + "." + f, standard(f)));
        x.putString("konto", name).apply();
    }

    private void kontoVergessen(String name) {
        SharedPreferences.Editor x = p.edit();
        for (String f : KONTO_FELDER) x.remove("konto." + name + "." + f);
        x.apply();
    }

    void kontoWechseln(String name) {
        if (name.equals(konto()) || !konten().contains(name)) return;
        kontoSichern(konto());
        kontoLaden(name);
    }

    /** Neues, leeres Konto anlegen und dorthin wechseln. false = Name fehlt oder ist schon vergeben. */
    boolean kontoNeu(String name) {
        List<String> l = konten();
        if (name.isEmpty() || l.contains(name)) return false;
        kontoSichern(konto());
        l.add(name);
        zeilenSetzen("konten", l);
        kontoLaden(name);
        return true;
    }

    boolean kontoUmbenennen(String name) {
        List<String> l = konten();
        String alt = konto();
        if (name.isEmpty() || l.contains(name)) return false;
        l.set(l.indexOf(alt), name);
        zeilenSetzen("konten", l);
        setze("konto", name);
        kontoVergessen(alt);
        return true;
    }

    /** Das aktive Konto loeschen; das letzte bleibt immer da. */
    boolean kontoLoeschen() {
        List<String> l = konten();
        if (l.size() < 2) return false;
        String weg = konto();
        l.remove(weg);
        zeilenSetzen("konten", l);
        kontoLaden(l.get(0));
        kontoVergessen(weg);
        return true;
    }

    // ---------- Listen, ein Eintrag je Zeile
    List<String> zeilen(String k) {
        List<String> l = new ArrayList<String>();
        for (String z : s(k).split("\n")) if (!z.isEmpty()) l.add(z);
        return l;
    }

    void zeilenSetzen(String k, List<String> l) {
        StringBuilder b = new StringBuilder();
        for (String z : l) b.append(z).append('\n');
        setze(k, b.toString());
    }

    /** Die letzten 10 Ziele, neuestes zuerst. */
    void merkeZuletzt(Ziel z) {
        List<String> l = zeilen("zuletzt");
        l.remove(z.toString());
        l.add(0, z.toString());
        while (l.size() > 10) l.remove(10);
        zeilenSetzen("zuletzt", l);
    }

    boolean zugangKomplett() {
        return !s("email").trim().isEmpty() && !s("rufzeichen").trim().isEmpty() && !s("passwort").isEmpty();
    }

    Ziel ziel() {
        return new Ziel(s("server").trim(), zahl("port", 10024), s("raum"));
    }

    // ---------- 6 Speicherplaetze (Favoriten), je "server|port|raum"
    static final int PLAETZE = 6;

    Ziel platz(int n) {
        return Ziel.aus(s("speicher." + n));
    }

    void platzSetzen(int n, Ziel z) {
        setze("speicher." + n, z == null ? "" : z.toString());
        setze("speichername." + n, "");
    }

    /** Beschriftung: eigener Name, sonst der Raum. */
    String platzName(int n) {
        String eigen = s("speichername." + n);
        Ziel z = platz(n);
        return !eigen.isEmpty() ? eigen : z == null ? "" : z.raum;
    }

    List<Ziel> belegtePlaetze() {
        List<Ziel> l = new ArrayList<Ziel>();
        for (int n = 1; n <= PLAETZE; n++) if (platz(n) != null) l.add(platz(n));
        return l;
    }
}
