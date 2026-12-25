package de.dl9la.frn;

import android.os.SystemClock;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Eine Verbindung zu einem FRN-Server. Nach dem Trennen wird sie nicht wieder benutzt. */
final class Frn {
    static final Charset CP1252 = Charset.forName("windows-1252");
    private static final Pattern FELD = Pattern.compile("<(\\w+)>(.*?)</\\1>", Pattern.DOTALL);

    /** Meldungen; kommen aus dem Netz-Faden. */
    interface Hoerer {
        void teilnehmer(Frn f, List<Map<String, String>> liste);
        void raeume(Frn f, List<String> liste);
        void chat(Frn f, String vonId, String text, boolean privat);
        void ton(Frn f, int nr, byte[] gsm);
        void liste(Frn f, int kenn, List<String> zeilen);
        void getrennt(Frn f, String grund);
    }

    static final class AnmeldeFehler extends IOException {
        final boolean gesperrt;

        AnmeldeFehler(String t) {
            this(t, false);
        }

        AnmeldeFehler(String t, boolean gesperrt) {
            super(t);
            this.gesperrt = gesperrt;
        }
    }

    final Ziel ziel;
    String eigeneId = "", zugang = "";
    private final Hoerer hoerer;
    private final Object sendesperre = new Object();
    private final CountDownLatch leserFertig = new CountDownLatch(1);
    private volatile CountDownLatch erlaubnis = new CountDownLatch(1);
    private volatile boolean lauf;
    private Socket sock;
    private InputStream ein;
    private OutputStream aus;

    private static final int STILLE_MAX = 30000;
    private volatile long letztesPaket = -STILLE_MAX;   // zuletzt selbst Ton gesendet

    /**
     * Waehrend man selbst spricht, antwortet der Server nicht auf Pings. Seine Stille ist dann kein Abbruch;
     * eine wirklich tote Verbindung merkt man in der Zeit beim Schreiben. Erst danach zaehlen die 30 s wieder.
     */
    private final class Geduldig extends java.io.FilterInputStream {
        Geduldig(InputStream i) {
            super(i);
        }

        @Override public int read(byte[] b, int ab, int n) throws IOException {
            while (true) {
                try {
                    return in.read(b, ab, n);
                } catch (java.net.SocketTimeoutException f) {
                    if (!lauf || SystemClock.elapsedRealtime() - letztesPaket >= STILLE_MAX) throw f;
                }
            }
        }
    }

    Frn(Ziel ziel, Hoerer hoerer) {
        this.ziel = ziel;
        this.hoerer = hoerer;
    }

    static Map<String, String> felder(String zeile) {
        Map<String, String> m = new HashMap<String, String>();
        Matcher t = FELD.matcher(zeile);
        while (t.find()) m.put(t.group(1), t.group(2));
        return m;
    }

    static String sauber(String t) {
        return t == null ? "" : t.replaceAll("[\\r\\n<>]", " ").trim();
    }

    static String text(byte[] b) {
        try {
            return StandardCharsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                    .decode(ByteBuffer.wrap(b)).toString();
        } catch (CharacterCodingException e) {
            return new String(b, CP1252);
        }
    }

    boolean laeuft() {
        return lauf;
    }

    void verbinden(Einst e) throws IOException {
        sock = new Socket();
        try {
            sock.connect(new InetSocketAddress(ziel.server, ziel.port), 15000);
            sock.setTcpNoDelay(true);
            sock.setSoTimeout(15000);
            ein = new BufferedInputStream(new Geduldig(sock.getInputStream()), 8192);
            aus = sock.getOutputStream();
            sende("CT:<VX>2014003</VX><EA>" + sauber(e.s("email")) + "</EA><PW>" + sauber(e.s("passwort"))
                    + "</PW><ON>" + sauber(e.rufName()) + "</ON><CL>0</CL><BC>PC Only</BC><DS>"
                    + sauber(e.beschreibung()) + "</DS><NN>" + sauber(e.s("land")) + "</NN><CT>"
                    + sauber(e.stadtTeil()) + "</CT><NT>" + sauber(ziel.raum) + "</NT>");
            zeile();                                        // Version des Servers
            Map<String, String> a = felder(zeile());
            zugang = a.containsKey("AL") ? a.get("AL") : "";
            if (zugang.equals("WRONG")) throw new AnmeldeFehler(Texte.t("Passwort oder E-Mail falsch."));
            if (zugang.equals("BLOCK")) throw new AnmeldeFehler(Texte.t("Dieses Konto ist auf dem Server gesperrt."), true);
            if (zugang.isEmpty() || zugang.equals("NOK"))
                throw new AnmeldeFehler(Texte.t("Der Server hat die Anmeldung abgelehnt."));
            if (a.get("ID") != null) eigeneId = a.get("ID");
            sende("RX0");
            sock.setSoTimeout(STILLE_MAX);                  // der Server antwortet auf jeden Ping
        } catch (IOException f) {
            zu();
            throw f;
        } catch (RuntimeException f) {                      // z. B. ungueltiger Port
            zu();
            throw new IOException(f.toString());
        }
        lauf = true;
        faden("FRN-Empfang", new Runnable() {
            public void run() {
                empfangen();
            }
        });
        faden("FRN-Ping", new Runnable() {
            public void run() {
                while (lauf) {
                    try {
                        sende("P");
                        Thread.sleep(3000);
                    } catch (Exception f) {
                        return;
                    }
                }
            }
        });
    }

    private static void faden(String name, Runnable r) {
        Thread t = new Thread(r, name);
        t.setDaemon(true);
        t.start();
    }

    /**
     * Abmelden und warten, bis auch der Server zugemacht hat (hoechstens 4 s). Sonst steht man nach
     * einem schnellen Raumwechsel doppelt in der Teilnehmerliste.
     */
    void trennen() {
        boolean lief = lauf;
        lauf = false;
        if (lief) {
            faden("FRN-Ende", new Runnable() {
                public void run() {
                    try {
                        sende("RX0");
                        sock.shutdownOutput();
                    } catch (IOException ignoriert) {
                        zu();
                    }
                }
            });
            try {
                leserFertig.await(4, TimeUnit.SECONDS);
            } catch (InterruptedException ignoriert) {
                Thread.currentThread().interrupt();
            }
        }
        zu();
    }

    private void zu() {
        try {
            sock.close();
        } catch (IOException ignoriert) {
            // war schon zu
        }
    }

    // ------------------------------------------------------------ Senden
    private void sende(String t) throws IOException {
        byte[] b = (t + "\r\n").getBytes(CP1252);
        synchronized (sendesperre) {
            aus.write(b);
            aus.flush();
        }
    }

    void chat(String text, String anId) throws IOException {
        sende("TM:<ID>" + anId + "</ID><MS>" + text.replaceAll("[\\r\\n]", " ") + "</MS>");
    }

    void status(int wert) throws IOException {
        sende("ST:" + wert);
    }

    /** befehl: MC/UM stumm, BC/UC sperren, AA/DA Adminrechte (jeweils an/aus). */
    void verwalten(String befehl, String id, String kommentar) throws IOException {
        String k = kommentar.trim().replaceAll("\\s+", " ").replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&apos;");
        sende(befehl + ":<IP>" + id + "</IP>" + (k.isEmpty() ? "" : "<CMNT>" + k + "</CMNT>"));
    }

    /** Zugriffsliste. befehl: AT hinzu, DT weg, ETX darf sprechen, RTX nur hoeren. */
    void zugriff(String befehl, String mail) throws IOException {
        sende(befehl + ":<EA>" + sauber(mail) + "</EA>" + (befehl.equals("DT") ? "" : "<NI>-1</NI>"));   // -1 = dieser Raum
    }

    /** befehl: ENA nur Aufgefuehrte in den Raum, TXR nur Erlaubte sprechen. */
    void zugriffSchalter(String befehl, boolean an) throws IOException {
        sende(befehl + ":" + (an ? "1" : "0"));
    }

    void infoNachricht(String text) throws IOException {
        sende("AI:<SMS>" + sauber(text) + "</SMS>");
    }

    boolean besitzer() {
        return zugang.equals("OWNER") || zugang.equals("NETOWNER");
    }

    boolean darfVerwalten() {
        return zugang.equals("OWNER") || zugang.equals("NETOWNER") || zugang.equals("ADMIN");
    }

    /** Sprechtaste gedrueckt: um Sendeerlaubnis bitten. true = der Server hat sie gegeben. */
    boolean sendenStart(long warteMs) throws IOException, InterruptedException {
        CountDownLatch l = new CountDownLatch(1);
        erlaubnis = l;
        sende("TX0");
        return l.await(warteMs, TimeUnit.MILLISECONDS) && lauf;
    }

    void sendeTon(byte[] gsm) throws IOException {
        byte[] b = new byte[5 + gsm.length];
        b[0] = 'T';
        b[1] = 'X';
        b[2] = '1';
        b[3] = '\r';
        b[4] = '\n';
        System.arraycopy(gsm, 0, b, 5, gsm.length);
        synchronized (sendesperre) {
            aus.write(b);
            aus.flush();
        }
        letztesPaket = SystemClock.elapsedRealtime();
    }

    void sendenEnde() throws IOException {
        sende("RX0");
    }

    // ------------------------------------------------------------ Empfangen
    private byte[] bytes(int n) throws IOException {
        byte[] b = new byte[n];
        for (int p = 0; p < n; ) {
            int k = ein.read(b, p, n - p);
            if (k < 0) throw new EOFException(Texte.t("Der Server hat die Verbindung beendet."));
            p += k;
        }
        return b;
    }

    private String zeile() throws IOException {
        return zeile(ein);
    }

    static String zeile(InputStream ein) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        while (true) {
            int c = ein.read();
            if (c < 0) throw new EOFException(Texte.t("Der Server hat die Verbindung beendet."));
            if (c == '\n') return text(b.toByteArray());
            if (c != '\r') b.write(c);
            if (b.size() > 100000) throw new IOException(Texte.t("Unerwartete Antwort vom Server."));
        }
    }

    private List<String> liste() throws IOException {
        String z = zeile().trim();
        int n;
        try {
            n = z.isEmpty() ? 0 : Integer.parseInt(z);
        } catch (NumberFormatException e) {
            throw new IOException(Texte.t("Unerwartete Antwort vom Server."));
        }
        List<String> l = new ArrayList<String>();
        for (int i = 0; i < n; i++) l.add(zeile());
        return l;
    }

    private void empfangen() {
        String grund = Texte.t("Verbindung beendet.");
        try {
            while (true) {
                int kenn = ein.read();
                if (kenn < 0) throw new EOFException(Texte.t("Der Server hat die Verbindung beendet."));
                verarbeite(kenn);
            }
        } catch (java.net.SocketTimeoutException e) {
            grund = Texte.t("Der Server antwortet nicht mehr.");
        } catch (IOException e) {
            if (e.getMessage() != null) grund = e.getMessage();
        } finally {
            boolean unerwartet = lauf;
            lauf = false;
            leserFertig.countDown();
            erlaubnis.countDown();
            zu();
            if (unerwartet) hoerer.getrennt(this, grund);
        }
    }

    private void verarbeite(int kenn) throws IOException {
        switch (kenn) {
            case 0:
                return;
            case 1:                                         // Sendeerlaubnis
                bytes(2);
                erlaubnis.countDown();
                return;
            case 2: {                                       // Ton
                byte[] n = bytes(2);
                byte[] gsm = bytes(Gsm.PAKET_BYTES);
                if (lauf) {
                    hoerer.ton(this, (n[0] & 255) << 8 | (n[1] & 255), gsm);
                    sende("P");
                }
                return;
            }
            case 3: {                                       // Teilnehmer
                bytes(2);
                List<Map<String, String>> l = new ArrayList<Map<String, String>>();
                for (String z : liste()) l.add(felder(z));
                if (lauf) hoerer.teilnehmer(this, l);
                return;
            }
            case 4: {                                       // Chat: Absender-ID, Text, A oder P
                List<String> z = liste();
                if (z.size() < 2 || !lauf) return;
                int ende = z.size() >= 3 ? z.size() - 1 : z.size();
                StringBuilder t = new StringBuilder();
                for (int i = 1; i < ende; i++) t.append(i > 1 ? "\n" : "").append(z.get(i));
                hoerer.chat(this, z.get(0), t.toString(), z.size() >= 3 && z.get(ende).equals("P"));
                return;
            }
            case 5: {
                List<String> l = liste();
                if (lauf) hoerer.raeume(this, l);
                return;
            }
            default:
                if (kenn >= 32) throw new IOException(Texte.t("Unbekannte Antwort vom Server (") + kenn + ").");
                List<String> l = liste();                   // Verwaltungslisten, Raum-Info
                if (lauf) hoerer.liste(this, kenn, l);
        }
    }
}
