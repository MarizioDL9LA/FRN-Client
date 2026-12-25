package de.dl9la.frn;

import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.provider.Settings;

import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Map;

/** Alle Menues und Einstellungen. */
final class Menues {
    private static final String[] STATUS = {"QRV", "QRL", "QRT"};
    private static final int[] STATUS_FARBE = {Farben.GRUEN, Farben.GELB, Farben.GRAU};
    private static final String TASTE = "\u203a";

    private final App a;
    private final Kern k;
    private final Einst e;

    Menues(App a, Kern k) {
        this.a = a;
        this.k = k;
        e = k.einst;
    }

    private Runnable oeffne(final Schirm s) {
        return new Runnable() {
            public void run() {
                a.oeffne(s);
            }
        };
    }

    private static SchirmListe.Zeile z(String t, String w, Runnable r) {
        return new SchirmListe.Zeile(t, w, r);
    }

    private static String jaNein(boolean an) {
        return an ? Texte.t("ein") : Texte.t("aus");
    }

    private SchirmListe.Zeile schalter(String t, final String feld) {
        return z(t, jaNein(e.an(feld)), new Runnable() {
            public void run() {
                e.umschalten(feld);
            }
        });
    }

    // ============================================================ Hauptmenue
    SchirmListe hauptmenue() {
        return new SchirmListe(Texte.t("Menü")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(k.getrennt() ? Texte.t("Verbinden") : k.verbunden() ? Texte.t("Trennen") : Texte.t("Verbinden abbrechen"),
                        (k.ziel != null ? k.ziel : e.ziel()).raum, new Runnable() {
                    public void run() {
                        a.zurHauptseite();
                        verbindenOderTrennen();
                    }
                }).punkt(k.verbunden() ? Farben.GRUEN : k.getrennt() ? Farben.GRAU : Farben.GELB));
                l.add(spracheZeile());
                l.add(z(Texte.t("Chat"), k.ungelesen > 0 ? k.ungelesen + Texte.t(" neu") : "", oeffne(new SchirmChat())));
                l.add(z(Texte.t("Raum wechseln"), TASTE, oeffne(raeume())));
                l.add(z(Texte.t("Serverliste"), TASTE, oeffne(serverliste())));
                l.add(z(Texte.t("Speicherplätze"), TASTE, oeffne(speicher())));
                if (a.maler.klein)
                    l.add(z(Texte.t("Teilnehmer"), k.teilnehmer.size() + "", oeffne(alleTeilnehmer())));
                l.add(z(Texte.t("Status"), STATUS[Math.min(2, k.status())], oeffne(status())));
                if (e.konten().size() > 1) l.add(z(Texte.t("Konto"), e.konto(), oeffne(konten())));
                if (k.frn != null && k.frn.darfVerwalten()) l.add(z(Texte.t("Verwaltung"), TASTE, oeffne(verwaltung())));
                l.add(z(Texte.t("Einstellungen"), TASTE, oeffne(einstellungen())));
                l.add(z(Texte.t("Ereignisse"), TASTE, oeffne(ereignisse())));
                l.add(z(Texte.t("Nach neuer Version suchen"), Kern.VERSION, new Runnable() {
                    public void run() {
                        updateSuchen(true);
                    }
                }));
                l.add(z(Texte.t("Über diese App"), TASTE, oeffne(ueber())));
                l.add(z(Texte.t("App beenden"), "", beenden));
            }
        };
    }

    private final Runnable beenden = new Runnable() {
        public void run() {
            k.beende();
        }
    };

    /** Rechte Taste auf der Hauptseite des P50. */
    SchirmListe ende() {
        return new SchirmListe(Texte.t("App verlassen")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(Texte.t("App beenden"), "", beenden).unter(Texte.t("Trennt die Verbindung")));
                l.add(z(Texte.t("Im Hintergrund weiter"), "", new Runnable() {
                    public void run() {
                        a.zurHauptseite();
                        a.insHintergrund();
                    }
                }).unter(Texte.t("Du hörst weiter mit")));
            }
        };
    }

    void verbindenOderTrennen() {
        if (!k.getrennt()) k.trenne();
        else verbinde(e.ziel());
    }

    void verbinde(Ziel z) {
        if (!e.zugangKomplett()) {
            a.oeffne(zugang());
            a.oeffne(new SchirmFrage(Texte.t("Zugangsdaten fehlen"), Texte.t("Zum Verbinden brauche ich Rufzeichen, E-Mail und Passwort. "
                    + "Noch kein Passwort? Dann alles andere ausfüllen und „Passwort anfordern“ wählen."), "", null));
            return;
        }
        if (k.wechselGesperrt()) {
            k.meldeKurz(k.fragt ? Texte.t("Beim Senden gesperrt") : Texte.t("Bitte kurz warten, der Wechsel läuft"));
            return;
        }
        a.zurHauptseite();
        k.verbinde(z);
    }

    SchirmListe status() {
        return new SchirmListe(Texte.t("Status")) {
            @Override void zeilen(List<Zeile> l) {
                String[] text = {Texte.t("hören und sprechen"), Texte.t("nur hören, Sprechtaste gesperrt"), Texte.t("weder hören noch sprechen")};
                for (int i = 0; i < 3; i++) {
                    final int s = i;
                    l.add(z(STATUS[i], "", new Runnable() {
                        public void run() {
                            k.setzeStatus(s);
                            a.zurueck();
                        }
                    }).unter(text[i]).punkt(STATUS_FARBE[i]).aktiv(k.status() == i));
                }
            }
        };
    }

    // ============================================================ Raeume und Server
    SchirmListe raeume() {
        return new SchirmListe(Texte.t("Raum wechseln")) {
            @Override void zeilen(List<Zeile> l) {
                final Ziel jetzt = k.ziel != null ? k.ziel : e.ziel();
                l.add(Zeile.kopf(jetzt.server));
                for (final String r : k.raeume) l.add(z(r, "", new Runnable() {
                    public void run() {
                        verbinde(new Ziel(jetzt.server, jetzt.port, r));
                    }
                }).aktiv(r.equals(jetzt.raum)));
                if (k.raeume.isEmpty()) l.add(z(Texte.t("Die Räume dieses Servers erscheinen hier nach dem ersten Verbinden."), "", null));
                l.add(Zeile.kopf(Texte.t("Andere")));
                l.add(z(Texte.t("Serverliste"), TASTE, oeffne(serverliste())));
                if (!e.zeilen("zuletzt").isEmpty()) l.add(z(Texte.t("Zuletzt benutzt"), TASTE, oeffne(zuletzt())));
                l.add(z(Texte.t("Von Hand eingeben"), TASTE, new Runnable() {
                    public void run() {
                        serverVonHand(e.ziel(), new ZielFertig() {
                            public void ziel(Ziel z) {
                                verbinde(z);
                            }
                        });
                    }
                }));
            }
        };
    }

    private SchirmListe zuletzt() {
        return new SchirmListe(Texte.t("Zuletzt benutzt")) {
            @Override void zeilen(List<Zeile> l) {
                for (String t : e.zeilen("zuletzt")) {
                    final Ziel p = Ziel.aus(t);
                    if (p != null) l.add(z(p.raum, "", new Runnable() {
                        public void run() {
                            verbinde(p);
                        }
                    }).unter(p.server).aktiv(k.verbunden() && p.equals(k.ziel)));
                }
                l.add(z(Texte.t("Liste leeren"), "", new Runnable() {
                    public void run() {
                        e.setze("zuletzt", "");
                        a.zurueck();
                    }
                }));
            }
        };
    }

    private interface ZielFertig {
        void ziel(Ziel z);
    }

    private void serverVonHand(final Ziel start, final ZielFertig fertig) {
        a.eingabe(Texte.t("Server (Adresse oder Adresse:Port)"), start.server + ":" + start.port, "server", 60, new SchirmTastatur.Fertig() {
            public void text(String t) {
                int d = t.lastIndexOf(':');
                final String host = (d < 0 ? t : t.substring(0, d)).trim();
                int p = 10024;
                try {
                    if (d >= 0) p = Integer.parseInt(t.substring(d + 1).trim());
                } catch (NumberFormatException f) {
                    p = 0;
                }
                if (host.isEmpty() || p < 1 || p > 65535) {
                    k.hinweis(Texte.t("Server"), Texte.t("Diese Adresse ist nicht gültig. Beispiel: frn.example.org:10024"));
                    return;
                }
                final int port = p;
                a.eingabe(Texte.t("Raum"), start.raum, "", 60, new SchirmTastatur.Fertig() {
                    public void text(String r) {
                        if (!r.isEmpty()) fertig.ziel(new Ziel(host, port, r));
                    }
                });
            }
        });
    }

    private List<Sysman.Server> server;
    private String serverMeldung = "";
    private long serverUm = -1000000;
    private boolean serverLaeuft;

    private void serverHolen(boolean sofort) {
        long jetzt = android.os.SystemClock.elapsedRealtime();
        if (serverLaeuft || !sofort && jetzt - serverUm < 60000) return;
        serverLaeuft = true;
        serverUm = jetzt;
        if (server == null) serverMeldung = Texte.t("Lade Serverliste …");
        final String adr = e.s("sysman");
        new Thread(new Runnable() {
            public void run() {
                List<Sysman.Server> l = null;
                String f = "";
                try {
                    l = Sysman.serverliste(adr);
                    Collections.sort(l, new Comparator<Sysman.Server>() {
                        public int compare(Sysman.Server x, Sysman.Server y) {
                            return x.anzahl != y.anzahl ? y.anzahl - x.anzahl : x.host.compareToIgnoreCase(y.host);
                        }
                    });
                } catch (java.io.IOException x) {
                    f = Texte.t("Serverliste nicht abrufbar. Ist das Internet da?\n(") + x.getMessage() + ")";
                }
                final List<Sysman.Server> neu = l;
                final String fehler = f;
                k.haupt.post(new Runnable() {
                    public void run() {
                        serverLaeuft = false;
                        if (neu != null) server = neu;
                        serverMeldung = fehler;
                        k.neu();
                    }
                });
            }
        }).start();
    }

    SchirmListe serverliste() {
        return new SchirmListe(Texte.t("Serverliste")) {
            private String suche = "";

            @Override String rechts() {
                return server == null ? "" : server.size() + Texte.t(" Server");
            }

            @Override void zeilen(List<Zeile> l) {
                serverHolen(false);
                l.add(z(Texte.t("Suchen"), suche.isEmpty() ? TASTE : "„" + suche + "“", new Runnable() {
                    public void run() {
                        a.eingabe(Texte.t("Server, Raum oder Rufzeichen suchen"), suche, "", 30, new SchirmTastatur.Fertig() {
                            public void text(String t) {
                                suche = t;
                            }
                        });
                    }
                }));
                if (!serverMeldung.isEmpty()) l.add(z(serverMeldung, "", null));
                if (server == null) return;
                String s = suche.toLowerCase(java.util.Locale.GERMANY);
                Ziel jetzt = k.ziel != null ? k.ziel : e.ziel();
                for (final Sysman.Server v : server) {
                    boolean passt = v.host.toLowerCase(java.util.Locale.GERMANY).contains(s);
                    String treffer = "";
                    for (Sysman.Raum r : v.raeume) {
                        passt |= r.name.toLowerCase(java.util.Locale.GERMANY).contains(s);
                        if (!s.isEmpty()) for (String wer : r.leute)
                            if (wer.toLowerCase(java.util.Locale.GERMANY).contains(s))
                                treffer += (treffer.isEmpty() ? "" : " · ") + wer + Texte.t(" in ") + r.name;
                    }
                    passt |= !treffer.isEmpty();
                    if (!passt) continue;
                    l.add(z(v.host, v.anzahl + Texte.t(" da"), oeffne(raeumeVon(v)))
                            .unter(!treffer.isEmpty() ? treffer : v.raeume.size() + (v.raeume.size() == 1 ? Texte.t(" Raum") : Texte.t(" Räume"))
                                    + (v.port == 10024 ? "" : Texte.t(" · Port ") + v.port))
                            .aktiv(v.host.equalsIgnoreCase(jetzt.server) && v.port == jetzt.port));
                }
            }
        };
    }

    private SchirmListe raeumeVon(final Sysman.Server v) {
        return new SchirmListe(v.host) {
            @Override void zeilen(List<Zeile> l) {
                for (final Sysman.Raum r : v.raeume) {
                    final Ziel ziel = new Ziel(v.host, v.port, r.name);
                    l.add(z(r.name, r.anzahl + Texte.t(" da"), new Runnable() {
                        public void run() {
                            verbinde(ziel);
                        }
                    }).unter(android.text.TextUtils.join(" · ", r.leute)).aktiv(ziel.equals(k.ziel)));
                }
            }
        };
    }

    // ============================================================ Speicherplaetze
    SchirmListe speicher() {
        return new SchirmListe(Texte.t("Speicherplätze")) {
            @Override void zeilen(List<Zeile> l) {
                for (int i = 1; i <= Einst.PLAETZE; i++) {
                    final int n = i;
                    Ziel p = e.platz(n);
                    l.add(z(n + "  " + (p == null ? Texte.t("leer") : e.platzName(n)), "", oeffne(platz(n)))
                            .unter(p == null ? "" : p.wo() + " · " + p.raum).aktiv(p != null && k.verbunden() && p.equals(k.ziel)));
                }
                l.add(z(Texte.t("Belegte Plätze wählt man auch direkt mit ◀ ▶ oder dem Drehknopf."), "", null));
            }
        };
    }

    private SchirmListe platz(final int n) {
        return new SchirmListe(Texte.t("Speicherplatz ") + n) {
            @Override void zeilen(List<Zeile> l) {
                final Ziel p = e.platz(n);
                final Ziel jetzt = k.ziel != null ? k.ziel : e.ziel();
                if (p != null) l.add(z(Texte.t("Verbinden"), p.raum, new Runnable() {
                    public void run() {
                        verbinde(p);
                    }
                }).unter(p.wo()));
                l.add(z(Texte.t("Hier speichern:"), jetzt.raum, new Runnable() {
                    public void run() {
                        e.platzSetzen(n, jetzt);
                        k.spiele("quittung");
                        a.zurueck();
                    }
                }).unter(jetzt.wo()));
                l.add(z(Texte.t("Server und Raum eintippen"), TASTE, new Runnable() {
                    public void run() {
                        serverVonHand(p != null ? p : jetzt, new ZielFertig() {
                            public void ziel(Ziel z) {
                                e.platzSetzen(n, z);
                            }
                        });
                    }
                }));
                if (p == null) return;
                l.add(z(Texte.t("Beschriftung"), e.platzName(n), new Runnable() {
                    public void run() {
                        a.eingabe(Texte.t("Beschriftung"), e.platzName(n), "", 20, new SchirmTastatur.Fertig() {
                            public void text(String t) {
                                e.setze("speichername." + n, t);
                            }
                        });
                    }
                }));
                l.add(z(Texte.t("Leeren"), "", new Runnable() {
                    public void run() {
                        e.platzSetzen(n, null);
                        a.zurueck();
                    }
                }));
            }
        };
    }

    // ============================================================ Teilnehmer und Chat
    private SchirmListe alleTeilnehmer() {
        return new SchirmListe(Texte.t("Teilnehmer")) {
            @Override void zeilen(List<Zeile> l) {
                for (Map<String, String> t : k.teilnehmer)
                    l.add(z(Kern.feld(t, "ON"), "", oeffne(teilnehmer(t))).unter(Kern.feld(t, "CT"))
                            .punkt(STATUS_FARBE[Math.min(2, Kern.statusVon(t))]).aktiv(k.ich(t)));
                if (l.isEmpty()) l.add(z(Texte.t("Niemand da oder nicht verbunden."), "", null));
            }
        };
    }

    SchirmListe teilnehmer(final Map<String, String> alt) {
        final String id = Kern.feld(alt, "ID"), name = Kern.feld(alt, "ON");
        return new SchirmListe(name) {
            private Map<String, String> frisch() {
                for (Map<String, String> t : k.teilnehmer) if (id.equals(t.get("ID"))) return t;
                return null;
            }

            @Override void zeilen(List<Zeile> l) {
                Map<String, String> t = frisch();
                if (t == null) l.add(z(Texte.t("Nicht mehr im Raum."), "", null));
                else if (!k.ich(t)) {
                    l.add(z(Texte.t("Private Nachricht"), TASTE, new Runnable() {
                        public void run() {
                            chatSchreiben(id, name);
                        }
                    }));
                    if (k.frn != null && k.frn.darfVerwalten()) {
                        if (Kern.stumm(t)) aktion(l, Texte.t("Stummschaltung aufheben"), "UM", id, name, Texte.t("Stummschaltung aufgehoben"), false);
                        else aktion(l, Texte.t("Stummschalten"), "MC", id, name, Texte.t("stummgeschaltet"), true);
                        aktion(l, Texte.t("Sperren (blockieren)"), "BC", id, name, Texte.t("gesperrt"), true);
                        if (!k.frn.zugang.equals("ADMIN")) {
                            boolean admin = false;
                            List<Map<String, String>> al = k.listen.get(Kern.SM_ADMIN);
                            if (al != null) for (Map<String, String> x : al) admin |= id.equals(x.get("ID"));
                            if (admin) aktion(l, Texte.t("Adminrechte entziehen"), "DA", id, name, Texte.t("Adminrechte entzogen"), false);
                            else aktion(l, Texte.t("Adminrechte geben"), "AA", id, name, Texte.t("zum Admin gemacht"), false);
                        }
                    }
                }
                if (t == null) t = alt;
                info(l, Texte.t("Status"), new String[]{"QRV", Texte.t("QRL (hört nur zu)"), "QRT", Texte.t("gesperrt")}[Math.max(0, Math.min(3, Kern.statusVon(t)))]
                        + (Kern.stumm(t) ? Texte.t(", stummgeschaltet") : Kern.darfNicht(t) ? Texte.t(", darf nur hören") : ""));
                info(l, Texte.t("Art / Frequenz"), Kern.feld(t, "BC"));
                info(l, Texte.t("Ort"), Kern.feld(t, "CT") + (Kern.feld(t, "NN").isEmpty() ? "" : ", " + Kern.feld(t, "NN")));
                info(l, Texte.t("Beschreibung"), Kern.feld(t, "DS"));
            }
        };
    }

    private static void info(List<SchirmListe.Zeile> l, String titel, String text) {
        if (!text.trim().isEmpty()) l.add(z(text, titel, null));
    }

    private void aktion(List<SchirmListe.Zeile> l, final String t, final String befehl, final String id, final String name,
                        final String was, final boolean kommentar) {
        l.add(z(t, "", new Runnable() {
            public void run() {
                a.oeffne(new SchirmFrage(t, name + Texte.t("\n\nWirklich?"), Texte.t("Ja"), new Runnable() {
                    public void run() {
                        if (!kommentar) {
                            k.verwalte(befehl, id, name, was, "");
                            return;
                        }
                        a.eingabe(Texte.t("Grund (darf leer sein)"), "", "", 60, new SchirmTastatur.Fertig() {
                            public void text(String g) {
                                k.verwalte(befehl, id, name, was, g);
                            }
                        });
                    }
                }));
            }
        }));
    }

    void chatSchreiben(final String id, final String name) {
        if (!k.verbunden()) {
            k.meldeKurz(Texte.t("Nicht verbunden"));
            return;
        }
        a.eingabe(id.isEmpty() ? Texte.t("Nachricht an alle") : Texte.t("Privat an ") + name, "", "chat", 200, new SchirmTastatur.Fertig() {
            public void text(String t) {
                k.chatSenden(t, id, name);
            }
        });
    }

    // ============================================================ Verwaltung
    private SchirmListe verwaltung() {
        return new SchirmListe(Texte.t("Verwaltung")) {
            @Override void zeilen(List<Zeile> l) {
                if (k.frn != null && k.frn.besitzer()) {
                    List<Map<String, String>> d = k.listen.get(Kern.SM_ZUGRIFF);
                    l.add(z(Texte.t("Zugriffsliste"), d == null ? TASTE : d.size() + "", oeffne(zugriff())));
                    l.add(z(Texte.t("Info-Nachricht"), TASTE, new Runnable() {
                        public void run() {
                            a.eingabe(Texte.t("Info-Nachricht"), k.raumInfo, "info", Einst.laenge("info"), new SchirmTastatur.Fertig() {
                                public void text(String t) {
                                    k.infoSetzen(t);
                                }
                            });
                        }
                    }).unter(k.raumInfo.isEmpty() ? Texte.t("Begrüßung im Raum") : k.raumInfo));
                }
                eintraege(l, Texte.t("Stummliste"), Kern.SM_STUMM, "UM", Texte.t("Stummschaltung aufheben"), Texte.t("Stummschaltung aufgehoben"));
                eintraege(l, Texte.t("Sperrliste"), Kern.SM_SPERRE, "UC", Texte.t("Sperre aufheben"), Texte.t("entsperrt"));
                eintraege(l, Texte.t("Adminliste"), Kern.SM_ADMIN, "DA", Texte.t("Adminrechte entziehen"), Texte.t("Adminrechte entzogen"));
                l.add(z(Texte.t("Stummschalten und Sperren: in der Teilnehmerliste jemanden auswählen."), "", null));
            }
        };
    }

    /** Zugriffsliste des Raums (nur Besitzer): wer hinein und wer sprechen darf. */
    private SchirmListe zugriff() {
        return new SchirmListe(Texte.t("Zugriffsliste")) {
            @Override void zeilen(List<Zeile> l) {
                final String nurListe = Texte.t("Nur Aufgeführte dürfen in den Raum"), nurErlaubte = Texte.t("Nur Erlaubte dürfen sprechen");
                l.add(z(nurListe, jaNein(k.nurListe), new Runnable() {
                    public void run() {
                        k.zugriffSchalter("ENA", !k.nurListe, nurListe);
                    }
                }));
                l.add(z(nurErlaubte, jaNein(k.nurErlaubte), new Runnable() {
                    public void run() {
                        k.zugriffSchalter("TXR", !k.nurErlaubte, nurErlaubte);
                    }
                }));
                l.add(z(Texte.t("Hinzufügen"), TASTE, new Runnable() {
                    public void run() {
                        a.eingabe(Texte.t("E-Mail des Teilnehmers"), "", "email", 60, new SchirmTastatur.Fertig() {
                            public void text(String t) {
                                if (t.contains("@")) k.zugriff("AT", t, Texte.t("zur Zugriffsliste hinzugefügt"));
                                else if (!t.isEmpty()) k.hinweis(Texte.t("Zugriffsliste"), Texte.t("Das ist keine E-Mail-Adresse."));
                            }
                        });
                    }
                }));
                List<Map<String, String>> d = k.listen.get(Kern.SM_ZUGRIFF);
                if (d == null) return;
                l.add(Zeile.kopf(Texte.t("Aufgeführt (") + d.size() + ")"));
                for (Map<String, String> t : d) {
                    final String mail = Kern.feld(t, Kern.feld(t, "ID").isEmpty() ? "EA" : "ID");
                    if (mail.isEmpty()) continue;           // ohne Adresse haengt der Server beim Befehl
                    boolean darf = "0".equals(t.get("AI"));
                    l.add(z(mail, darf ? Texte.t("spricht") : Texte.t("hört nur"), oeffne(zugriffVon(mail))).unter(Kern.feld(t, "ON"))
                            .punkt(darf ? Farben.GRUEN : Farben.GRAU));
                }
            }
        };
    }

    private SchirmListe zugriffVon(final String mail) {
        return new SchirmListe(mail) {
            @Override void zeilen(List<Zeile> l) {
                boolean da = false, darf = false;
                List<Map<String, String>> d = k.listen.get(Kern.SM_ZUGRIFF);
                if (d != null) for (Map<String, String> t : d)
                    if (mail.equals(Kern.feld(t, Kern.feld(t, "ID").isEmpty() ? "EA" : "ID"))) {
                        da = true;
                        darf = "0".equals(t.get("AI"));
                    }
                if (!da) {
                    l.add(z(Texte.t("Nicht mehr in der Liste."), "", null));
                    return;
                }
                final boolean jetzt = darf;
                l.add(z(Texte.t("Darf sprechen"), jaNein(jetzt), new Runnable() {
                    public void run() {
                        k.zugriff(jetzt ? "RTX" : "ETX", mail, jetzt ? Texte.t("darf nicht mehr sprechen") : Texte.t("darf jetzt sprechen"));
                    }
                }));
                l.add(z(Texte.t("Aus der Liste entfernen"), "", new Runnable() {
                    public void run() {
                        a.oeffne(new SchirmFrage(Texte.t("Aus der Liste entfernen"), mail + Texte.t("\n\nWirklich?"), Texte.t("Ja"), new Runnable() {
                            public void run() {
                                k.zugriff("DT", mail, Texte.t("aus der Zugriffsliste entfernt"));
                            }
                        }));
                    }
                }));
            }
        };
    }

    private void eintraege(List<SchirmListe.Zeile> l, String titel, int kenn, String befehl, String frage, String was) {
        List<Map<String, String>> d = k.listen.get(kenn);
        if (d == null) return;
        l.add(SchirmListe.Zeile.kopf(titel + " (" + d.size() + ")"));
        for (Map<String, String> t : d) {
            String id = Kern.feld(t, "ID"), name = Kern.feld(t, "ON");
            if (id.isEmpty()) continue;
            aktion(l, frage, befehl, id, name, was, false);
            SchirmListe.Zeile z = l.get(l.size() - 1);
            z.titel = name.isEmpty() ? id : name;
            z.unter = frage;
        }
    }

    // ============================================================ Einstellungen
    SchirmListe einstellungen() {
        return new SchirmListe(Texte.t("Einstellungen")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(Texte.t("Zugangsdaten"), e.zugangKomplett() ? e.s("rufzeichen") : Texte.t("ausfüllen"), oeffne(zugang())));
                l.add(z(Texte.t("Konten"), e.konto(), oeffne(konten())));
                l.add(z(Texte.t("Sprechtaste und Tasten"), TASTE, oeffne(tasten())));
                l.add(z(Texte.t("Ton und Mikrofon"), TASTE, oeffne(ton())));
                l.add(z(Texte.t("Farbmodus"), Texte.t(e.s("farbmodus")), oeffne(farbe())));
                l.add(spracheZeile());
                if (!a.maler.klein) l.add(z(Texte.t("Schriftgröße"), e.zahl("groesse", 100) + " %", new Runnable() {
                    public void run() {
                        int g = e.zahl("groesse", 100);
                        e.setze("groesse", g < 100 ? "100" : g < 115 ? "115" : g < 130 ? "130" : "85");
                        a.groesseNeu();
                    }
                }));
                l.add(schalter(Texte.t("Beim Start verbinden"), "auto_verbinden"));
                l.add(schalter(Texte.t("Nach Abbruch neu verbinden"), "neu_verbinden"));
                l.add(bildschirmZeile(Texte.t("Bildschirm")));
                l.add(z(Texte.t("Dauerbetrieb im Hintergrund"), akkuFrei() ? TASTE : Texte.t("einrichten"), oeffne(dauerbetrieb())).unter(Texte.t("Damit Android die Verbindung nicht schlafen legt")));
            }
        };
    }

    /** Heisst in jeder Sprache "Language", damit man sie auch findet, wenn man die eingestellte nicht versteht. */
    private SchirmListe.Zeile spracheZeile() {
        return z("Language", Texte.NAMEN[java.util.Arrays.asList(Texte.SPRACHEN).indexOf(Texte.sprache())], oeffne(sprache())).welt();
    }

    private SchirmListe sprache() {
        return new SchirmListe("Language") {
            @Override void zeilen(List<Zeile> l) {
                for (int i = 0; i < Texte.SPRACHEN.length; i++) {
                    final String s = Texte.SPRACHEN[i];
                    l.add(z(Texte.NAMEN[i], "", new Runnable() {
                        public void run() {
                            e.setze("sprache", s);
                            Texte.waehle(k.ctx, s);
                            k.spracheNeu();
                            a.zurHauptseite();
                        }
                    }).aktiv(s.equals(Texte.sprache())));
                }
            }
        };
    }

    // ---------- Konten
    private boolean nurGetrennt() {
        if (k.getrennt()) return true;
        k.hinweis(Texte.t("Gesperrt"), Texte.t("Die Zugangsdaten lassen sich nur ändern, wenn du nicht verbunden bist. Erst trennen."));
        return false;
    }

    SchirmListe konten() {
        return new SchirmListe(Texte.t("Konten")) {
            @Override void zeilen(List<Zeile> l) {
                for (final String n : e.konten()) l.add(z(n, n.equals(e.konto()) ? e.s("rufzeichen") : e.s("konto." + n + ".rufzeichen"),
                        new Runnable() {
                    public void run() {
                        kontoWechseln(n);
                    }
                }).aktiv(n.equals(e.konto())));
                l.add(z(Texte.t("Neues Konto"), TASTE, new Runnable() {
                    public void run() {
                        if (nurGetrennt()) kontoName(Texte.t("Name für das Konto"), "", true);
                    }
                }));
                l.add(z(Texte.t("Konto umbenennen"), e.konto(), new Runnable() {
                    public void run() {
                        if (nurGetrennt()) kontoName(Texte.t("Konto umbenennen"), e.konto(), false);
                    }
                }));
                if (e.konten().size() > 1) l.add(z(Texte.t("Konto löschen"), e.konto(), new Runnable() {
                    public void run() {
                        if (nurGetrennt()) a.oeffne(new SchirmFrage(Texte.t("Konto löschen"), e.konto() + Texte.t("\n\nWirklich?"), Texte.t("Ja"), new Runnable() {
                            public void run() {
                                e.kontoLoeschen();
                                kontoAnders();
                            }
                        }));
                    }
                }));
                l.add(z(Texte.t("Jedes Konto hat eigene Zugangsdaten und einen eigenen Systemmanager."), "", null));
            }
        };
    }

    private void kontoName(String frage, final String alt, final boolean neu) {
        a.eingabe(frage, alt, "", 20, new SchirmTastatur.Fertig() {
            public void text(String t) {
                if (t.isEmpty() || t.equals(alt)) return;
                if (neu ? !e.kontoNeu(t) : !e.kontoUmbenennen(t)) {
                    k.hinweis(Texte.t("Konten"), Texte.t("Diesen Namen gibt es schon."));
                } else if (neu) {
                    kontoAnders();
                    a.oeffne(zugang());
                }
            }
        });
    }

    private void kontoAnders() {
        server = null;
        serverUm = -1000000;
        k.neu();
    }

    /** Anderes Konto nehmen; wer verbunden ist, wird damit neu angemeldet (mit der ueblichen Pause). */
    void kontoWechseln(String n) {
        if (n.equals(e.konto())) return;
        if (k.wechselGesperrt()) {
            k.meldeKurz(k.fragt ? Texte.t("Beim Senden gesperrt") : Texte.t("Bitte kurz warten, der Wechsel läuft"));
            a.zurHauptseite();
            return;
        }
        boolean neu = !k.getrennt();
        if (neu) k.trenne();
        e.kontoWechseln(n);
        kontoAnders();
        k.ereignis(Texte.t("Konto gewechselt: ") + n + " (" + e.s("rufzeichen") + ")");
        a.zurHauptseite();
        if (neu || !e.zugangKomplett()) verbinde(e.ziel());
        else k.meldeKurz(Texte.t("Konto gewechselt: ") + n);
    }

    private SchirmListe.Zeile feld(String titel, final String feld, String wert) {
        return feld(titel, titel, feld, wert);
    }

    private SchirmListe.Zeile feld(final String titel, final String frage, final String feld, String wert) {
        return z(titel, wert.isEmpty() ? "–" : wert, new Runnable() {
            public void run() {
                if (!nurGetrennt()) return;
                a.eingabe(frage, e.s(feld), feld, Einst.laenge(feld), new SchirmTastatur.Fertig() {
                    public void text(String t) {
                        e.setze(feld, Einst.pruefe(feld, t));
                    }
                });
            }
        });
    }

    SchirmListe zugang() {
        return new SchirmListe(Texte.t("Zugangsdaten")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(feld(Texte.t("Rufzeichen"), "rufzeichen", e.s("rufzeichen")));
                l.add(feld(Texte.t("Vorname"), "name", e.s("name")));
                l.add(feld(Texte.t("E-Mail"), "email", e.s("email")));
                l.add(feld(Texte.t("Passwort"), "passwort", e.s("passwort")));
                l.add(feld(Texte.t("Stadt"), "stadt", e.s("stadt")));
                l.add(feld(Texte.t("Stadtteil / Locator"), Texte.t("Stadtteil oder Locator"), "stadtteil", e.s("stadtteil")));
                l.add(feld(Texte.t("Land"), "land", e.s("land")));
                l.add(feld(Texte.t("Beschreibung"), "beschreibung", e.s("beschreibung")));
                l.add(z(Texte.t("Systemmanager"), sysmanName(), oeffne(sysman())));
                l.add(z(Texte.t("Passwort anfordern"), Texte.t("per E-Mail"), new Runnable() {
                    public void run() {
                        passwortAnfordern();
                    }
                }));
                l.add(z(Texte.t("Andere sehen: ") + Einst.KENNUNG + " " + e.s("beschreibung"), "", null));
            }
        };
    }

    private String sysmanName() {
        for (String[] s : Sysman.EINGEBAUT) if (s[1].equals(e.s("sysman"))) return Texte.t(s[0]);
        return e.s("sysman");
    }

    private SchirmListe sysman() {
        return new SchirmListe(Texte.t("Systemmanager")) {
            @Override void zeilen(List<Zeile> l) {
                for (final String[] s : Sysman.EINGEBAUT) l.add(z(Texte.t(s[0]), "", new Runnable() {
                    public void run() {
                        waehle(s[1]);
                    }
                }).unter(s[1]).aktiv(s[1].equals(e.s("sysman"))));
                l.add(z(Texte.t("Eigene Adresse"), TASTE, new Runnable() {
                    public void run() {
                        a.eingabe(Texte.t("Systemmanager (Adresse:Port)"), e.s("sysman"), "server", 60, new SchirmTastatur.Fertig() {
                            public void text(String t) {
                                if (!t.isEmpty()) waehle(t);
                            }
                        });
                    }
                }));
            }

            private void waehle(String adr) {
                e.setze("sysman", adr);
                server = null;
                serverUm = -1000000;
                a.schliesse(this);
            }
        };
    }

    private void passwortAnfordern() {
        String fehlt = Sysman.fehlt(e);
        if (!fehlt.isEmpty()) {
            k.hinweis(Texte.t("Passwort anfordern"), Texte.t("Bitte erst ausfüllen:\n") + fehlt.trim());
            return;
        }
        a.oeffne(new SchirmFrage(Texte.t("Passwort anfordern"), Texte.t("Deine Angaben gehen an ") + e.s("sysman") + ":\n\n" + e.rufName() + "\n"
                + e.s("email") + "\n" + e.s("land") + ", " + e.stadtTeil() + Texte.t("\n\nDas Passwort kommt dann per E-Mail."),
                Texte.t("Anfordern"), new Runnable() {
            public void run() {
                k.meldeKurz(Texte.t("Frage Passwort an …"));
                new Thread(new Runnable() {
                    public void run() {
                        String t;
                        try {
                            t = Sysman.passwortAnfordern(e);
                        } catch (java.io.IOException x) {
                            t = Texte.t("Der Systemmanager ist nicht erreichbar: ") + x.getMessage();
                        }
                        final String text = t;
                        k.haupt.post(new Runnable() {
                            public void run() {
                                k.hinweis(Texte.t("Passwort anfordern"), text);
                            }
                        });
                    }
                }).start();
            }
        }));
    }

    private SchirmListe farbe() {
        return new SchirmListe(Texte.t("Farbmodus")) {
            @Override void zeilen(List<Zeile> l) {
                for (final String n : Farben.NAMEN) l.add(z(Texte.t(n), "", new Runnable() {
                    public void run() {
                        e.setze("farbmodus", n);
                        a.farbenNeu();
                    }
                }).punkt(new Farben(n).akzent).aktiv(n.equals(e.s("farbmodus"))));
            }
        };
    }

    // ---------- Tasten
    void anlernen(String was, String feld) {
        SchirmAnlernen s = new SchirmAnlernen(was, feld);
        a.oeffne(s);
        s.starte();
    }

    private SchirmListe.Zeile lernZeile(String titel, final String lernen, final String feld) {
        return z(titel, "", new Runnable() {
            public void run() {
                anlernen(lernen, feld);
            }
        }).unter(Tasten.name(e.s(feld)));
    }

    SchirmListe tasten() {
        return new SchirmListe(Texte.t("Sprechtaste und Tasten")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(lernZeile(Texte.t("Sprechtaste"), Texte.t("Sprechtaste anlernen"), "taste_ptt"));
                l.add(z(Texte.t("Sprechtaste arbeitet"), e.an("einrasten") ? Texte.t("einrasten") : Texte.t("halten"), new Runnable() {
                    public void run() {
                        k.ptt(false);
                        e.umschalten("einrasten");
                    }
                }).unter(e.an("einrasten") ? Texte.t("drücken = an, noch mal = aus") : Texte.t("senden, solange gedrückt")));
                l.add(z(Texte.t("Auch außerhalb der App"), jaNein(TastenDienst.aktiv), new Runnable() {
                    public void run() {
                        dienstAnbieten();
                    }
                }));
                l.add(z(Texte.t("Bildschirm an bei Empfang"), jaNein(e.an("licht_empfang")), new Runnable() {
                    public void run() {
                        e.umschalten("licht_empfang");
                    }
                }).unter(Texte.t("Die PTT geht dann sofort zum Antworten")));
                l.add(bildschirmZeile(Texte.t("Bildschirm")).unter(Texte.t("Bei „nur schwarz“ geht die PTT sofort")));
                l.add(z(Texte.t("Tasten prüfen"), "›", oeffne(pruefen())));
                l.add(lernZeile(Texte.t("Nächster Raum"), Texte.t("Nächster Raum anlernen"), "taste_vor"));
                l.add(lernZeile(Texte.t("Voriger Raum"), Texte.t("Voriger Raum anlernen"), "taste_zurueck"));
                l.add(z(Texte.t("Alle Tasten löschen"), "", new Runnable() {
                    public void run() {
                        for (String f : new String[]{"taste_ptt", "taste_vor", "taste_zurueck"}) e.setze(f, "");
                        Tasten.vergesse(e);
                        k.tasten.rundrufeAnmelden();
                    }
                }));
                l.add(z(Texte.t("„Nächster“ und „Voriger Raum“ sind für einen Drehknopf oder Seitentasten gedacht."), "", null));
            }
        };
    }

    /** Zeigt, was vom Geraet wirklich ankommt. Damit laesst sich ein unbekanntes Geraet einordnen. */
    private SchirmListe pruefen() {
        return new SchirmListe(Texte.t("Tasten prüfen")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(Tasten.name(e.s("taste_ptt")), Texte.t("Sprechtaste"), null));
                l.add(z(k.tasten.zweiterWeg() ? Tasten.name(e.s("taste_ptt_ruf")) : Texte.t("keiner gefunden"),
                        Texte.t("Zweiter Weg (geht auch im Dunkeln)"), null));
                l.add(z(TastenDienst.aktiv ? Texte.t("ein") : Texte.t("aus"), "FRN-PTT", null));
                for (Tasten.Signal s : k.tasten.signale)
                    l.add(z(Tasten.name(s.kennung) + (s.runter ? Texte.t(" gedrückt") : Texte.t(" losgelassen")),
                            s.uhr + "  " + (s.dunkel ? Texte.t("Bildschirm dunkel") : Texte.t("Bildschirm an")), null));
                if (k.tasten.signale.isEmpty()) l.add(z(Texte.t("Drücke die PTT einmal bei hellem und einmal bei dunklem "
                        + "Bildschirm. Hier steht dann, was angekommen ist."), "", null));
            }
        };
    }

    void dienstAnbieten() {
        a.oeffne(new SchirmFrage(Texte.t("Sprechtaste immer"), Texte.t("Damit die Sprechtaste auch geht, wenn eine andere App vorne ist:\n\n"
                + "1. „Öffnen“ wählen\n2. In der Liste „FRN-PTT“ suchen (eventuell unter „Installierte Apps“)\n"
                + "3. Einschalten und bestätigen\n4. Mit Zurück hierher\n\nDie App liest dabei keine Bildschirminhalte."),
                Texte.t("Öffnen"), new Runnable() {
            public void run() {
                a.starte(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            }
        }));
    }

    // ---------- Ton
    private SchirmListe ton() {
        return new SchirmListe(Texte.t("Ton und Mikrofon")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(Texte.t("Mikrofon-Verstärkung"), "× " + e.zahl("mikro", 2), new Runnable() {
                    public void run() {
                        e.setze("mikro", String.valueOf(e.zahl("mikro", 2) % 10 + 1));
                    }
                }).unter(Texte.t("Beim Sprechen soll der Balken grün bis gelb sein")));
                l.add(z(Texte.t("Mikrofon testen"), TASTE, new Runnable() {
                    public void run() {
                        SchirmMikro s = new SchirmMikro();
                        a.oeffne(s);
                        s.starte();
                    }
                }));
                l.add(schalter(Texte.t("Signaltöne"), "toene"));
                l.add(z(Texte.t("Einzelne Töne"), TASTE, oeffne(toene())));
                l.add(z(Texte.t("Lautstärke der Töne"), e.zahl("ton_laut", 100) + " %", new Runnable() {
                    public void run() {
                        e.setze("ton_laut", String.valueOf(e.zahl("ton_laut", 100) % 100 + 20));
                        k.spiele("quittung");
                    }
                }));
                l.add(schalter(Texte.t("Stundenansage"), "stundenansage"));
                l.add(z(Texte.t("Ansage anhören"), "", new Runnable() {
                    public void run() {
                        k.ansage(java.util.Calendar.getInstance().get(java.util.Calendar.HOUR_OF_DAY));
                    }
                }));
                l.add(z(Texte.t("Die Lautstärke stellst du mit den Lautstärketasten oder dem Regler am Gerät ein."), "", null));
            }
        };
    }

    private SchirmListe toene() {
        return new SchirmListe(Texte.t("Einzelne Töne")) {
            @Override void zeilen(List<Zeile> l) {
                for (int i = 0; i < Signale.ART.length; i++) {
                    final String art = Signale.ART[i];
                    final boolean an = !"0".equals(e.s("ton." + art));
                    l.add(z(Signale.name(i), jaNein(an), new Runnable() {
                        public void run() {
                            e.setze("ton." + art, an ? "0" : "1");
                            if (!an) k.spiele(art);
                        }
                    }));
                }
                l.add(z(Texte.t("Beim Einschalten hörst du den Ton."), "", null));
                l.add(z("Android/data/" + a.getPackageName() + "/files", Texte.t("Eigene Töne und Ansagen"), null));
                String namen = android.text.TextUtils.join(", ", Signale.ART);
                l.add(z(Texte.t("Am PC per USB in diesen Ordner legen: toene/NAME.wav und ansagen/stunde_00.wav bis stunde_23.wav "
                        + "(Englisch ansagen/en, Spanisch ansagen/es). NAME ist: ") + namen, "", null));
            }
        };
    }

    // ---------- Akku
    boolean akkuFrei() {
        PowerManager pm = (PowerManager) a.getSystemService(android.content.Context.POWER_SERVICE);
        return pm.isIgnoringBatteryOptimizations(a.getPackageName());
    }

    private String[] bildschirmArten() {
        return new String[]{Texte.t("geht normal aus"), Texte.t("nur schwarz"), Texte.t("immer an")};
    }

    private SchirmListe.Zeile bildschirmZeile(String titel) {
        return z(titel, bildschirmArten()[a.bildschirmArt()], oeffne(bildschirm()));
    }

    private SchirmListe bildschirm() {
        return new SchirmListe(Texte.t("Bildschirm")) {
            @Override void zeilen(List<Zeile> l) {
                String[] was = {Texte.t("Wie im Gerät eingestellt"), Texte.t("Verbunden nach 20 Sekunden schwarz statt aus"),
                        Texte.t("Bleibt hell, solange die App vorne ist")};
                final SchirmListe ich = this;
                for (int i = 0; i < was.length; i++) {
                    final String art = String.valueOf(i);
                    l.add(z(bildschirmArten()[i], "", new Runnable() {
                        public void run() {
                            e.setze("abdunkeln", art);
                            a.schliesse(ich);
                        }
                    }).unter(was[i]).aktiv(a.bildschirmArt() == i));
                }
            }
        };
    }

    /** Alles, was Android und der Hersteller brauchen, damit die App bei dunklem Bildschirm weiterlaeuft. */
    SchirmListe dauerbetrieb() {
        return new SchirmListe(Texte.t("Dauerbetrieb im Hintergrund")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(Texte.t("1. Akku-Ausnahme"), akkuFrei() ? Texte.t("erlaubt") : Texte.t("erlauben"), new Runnable() {
                    public void run() {
                        akkuFragen();
                    }
                }).unter(Texte.t("Android fragt nach, bitte zulassen")));
                l.add(z(Texte.t("2. Stromsparen des Herstellers"), TASTE, new Runnable() {
                    public void run() {
                        a.oeffne(new SchirmFrage(Texte.t("Stromsparen des Herstellers"), Wache.anleitung(), Texte.t("Öffnen"), new Runnable() {
                            public void run() {
                                Wache.seiteOeffnen(a);
                            }
                        }));
                    }
                }).unter(Texte.t("Autostart und Hintergrund erlauben")));
                l.add(z(Texte.t("3. App-Seite von Android"), Wache.eingeschraenkt(a) ? Texte.t("eingeschränkt") : TASTE, new Runnable() {
                    public void run() {
                        Wache.appSeite(a);
                    }
                }).unter(Texte.t("Unter Akku „Nicht eingeschränkt“ wählen")));
                l.add(bildschirmZeile(Texte.t("4. Bildschirm")).unter(Texte.t("Wenn 1 bis 3 nicht helfen: nur schwarz oder immer an")));
            }
        };
    }

    void akkuFragen() {
        if (akkuFrei()) return;
        if (!a.starte(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                Uri.parse("package:" + a.getPackageName()))))
            a.starte(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
    }

    // ============================================================ Ereignisse, Ueber
    private SchirmListe ereignisse() {
        return new SchirmListe(Texte.t("Ereignisse")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(Texte.t("Wodurch geöffnet?"), TASTE, oeffne(starts())));
                for (String s : k.ereignisse) l.add(z(s.substring(10), s.substring(0, 8), null));
                if (l.size() == 1) l.add(z(Texte.t("Noch nichts passiert."), "", null));
            }
        };
    }

    /** Bleibt auch ueber das Beenden hinaus erhalten. */
    private SchirmListe starts() {
        return new SchirmListe(Texte.t("Wodurch geöffnet?")) {
            @Override void zeilen(List<Zeile> l) {
                for (String s : e.zeilen("starts")) {
                    String[] t = s.split("\\|", 3);
                    if (t.length == 3) l.add(z(t[1], t[0], null).unter(t[2]));
                }
            }
        };
    }

    private SchirmListe ueber() {
        return new SchirmListe(Texte.t("Über diese App")) {
            @Override void zeilen(List<Zeile> l) {
                l.add(z(Texte.t("FRN-Client für Android, Version ") + Kern.VERSION, Texte.t("Version"), null));
                l.add(z(Texte.t("Marizio, DL9LA. Freie Software unter der GPL Version 3 oder neuer. Quelltext: github.com/MarizioDL9LA/FRN-Client. Privates Projekt ohne Support und ohne Gewähr."),
                        Texte.t("Von"), null));
                l.add(z("Android " + Build.VERSION.RELEASE + ", " + Build.MANUFACTURER + " " + Build.MODEL + Texte.t(", Bildschirm ")
                        + a.bildschirmArt(), Texte.t("Gerät"), null));
                l.add(z(Texte.t("Lizenzen lesen"), TASTE, new Runnable() {
                    public void run() {
                        a.oeffne(new SchirmFrage(Texte.t("Lizenzen"), a.datei("LIZENZEN.txt"), "", null));
                    }
                }));
                l.add(z(Texte.t("GPL Version 3 lesen"), TASTE, new Runnable() {
                    public void run() {
                        a.oeffne(new SchirmFrage(Texte.t("GPL Version 3"), a.datei("GPL-3.txt"), "", null));
                    }
                }));
            }
        };
    }

    // ============================================================ Update
    private boolean suchtUpdate;

    void updateSuchen(final boolean vonHand) {
        if (suchtUpdate) return;
        suchtUpdate = true;
        if (vonHand) k.meldeKurz(Texte.t("Suche neue Version …"));
        new Thread(new Runnable() {
            public void run() {
                Update u = null;
                String f = null;
                try {
                    u = Update.suche();
                } catch (java.io.IOException x) {
                    f = x.getMessage() == null ? Texte.t("Keine Verbindung") : x.getMessage();
                }
                final Update neu = u;
                final String fehler = f;
                k.haupt.post(new Runnable() {
                    public void run() {
                        suchtUpdate = false;
                        if (neu != null) anbieten(neu);
                        else if (vonHand) k.hinweis(Texte.t("Neue Version"), fehler != null ? Texte.t("Suche nicht möglich: ") + fehler
                                : Texte.t("Du hast die neueste Version (") + Kern.VERSION + ").");
                    }
                });
            }
        }).start();
    }

    private void anbieten(final Update u) {
        a.oeffne(new SchirmFrage(Texte.t("Neue Version ") + u.version, Texte.t("Du hast Version ") + Kern.VERSION + Texte.t(". Soll ich die neue Version "
                + "laden und installieren? Deine Einstellungen bleiben erhalten.\n\nEine laufende Verbindung wird dabei getrennt."),
                Texte.t("Installieren"), new Runnable() {
            public void run() {
                if (Build.VERSION.SDK_INT >= 26 && !a.getPackageManager().canRequestPackageInstalls()) {
                    a.oeffne(new SchirmFrage(Texte.t("Einmal erlauben"), Texte.t("Android fragt, ob der FRN-Client Apps installieren darf. "
                            + "Bitte einschalten, zurückgehen und die Suche nach der neuen Version noch einmal starten."), Texte.t("Öffnen"),
                            new Runnable() {
                        public void run() {
                            a.starte(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                    Uri.parse("package:" + a.getPackageName())));
                        }
                    }));
                    return;
                }
                laden(u);
            }
        }));
    }

    void downloadSeite(String warum) {
        a.oeffne(new SchirmFrage(Texte.t("Update"), warum + "\n\n" + Texte.t("Du kannst die neue Version auch von der Download-Seite "
                + "holen und dort antippen. Deine Einstellungen bleiben erhalten."), Texte.t("Download-Seite"), new Runnable() {
            public void run() {
                a.starte(new Intent(Intent.ACTION_VIEW, Uri.parse(Update.SEITE)));
            }
        }));
    }

    private void laden(final Update u) {
        a.zurHauptseite();                           // dort steht der Fortschritt
        k.meldeKurz(Texte.t("Lade Version ") + u.version + " …");
        new Thread(new Runnable() {
            public void run() {
                try {
                    u.laden(k.ctx, new Update.Fortschritt() {
                        int zuletzt = -10;

                        public void prozent(final int p) {
                            if (p < zuletzt + 10) return;
                            zuletzt = p;
                            k.haupt.post(new Runnable() {
                                public void run() {
                                    k.meldeKurz(Texte.t("Lade Version ") + u.version + ": " + p + " %");
                                }
                            });
                        }
                    });
                    if (Update.selbstMoeglich()) {
                        try {
                            Update.einreichen(k.ctx);
                            return;
                        } catch (java.io.IOException | RuntimeException x) {
                            // dann ueber den Installer des Geraets
                        }
                    }
                    k.haupt.post(new Runnable() {
                        public void run() {
                            a.installerOeffnen();
                        }
                    });
                } catch (final Exception x) {
                    k.haupt.post(new Runnable() {
                        public void run() {
                            downloadSeite(Texte.t("Hat nicht geklappt: ") + x.getMessage());
                        }
                    });
                }
            }
        }).start();
    }
}
