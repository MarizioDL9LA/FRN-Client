package de.dl9la.frn;

/** Die Signaltoene, gleich wie im PC-Client. Muster: Paare aus Hz und ms, Hz 0 = Pause. */
final class Signale {
    static final String[] ART = {"quittung", "roger", "verbunden", "getrennt", "keine_verbindung", "abgelehnt",
            "fehler", "leerer_raum", "chat", "sendezeit"};
    private static final int[][] MUSTER = {{1200, 60}, {1000, 70, 0, 40, 1400, 70}, {800, 80, 1200, 120},
            {1200, 80, 800, 120}, {500, 250, 0, 80, 500, 250}, {400, 120, 0, 60, 400, 120}, {300, 400},
            {700, 100, 0, 100, 700, 100}, {1500, 40, 0, 40, 1500, 40},
            {1000, 90, 0, 90, 1000, 90, 0, 90, 1000, 90}};

    static String name(int i) {
        return new String[]{Texte.t("Sendeerlaubnis (Quittungston)"), Texte.t("Ende Empfang (Roger-Piep)"), Texte.t("Verbunden"), Texte.t("Getrennt"),
                Texte.t("Keine Verbindung"), Texte.t("Sendeerlaubnis abgelehnt"), Texte.t("Fehler, Anmeldung abgelehnt"), Texte.t("Leerer Raum"),
                Texte.t("Neue Chatnachricht"), Texte.t("Sendezeit fast vorbei (10 s)")}[i];
    }

    static int[] muster(String art) {
        for (int i = 0; i < ART.length; i++) if (ART[i].equals(art)) return MUSTER[i];
        return MUSTER[0];
    }
}
