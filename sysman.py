"""
Kontakt zum FRN-Systemmanager (Sysman, Port 10025).

Registrierung / Passwort anfordern (Befehl IG:) und Serverliste (Befehl SM).
Der Sysman schickt das Passwort per E-Mail.
"""

import re
import socket

# fest eingebaute Systemmanager (nicht loeschbar): (Kuerzel, Adresse)
SYSMAN_EINGEBAUT = [("DE", "sysman.freeradionetwork.de:10025"),
                    ("EU", "sysman.freeradionetwork.eu:10025"),
                    ("RU", "sysman.lpd-net.ru:10025")]
SYSMAN_LISTE = [a for _k, a in SYSMAN_EINGEBAUT]
KODIERUNG = "cp1252"

ANTWORTEN = {
    "OK": "Erledigt. Der Systemmanager schickt das Passwort an deine E-Mail-Adresse.",
    "NU": "Diesen Namen (Rufzeichen, Name) gibt es dort schon. "
          "Für ein bestehendes Konto bitte das Passwort aus der alten Mail nehmen "
          "oder den Betreiber des Systemmanagers fragen.",
}


def pruefe_angaben(rufzeichen, email, stadt):
    """Gibt eine Liste von Hinweisen zurueck (leer = alles gut)."""
    fehler = []
    if not re.match(r"^.+, .+$", rufzeichen or ""):
        fehler.append("Rufzeichen und Name bitte beide ausfüllen")
    if not re.match(r"^.+@.+$", email or ""):
        fehler.append("E-Mail-Adresse fehlt oder ist ungültig")
    if not re.match(r"^.+ - .+$", stadt or ""):
        fehler.append("Stadt und Stadtteil (oder Locator) bitte beide ausfüllen")
    return fehler


def passwort_anfordern(sysman, rufzeichen, email, land, stadt, beschreibung,
                       band="PC Only", frist=20):
    """Schickt die Registrierung an den Sysman. Gibt (kurzcode, text) zurueck."""
    host, _, port = sysman.partition(":")
    port = int(port or 10025)
    befehl = (f"IG:<ON>{rufzeichen}</ON><EA>{email}</EA><BC>{band}</BC>"
              f"<DS>{beschreibung}</DS><NN>{land}</NN><CT>{stadt}</CT>\r\n")
    with socket.create_connection((host, port), timeout=frist) as s:
        s.settimeout(frist)
        s.sendall(befehl.encode(KODIERUNG, errors="replace"))
        daten = b""
        while b"\n" not in daten:
            stueck = s.recv(1024)
            if not stueck:
                break
            daten += stueck
    antwort = daten.decode(KODIERUNG, errors="replace").strip()
    return antwort, ANTWORTEN.get(antwort, f"Antwort des Systemmanagers: {antwort or '(keine)'}")


def serverliste(sysman, frist=15):
    """Fragt beim Systemmanager die Serverliste ab (Befehl SM).
    Antwort zeilenweise: Anzahl Server; je Server: 'Adresse - Port: N', Anzahl Raeume;
    je Raum: Name, Anzahl Teilnehmer; je Teilnehmer eine Zeile <ON>..</ON><BC>..</BC>...
    Rueckgabe: [{"name", "host", "port", "raeume": [{"name", "teilnehmer": [dict]}]}]"""
    import re
    host, _, port = sysman.partition(":")
    with socket.create_connection((host, int(port or 10025)), timeout=frist) as s:
        s.settimeout(frist)
        s.sendall(b"SM\r\n")
        f = s.makefile("rb")

        def zeile():
            z = f.readline()
            if not z:
                raise ConnectionError("Systemmanager hat die Verbindung beendet")
            return z.decode(KODIERUNG, errors="replace").strip()

        def zahl():
            z = zeile()
            while z == "":
                z = zeile()
            return int(z)

        server = []
        for _ in range(zahl()):
            name = zeile()
            h, _, p = name.partition(" - Port: ")
            eintrag = {"name": name, "host": h.strip(), "port": (p.strip() or "10024"), "raeume": []}
            for _ in range(zahl()):
                raum = {"name": zeile(), "teilnehmer": []}
                for _ in range(zahl()):
                    t = dict(re.findall(r"<(\w\w)>(.*?)</\1>", zeile()))
                    raum["teilnehmer"].append(t)
                eintrag["raeume"].append(raum)
            server.append(eintrag)
        return server
