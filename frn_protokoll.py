"""
FRN-Protokoll-Baustein (eigener Nachbau, Stand Stufe 5).

Enthaelt alles, was zum Gespraech mit einem FRN-Server noetig ist:
verbinden, anmelden, Ping, Listen empfangen, Chat und Status.
Die spaetere Oberflaeche benutzt genau diesen Baustein.

Ereignisse werden an eine Rueckruf-Funktion gemeldet: melde(art, daten)
  "teilnehmer"  -> Liste von Woerterbuechern (ON, BC, S, ID, ...)
  "raeume"      -> Liste von Raumnamen
  "chat"        -> {"von": Name, "id": Absender-ID, "text": ..., "privat": bool}
  "spricht"     -> {"nr": Nummer, "wer": Woerterbuch oder None, "gsm": 325 Byte Ton}
  "liste"       -> {"art": Name der Liste, "zeilen": [...]}
  "getrennt"    -> Grund als Text
"""

import re
import socket
import threading
import time

KODIERUNG = "cp1252"          # der Server arbeitet mit Windows-1252
AUDIO_BYTES = 325             # 5 GSM-Bloecke zu je 65 Byte
PING_ALLE_SEKUNDEN = 3
LOG_MAX = 20 * 1024 * 1024    # Mitschnitt: ab 20 MB von vorne

LISTEN_NAMEN = {6: "Admin-Liste", 7: "Zugangsliste", 8: "Sperrliste",
                9: "Stummschalt-Liste", 10: "Zugangsmodus", 11: "Raum-Info"}

STATUS_ONLINE = 0
STATUS_ABWESEND = 1


def text_aus(rohdaten):
    try:
        return rohdaten.decode("utf-8")
    except UnicodeDecodeError:
        return rohdaten.decode(KODIERUNG, errors="replace")


def felder(zeile):
    """Macht aus '<ON>DL9LA</ON><NN>Germany</NN>' ein Woerterbuch."""
    return dict(re.findall(r"<(\w+)>(.*?)</\1>", zeile, re.S))


def xml_text(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&apos;"))


class AnmeldeFehler(Exception):
    pass


class FrnClient:
    def __init__(self, melde, logdatei="frn_mitschnitt.log"):
        self.melde = melde
        self.logdatei = logdatei
        self.sock = None
        self.puffer = b""
        self._cr_offen = False            # letzte Zeile endete mit \r, ein folgendes \n gehört noch dazu
        self.lauf = False
        self.sendesperre = threading.Lock()
        self.teilnehmer = []
        self.raeume = []
        self.eigene_id = None
        self.raum = None
        self._passwort = None
        self._log = None
        self.sendeerlaubnis = threading.Event()
        self.abgemeldet = threading.Event()      # gesetzt, sobald die Verbindung sauber zu ist
        self.abgemeldet.set()
        self._empfaenger = None

    # ------------------------------------------------------------ Verbindung
    def verbinden(self, server, port, daten, passwort):
        """daten: Woerterbuch mit email, rufzeichen, raum, band, beschreibung,
        land, stadt, version, client_typ. Gibt die Login-Antwort zurueck."""
        self._passwort = passwort
        self._log = open(self.logdatei, "a", encoding="utf-8")
        self._log_schreiben(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} "
                            f"Verbindung zu {server}:{port} =====")
        self.sock = socket.create_connection((server, port), timeout=15)
        self.sock.settimeout(0.5)
        self.puffer = b""
        self._cr_offen = False            # letzte Zeile endete mit \r, ein folgendes \n gehört noch dazu

        werte = [("VX", daten.get("version", "2014003")), ("EA", daten["email"]),
                 ("PW", passwort), ("ON", daten["rufzeichen"]),
                 ("CL", daten.get("client_typ", "0")), ("BC", daten.get("band", "PC Only")),
                 ("DS", daten.get("beschreibung", "")), ("NN", daten.get("land", "")),
                 ("CT", daten.get("stadt", "")), ("NT", daten["raum"])]
        self._sende("CT:" + "".join(f"<{k}>{w}</{k}>" for k, w in werte))

        version = self._zeile(frist=15)
        antwort = felder(self._zeile(frist=15))
        ergebnis = antwort.get("AL", "")
        if ergebnis in ("WRONG", "BLOCK", "NOK"):
            self.trennen()
            texte = {"WRONG": "Passwort oder E-Mail falsch.",
                     "BLOCK": "Dieses Konto ist auf dem Server gesperrt.",
                     "NOK": "Der Server hat die Anmeldung abgelehnt."}
            fehler = AnmeldeFehler(texte[ergebnis])
            fehler.code = ergebnis
            raise fehler
        self.eigene_id = antwort.get("ID")
        self.zugang = ergebnis            # OWNER, NETOWNER, ADMIN oder OK
        self.raum = antwort.get("NT", daten["raum"])
        antwort["_version"] = version

        self._sende("RX0")
        self.lauf = True
        self.abgemeldet.clear()
        self._empfaenger = threading.Thread(target=self._empfangsschleife, daemon=True)
        self._empfaenger.start()
        threading.Thread(target=self._pingschleife, daemon=True).start()
        return antwort

    def trennen(self):
        """Abmelden. Kehrt sofort zurueck; das saubere Schliessen (Server bestaetigt
        das Ende der Verbindung) laeuft im Hintergrund, fertig = self.abgemeldet."""
        sock, war_aktiv = self.sock, self.lauf
        self.lauf = False
        if not sock:
            self.abgemeldet.set()
            return
        if war_aktiv:
            try:
                with self.sendesperre:
                    sock.sendall(b"RX0\r\n")
            except OSError:
                pass
        threading.Thread(target=self._sauber_schliessen, args=(sock,), daemon=True).start()

    def _sauber_schliessen(self, sock, frist=4.0):
        """Schreibseite schliessen und warten, bis der Server die Verbindung ebenfalls
        beendet hat. So ist die alte Anmeldung weg, bevor eine neue kommt."""
        ende = time.time() + frist
        if self._empfaenger and self._empfaenger is not threading.current_thread():
            self._empfaenger.join(timeout=1.0)
        try:
            sock.shutdown(socket.SHUT_WR)
            while time.time() < ende:
                try:
                    if not sock.recv(65536):
                        break                      # Server hat zugemacht
                except socket.timeout:
                    continue
        except OSError:
            pass
        try:
            sock.close()
        except OSError:
            pass
        if self.sock is sock:
            self.sock = None
        if self._log:
            self._log_schreiben("== abgemeldet ==")
            self._log.close()
            self._log = None
        self.abgemeldet.set()

    # ------------------------------------------------------------ Befehle
    def chat(self, text, an_id=""):
        """Leere an_id = an alle im Raum, sonst private Nachricht."""
        text = text.replace("\r", " ").replace("\n", " ")
        self._sende(f"TM:<ID>{an_id}</ID><MS>{text}</MS>")

    # ---------- Verwaltung (nur Serverbesitzer / Admins)
    ADMIN_BEFEHLE = {"stumm": "MC", "stumm_aus": "UM", "sperren": "BC", "sperren_aus": "UC",
                     "admin": "AA", "admin_aus": "DA"}

    def verwalten(self, aktion, teilnehmer_id, kommentar=""):
        """aktion: stumm, stumm_aus, sperren, sperren_aus, admin, admin_aus.
        Der Server erwartet <IP>, auch wenn die Teilnehmer-Kennung gemeint ist."""
        text = f"{self.ADMIN_BEFEHLE[aktion]}:<IP>{teilnehmer_id}</IP>"
        kommentar = " ".join((kommentar or "").split())
        if kommentar and aktion in ("stumm", "sperren"):
            text += f"<CMNT>{xml_text(kommentar)}</CMNT>"
        self._sende(text)

    def info_nachricht(self, text):
        """Info-Nachricht / Begruessung des Raums setzen (max. 1000 Zeichen, eine Zeile)."""
        text = " ".join((text or "").split())[:1000]
        self._sende(f"AI:<SMS>{text}</SMS>")

    # ---------- Zugriffsliste (nur Besitzer)
    def zugriff(self, aktion, email="", netz=""):
        """aktion: hinzu, weg, sprechen, nicht_sprechen."""
        befehl = {"hinzu": "AT", "weg": "DT", "sprechen": "ETX", "nicht_sprechen": "RTX"}[aktion]
        text = f"{befehl}:<EA>{email}</EA>"
        if aktion != "weg":
            text += "<NI>-1</NI>"            # -1 = dieser Raum
        self._sende(text)

    def zugriff_schalter(self, art, an):
        """art: 'nur_liste' (ENA) oder 'nur_sprechen' (TXR)."""
        self._sende(f"{'ENA' if art == 'nur_liste' else 'TXR'}:{1 if an else 0}")

    def status(self, wert):
        self._sende(f"ST:{int(wert)}")

    def senden_start(self):
        """Sprechtaste gedrueckt: um Sendeerlaubnis bitten (TX0)."""
        self.sendeerlaubnis.clear()
        self._sende("TX0")

    def sende_ton(self, gsm):
        """Ein Tonpaket (325 Byte GSM) senden. Erst nach Sendeerlaubnis aufrufen."""
        with self.sendesperre:
            self.sock.sendall(b"TX1\r\n" + gsm)
        self._log_schreiben(f">> TX1 + {len(gsm)} Byte Ton")

    def senden_ende(self):
        """Sprechtaste losgelassen: zurueck auf Empfang (RX0)."""
        self.sendeerlaubnis.clear()
        self._sende("RX0")

    def finde_teilnehmer(self, suchtext):
        s = suchtext.lower()
        treffer = [t for t in self.teilnehmer if s in t.get("ON", "").lower()]
        return treffer

    # ------------------------------------------------------------ intern
    def _log_schreiben(self, text):
        if self._log:
            if self._log.tell() > LOG_MAX:        # Dauerbetrieb (Gateway): Mitschnitt nicht endlos wachsen lassen
                self._log.seek(0)
                self._log.truncate()
            if self._passwort:
                text = text.replace(self._passwort, "***")
            t = time.time()
            self._log.write(f"{time.strftime('%H:%M:%S', time.localtime(t))}.{int(t * 1000) % 1000:03d} {text}\n")
            self._log.flush()

    def _sende(self, text):
        with self.sendesperre:
            self.sock.sendall((text + "\r\n").encode(KODIERUNG, errors="replace"))
        self._log_schreiben(f">> {text}")

    def _nachladen(self):
        try:
            daten = self.sock.recv(65536)
        except socket.timeout:
            return False
        if not daten:
            raise ConnectionError("Der Server hat die Verbindung beendet.")
        self._log_schreiben(f"<< {daten!r}")
        self.puffer += daten
        if self._cr_offen and self.puffer:          # \r\n war auf zwei Pakete verteilt
            if self.puffer[:1] == b"\n":
                self.puffer = self.puffer[1:]
            self._cr_offen = False
        return True

    def _bytes(self, anzahl, frist=10):
        ende = time.time() + frist
        while len(self.puffer) < anzahl:
            if time.time() > ende:
                raise TimeoutError("Keine Antwort vom Server.")
            self._nachladen()
        stueck, self.puffer = self.puffer[:anzahl], self.puffer[anzahl:]
        return stueck

    def _zeile(self, frist=10):
        ende = time.time() + frist
        while True:
            m = re.search(rb"\r\n|\n|\r", self.puffer)
            if m:
                zeile = self.puffer[:m.start()]
                self.puffer = self.puffer[m.end():]
                if m.group() == b"\r" and not self.puffer:
                    self._cr_offen = True                 # \n kann im nächsten Paket kommen
                return text_aus(zeile)
            if time.time() > ende:
                raise TimeoutError("Keine vollstaendige Zeile vom Server.")
            self._nachladen()

    def _liste(self):
        anzahl = int(self._zeile().strip() or 0)
        return [self._zeile() for _ in range(anzahl)]

    def _pingschleife(self):
        while self.lauf:
            try:
                self._sende("P")
            except OSError:
                return
            for _ in range(PING_ALLE_SEKUNDEN * 10):
                if not self.lauf:
                    return
                time.sleep(0.1)

    def _empfangsschleife(self):
        grund = "Verbindung beendet."
        try:
            while self.lauf:
                if not self.puffer and not self._nachladen():
                    continue
                self._verarbeite(self._bytes(1)[0])
        except (OSError, ConnectionError, TimeoutError, ValueError) as e:
            grund = str(e)
        if self.lauf:
            self.lauf = False
            self.melde("getrennt", grund)

    def _verarbeite(self, kennbyte):
        if kennbyte == 0:
            return
        if kennbyte == 1:                         # Sendeerlaubnis
            self._bytes(2)
            self.sendeerlaubnis.set()
            self.melde("sendeerlaubnis", None)
        elif kennbyte == 2:                       # Ton
            nr = int.from_bytes(self._bytes(2), "big")
            gsm = self._bytes(AUDIO_BYTES)
            wer = self.teilnehmer[nr - 1] if 0 < nr <= len(self.teilnehmer) else None
            self.melde("spricht", {"nr": nr, "wer": wer, "gsm": gsm})
            self._sende("P")
        elif kennbyte == 3:                       # Teilnehmerliste
            self._bytes(2)
            self.teilnehmer = [felder(z) for z in self._liste()]
            self.melde("teilnehmer", self.teilnehmer)
        elif kennbyte == 4:                       # Chat
            zeilen = self._liste()
            absender_id = zeilen[0] if zeilen else ""
            art = zeilen[-1] if len(zeilen) >= 3 else "A"
            text = "\n".join(zeilen[1:-1]) if len(zeilen) >= 3 else " ".join(zeilen[1:])
            name = next((t.get("ON") for t in self.teilnehmer if t.get("ID") == absender_id),
                        absender_id)
            self.melde("chat", {"von": name, "id": absender_id, "text": text,
                                "privat": art == "P"})
        elif kennbyte == 5:                       # Raumliste
            self.raeume = self._liste()
            self.melde("raeume", self.raeume)
        elif kennbyte in LISTEN_NAMEN:
            self.melde("liste", {"art": LISTEN_NAMEN[kennbyte], "kennbyte": kennbyte,
                                 "zeilen": self._liste()})
        elif kennbyte < 32:
            # unbekannte Liste (Anzahl + Zeilen) – lesen und melden statt abbrechen
            self.melde("liste", {"art": f"Kennbyte {kennbyte}", "kennbyte": kennbyte,
                                 "zeilen": self._liste()})
        else:
            raise ValueError(f"Unbekanntes Kennbyte {kennbyte} (siehe Mitschnitt).")
