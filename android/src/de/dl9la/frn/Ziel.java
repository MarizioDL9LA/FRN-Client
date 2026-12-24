package de.dl9la.frn;

/** Server, Port und Raum. */
final class Ziel {
    final String server, raum;
    final int port;

    Ziel(String server, int port, String raum) {
        this.server = server;
        this.port = port;
        this.raum = raum;
    }

    static Ziel aus(String text) {
        String[] t = text.split("\\|", 3);
        if (t.length != 3 || t[0].isEmpty()) return null;
        try {
            return new Ziel(t[0], Integer.parseInt(t[1]), t[2]);
        } catch (NumberFormatException e) {
            return null;
        }
    }

    /** Server zum Anzeigen; der Port nur, wenn er nicht der uebliche ist. */
    String wo() {
        return port == 10024 ? server : server + ":" + port;
    }

    boolean gleicherServer(Ziel z) {
        return z != null && z.port == port && z.server.equalsIgnoreCase(server);
    }

    @Override public boolean equals(Object o) {
        return o instanceof Ziel && gleicherServer((Ziel) o) && ((Ziel) o).raum.equals(raum);
    }

    @Override public int hashCode() {
        return server.toLowerCase().hashCode() * 31 + raum.hashCode() + port;
    }

    @Override public String toString() {
        return server + "|" + port + "|" + raum;
    }
}
