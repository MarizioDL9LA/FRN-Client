package de.dl9la.frn;

import java.io.BufferedInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.ArrayList;
import java.util.List;

/** Systemmanager: Serverliste holen und Passwort anfordern. */
final class Sysman {
    static final String[][] EINGEBAUT = {
            {"Deutschland", "sysman.freeradionetwork.de:10025"},
            {"Europa", "sysman.freeradionetwork.eu:10025"},
            {"Russland", "sysman.lpd-net.ru:10025"}};

    static final class Raum {
        String name;
        int anzahl;
        final List<String> leute = new ArrayList<String>();
    }

    static final class Server {
        String host;
        int port, anzahl;
        final List<Raum> raeume = new ArrayList<Raum>();
    }

    private static Socket verbinde(String adr) throws IOException {
        int d = adr.lastIndexOf(':');
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(d < 0 ? adr : adr.substring(0, d),
                    d < 0 ? 10025 : Integer.parseInt(adr.substring(d + 1).trim())), 15000);
            s.setSoTimeout(20000);
            return s;
        } catch (RuntimeException e) {
            s.close();
            throw new IOException(Texte.t("Adresse ungültig"));
        } catch (IOException e) {
            s.close();
            throw e;
        }
    }

    private static int zahl(InputStream ein) throws IOException {
        String z = "";
        while (z.isEmpty()) z = Frn.zeile(ein).trim();
        try {
            return Integer.parseInt(z);
        } catch (NumberFormatException e) {
            throw new IOException(Texte.t("Unerwartete Antwort des Systemmanagers"));
        }
    }

    static List<Server> serverliste(String adr) throws IOException {
        Socket s = verbinde(adr);
        try {
            s.getOutputStream().write("SM\r\n".getBytes(Frn.CP1252));
            InputStream ein = new BufferedInputStream(s.getInputStream());
            List<Server> l = new ArrayList<Server>();
            for (int n = zahl(ein); n > 0; n--) {
                Server v = new Server();
                String name = Frn.zeile(ein);
                int p = name.indexOf(" - Port: ");
                v.host = (p < 0 ? name : name.substring(0, p)).trim();
                try {
                    v.port = p < 0 ? 10024 : Integer.parseInt(name.substring(p + 9).trim());
                } catch (NumberFormatException e) {
                    v.port = 10024;
                }
                for (int r = zahl(ein); r > 0; r--) {
                    Raum m = new Raum();
                    m.name = Frn.zeile(ein).trim();
                    m.anzahl = zahl(ein);
                    for (int t = 0; t < m.anzahl; t++) {
                        String wer = Frn.felder(Frn.zeile(ein)).get("ON");
                        if (wer != null && !wer.isEmpty()) m.leute.add(wer);
                    }
                    v.anzahl += m.anzahl;
                    v.raeume.add(m);
                }
                l.add(v);
            }
            return l;
        } finally {
            s.close();
        }
    }

    /** Was fuer "Passwort anfordern" noch fehlt (leer = alles da). */
    static String fehlt(Einst e) {
        StringBuilder b = new StringBuilder();
        if (e.s("rufzeichen").trim().isEmpty()) b.append(Texte.t("• Rufzeichen\n"));
        if (e.s("name").trim().isEmpty()) b.append(Texte.t("• Name\n"));
        if (!e.s("email").trim().matches(".+@.+")) b.append(Texte.t("• E-Mail-Adresse\n"));
        if (e.s("stadt").trim().isEmpty()) b.append(Texte.t("• Stadt\n"));
        if (e.s("stadtteil").trim().isEmpty()) b.append(Texte.t("• Stadtteil oder Locator\n"));
        return b.toString();
    }

    static String passwortAnfordern(Einst e) throws IOException {
        Socket s = verbinde(e.s("sysman"));
        try {
            s.getOutputStream().write(("IG:<ON>" + Frn.sauber(e.rufName()) + "</ON><EA>" + Frn.sauber(e.s("email"))
                    + "</EA><BC>PC Only</BC><DS>" + Frn.sauber(e.beschreibung()) + "</DS><NN>"
                    + Frn.sauber(e.s("land")) + "</NN><CT>" + Frn.sauber(e.stadtTeil())
                    + "</CT>\r\n").getBytes(Frn.CP1252));
            String a = Frn.zeile(s.getInputStream()).trim();
            if (a.equals("OK")) return Texte.t("Erledigt. Das Passwort kommt gleich per E-Mail an ") + e.s("email").trim() + ".";
            if (a.equals("NU")) return Texte.t("Diesen Namen (Rufzeichen, Name) gibt es dort schon. Für ein bestehendes Konto "
                    + "bitte das Passwort aus der alten Mail nehmen oder den Betreiber des Systemmanagers fragen.");
            return Texte.t("Antwort des Systemmanagers: ") + (a.isEmpty() ? Texte.t("(keine)") : a);
        } finally {
            s.close();
        }
    }
}
