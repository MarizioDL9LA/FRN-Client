#!/usr/bin/env python3
"""
Eigener FRN-Client mit Oberflaeche (Stufe 6).

Start:   python3 frn_client.py
Braucht: PySide6 (Qt), sounddevice, libgsm (siehe gsm_codec.py).
Nutzt dieselben Bausteine wie die Terminal-Programme der Stufen 1 bis 5.
"""

import re
import os
import queue
import sys
import threading
import time

VERSION = "0.1.31"
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)


def _datenordner():
    """Wo Einstellungen und Mitschnitt liegen.
    Fertiges Programm: im Benutzerordner (Programmordner ist dort nicht beschreibbar).
    Aus dem Quelltext gestartet: wie bisher im Programmordner."""
    if not getattr(sys, "frozen", False):
        return HIER
    if sys.platform == "win32":
        basis = os.environ.get("APPDATA") or os.path.expanduser("~")
        ordner = os.path.join(basis, "FRN-Client")
    elif sys.platform == "darwin":
        ordner = os.path.expanduser("~/Library/Application Support/FRN-Client")
    else:
        ordner = os.path.expanduser("~/.config/frn-client")
    os.makedirs(ordner, exist_ok=True)
    alt = os.path.expanduser("~/FRN-Client/einstellungen.txt")     # Testversion auf dem Mac
    neu = os.path.join(ordner, "einstellungen.txt")
    if not os.path.exists(neu) and os.path.exists(alt):
        try:
            import shutil
            shutil.copy2(alt, neu)                 # bisherige Einstellungen einmalig uebernehmen
        except OSError:
            pass
    return ordner


DATEN = _datenordner()

import qt_kompat  # noqa: E402,F401  (Windows 7/8: PySide2 statt PySide6)
from PySide6.QtCore import Qt, QEvent, QObject, QPoint, QRectF, QSize, Signal, QTimer  # noqa: E402
from PySide6.QtGui import (QColor, QFont, QFontMetrics, QLinearGradient, QPainterPath, QIcon, QKeySequence, QPainter, QPen, QPixmap,  # noqa: E402
                           QAction, QShortcut, QTextCursor)
from PySide6.QtWidgets import (  # noqa: E402
    QApplication, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QInputDialog, QCheckBox, QSpinBox, QGridLayout, QFileDialog, QMenu, QMessageBox,
    QProgressBar, QPushButton, QSplitter, QTextBrowser, QTextEdit, QPlainTextEdit, QAbstractSpinBox,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QSlider, QTabWidget, QSizePolicy,
    QFrame, QGraphicsDropShadowEffect, QStyledItemDelegate, QStyle,
)

import passwort_speicher  # noqa: E402
import sprechtaste_extern  # noqa: E402
import gateway  # noqa: E402
import ptt_ausgang  # noqa: E402
from gateway_seite import GatewaySeite  # noqa: E402
import farbmodi  # noqa: E402
import sysman  # noqa: E402
import toene  # noqa: E402
from frn_protokoll import FrnClient, AnmeldeFehler, felder  # noqa: E402
from gsm_codec import Dekoder, Enkoder  # noqa: E402
import sprachen  # noqa: E402
from sprachen import T  # noqa: E402

PROGRAMMNAME = f"FRN-Client DL9LA {VERSION}"
EINSTELLUNGEN = os.path.join(DATEN, "einstellungen.txt")
SYSTEM_KURZ = {"win32": "Windows", "darwin": "Mac"}.get(sys.platform, "Linux")
STANDARD_BESCHREIBUNG = f"[DL9LA {VERSION}]"          # fest vorne: Programm und Version
SENDEZEIT_MAX = 180                                     # 3 Minuten pro Durchgang, dann automatisch Schluss
STANDARD_TEXT = f"FRN-Client ({SYSTEM_KURZ})"           # vorausgefuellt, darf geloescht werden
# Startserver fuer neue Installationen (vorhandene Einstellungen bleiben). Lehnt dieser Server die
# Anmeldung ab, versucht der Client es einmal im Raum "Zelle" (dort ohne Passwortpruefung).
STARTSERVER, STARTPORT = "1a-funkfeuer.org", "10024"
AUSWEICHRAUM = "Zelle"
STANDARD = {
    "server": STARTSERVER, "port": STARTPORT, "email": "", "passwort": "", "rufzeichen": "",
    "raum": "World", "band": "PC Only", "beschreibung": STANDARD_TEXT,
    "land": "Germany", "stadt": "", "version": "2014003", "client_typ": "0",
    "mikro_verstaerkung": "2", "mikro_lautstaerke": "1", "letzte_server": f"{STARTSERVER}:{STARTPORT}",
    "letzte_raeume": "World;Zelle", "sprechtaste_umschalten": "0",
    "farbmodus": farbmodi.STANDARD_MODUS, "sysman": "sysman.freeradionetwork.de:10025",
    "eingabe_geraet": "", "ausgabe_geraet": "", "lautstaerke": "1",
    "sprechtaste_code": str(int(Qt.Key_Space)), "serverliste_offen": "1",
    "schriftgroesse": "13", "auto_verbinden": "0", "neu_verbinden": "1",
    "update_pruefen": "1", **gateway.STANDARD,
}
STATUS_TEXT = {"0": "QRV", "1": "QRL", "2": "QRT"}

# Update-Meldung: fragt das oeffentliche neueste Release auf GitHub ab (nur Versionsnummer, keine Daten von uns)
UPDATE_API = "https://api.github.com/repos/MarizioDL9LA/FRN-Client/releases/latest"
UPDATE_SEITE = "https://github.com/MarizioDL9LA/FRN-Client/releases/latest"


def _versions_tupel(text):
    teile = re.findall(r"\d+", text or "")
    return tuple(int(t) for t in teile[:4])


def _ssl_kontext():
    """Zertifikate des Betriebssystems benutzen (das gepackte Python bringt keine eigenen mit)."""
    import ssl
    ctx = ssl.create_default_context()
    if sys.platform == "darwin":
        import subprocess
        try:
            pem = subprocess.run(["/usr/bin/security", "find-certificate", "-a", "-p",
                                  "/System/Library/Keychains/SystemRootCertificates.keychain"],
                                 capture_output=True, text=True, timeout=10).stdout
            if pem:
                ctx.load_verify_locations(cadata=pem)
        except Exception:
            pass
    elif sys.platform.startswith("linux"):
        for f in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt",
                  "/etc/ssl/ca-bundle.pem", "/etc/ssl/cert.pem"):
            if os.path.exists(f):
                try:
                    ctx.load_verify_locations(cafile=f)
                    break
                except Exception:
                    pass
    return ctx


def neueste_version():
    """(Version, Seite, Dateien) des neuesten Releases, oder Ausnahme bei Fehler.
    Dateien = Liste (Name, Download-Adresse, SHA-256 laut GitHub)."""
    import json
    import urllib.request
    anfrage = urllib.request.Request(UPDATE_API, headers={"User-Agent": "FRN-Client",
                                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(anfrage, timeout=15, context=_ssl_kontext()) as antwort:
        d = json.loads(antwort.read().decode("utf-8"))
    dateien = []
    for a in d.get("assets") or []:
        pruef = a.get("digest") or ""
        dateien.append((a.get("name") or "", a.get("browser_download_url") or "",
                        pruef[7:].lower() if pruef.startswith("sha256:") else ""))
    return (d.get("tag_name") or "").lstrip("vV"), d.get("html_url") or UPDATE_SEITE, dateien


def update_paket(version, dateien):
    """Passende Datei fuer dieses System aus dem Release, oder None (dann nur Download-Seite)."""
    import platform
    maschine = platform.machine().lower()
    mit_pruefsumme = [f for f in dateien if f[1].startswith("https://") and len(f[2]) == 64]
    if sys.platform == "win32":
        # 32-Bit-Paket (Windows 7/8/10 32 Bit, Qt 5) bleibt beim 32-Bit-Paket, das normale beim normalen
        muster = r"-Windows-32bit(-TEST)?\.zip$" if (sys.maxsize < 2 ** 32 or qt_kompat.QT5) else r"-Windows\.zip$"
        for f in mit_pruefsumme:
            if re.search(muster, f[0]):
                return f
    elif sys.platform == "darwin":
        dmgs = [f for f in mit_pruefsumme if f[0].endswith(".dmg") and "macOS" in f[0] and "TEST" not in f[0].upper()]
        if maschine not in ("arm64", "aarch64"):           # Intel: nur ein Paket, das Intel kann
            dmgs = [f for f in dmgs if "Universal" in f[0] or "Intel" in f[0]]
        dmgs.sort(key=lambda f: "Universal" not in f[0])
        return dmgs[0] if dmgs else None
    elif sys.platform.startswith("linux") and HIER.startswith("/opt/frn-client") \
            and os.path.exists("/usr/bin/apt-get") and os.path.exists("/usr/bin/pkexec"):
        arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(maschine)
        for f in mit_pruefsumme:
            if arch and f[0] == f"frn-client_{version}_{arch}.deb":
                return f
    return None

# Statusfarben der Teilnehmer
FARBE_DA = "#3ccf6e"        # gruen: da, kann hoeren und sprechen
FARBE_NUR_HOEREN = "#f2c230"  # gelb: QRL, hoert nur zu
FARBE_OHNE_AUDIO = "#8a8f98"  # grau: QRT, verbunden ohne Ton / darf nicht senden
FARBE_SENDET = "#ff4a4a"    # rot: spricht gerade

_symbol_cache = {}


def teilnehmer_typ(t):
    bc = (t.get("BC") or "").strip().lower()
    if bc.startswith("pc only"):
        return "pc"
    if bc.startswith("crosslink"):
        return "crosslink"
    if bc.startswith("parrot") or "parrot" in (t.get("ON") or "").lower():
        return "parrot"
    return "gateway"            # Frequenz, z.B. 27.11500FM


def symbol(typ, farbe, stumm=False, groesse=18):
    """Eigenes kleines Symbol je Teilnehmer-Art, eingefaerbt nach Status.
    stumm: rotes Verbotszeichen (Kreis mit Schraegstrich) darueber."""
    schluessel = (typ, farbe, stumm, groesse)
    if schluessel in _symbol_cache:
        return _symbol_cache[schluessel]
    pm = QPixmap(groesse * 2, groesse * 2)          # doppelt fein (Retina)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(groesse / 18, groesse / 18)
    c = QColor(farbe)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    if typ == "pc":                     # Bildschirm mit Fuss
        p.drawRoundedRect(2, 3, 14, 9, 2, 2)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawRect(4, 5, 10, 5)
        p.setBrush(c)
        p.drawRect(8, 12, 2, 2)
        p.drawRoundedRect(5, 14, 8, 2, 1, 1)
    elif typ == "gateway":              # Handfunkgeraet mit Antenne
        p.drawRect(6, 1, 2, 6)
        p.drawRoundedRect(5, 6, 8, 11, 2, 2)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawRect(7, 8, 4, 3)
    elif typ == "crosslink":            # zwei Geraete, verbunden
        p.drawRoundedRect(1, 6, 6, 10, 1, 1)
        p.drawRoundedRect(11, 6, 6, 10, 1, 1)
        p.drawRect(2, 2, 1, 4)
        p.drawRect(15, 2, 1, 4)
        p.drawRect(7, 10, 4, 2)
    else:                               # Parrot: Sprechblase
        p.drawRoundedRect(1, 2, 16, 11, 4, 4)
        p.drawPolygon([QPoint(5, 12), QPoint(9, 12), QPoint(4, 17)])
    if stumm:                           # Verbotszeichen
        stift = QPen(QColor("#e5534b"), 2.2)
        p.setPen(stift)
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(2, 2, 14, 14)
        p.drawLine(5, 5, 13, 13)
    p.end()
    _symbol_cache[schluessel] = QIcon(pm)
    return _symbol_cache[schluessel]


PEGEL_GELB = -12     # ab hier (Spitzenwert in dBFS) gelb: kräftig, gerade richtig
PEGEL_ROT = -3       # ab hier rot: zu laut, Übersteuerung droht
PEGEL_FARBEN = {"gruen": "#3fb950", "gelb": "#d4a72c", "rot": "#e5534b"}


def pegel_setzen(balken, db):
    """Zeigt den Pegel an und färbt den Balken grün / gelb / rot."""
    db = int(max(-50, min(0, db)))
    balken.setValue(db)
    zone = "rot" if db >= PEGEL_ROT else "gelb" if db >= PEGEL_GELB else "gruen"
    if balken.property("zone") != zone:
        balken.setProperty("zone", zone)
        balken.setStyleSheet(f"QProgressBar::chunk {{ background-color: {PEGEL_FARBEN[zone]}; }}")


def mikro_faktor(e):
    """Mikrofonlautstaerke (0..1) mal Verstaerkung (x1..x10)."""
    return float(e.get("mikro_lautstaerke", "1") or 1) * float(e.get("mikro_verstaerkung", "2") or 2)


def ist_stumm(t):
    """Vom Admin stummgeschaltet: Server meldet M=1."""
    return t.get("M") == "1"


def basis_status(t):
    """S: 0/1/2 = QRV/QRL/QRT, 3 = gesperrt, +5 = nur hoeren (Zugriffsliste): 5/6/7."""
    s = t.get("S", "")
    return str(int(s) - 5) if s in ("5", "6", "7") else s


def nur_hoeren(t):
    """Darf laut Zugriffsliste nicht sprechen (Server: S = 5, 6 oder 7)."""
    return t.get("S") in ("5", "6", "7")


def verbotszeichen(t):
    return ist_stumm(t) or nur_hoeren(t)


def status_farbe(t):
    """S=0 QRV gruen, S=1 QRL gelb, S=2 QRT grau.
    Stumm (M=1) behaelt die Statusfarbe, bekommt aber das rote Verbotszeichen."""
    if basis_status(t) in ("2", "3"):
        return FARBE_OHNE_AUDIO
    if basis_status(t) == "1":
        return FARBE_NUR_HOEREN
    return FARBE_DA


# ------------------------------------------------------------------ Einstellungen
def lade_einstellungen():
    e = dict(STANDARD)
    if os.path.exists(EINSTELLUNGEN):
        with open(EINSTELLUNGEN, encoding="utf-8") as f:
            for zeile in f:
                if "=" in zeile and not zeile.lstrip().startswith("#"):
                    k, w = zeile.split("=", 1)
                    e[k.strip()] = w.strip()
    # gespeichert wird nur der eigene Text, die Versionskennung kommt beim Senden fest davor
    for k in list(e):
        if k == "beschreibung" or (k.startswith("profil.") and k.endswith(".beschreibung")):
            e[k] = eigener_text(e[k])
    return e


def eigener_text(text):
    """Beschreibung ohne (alte) Versionskennung."""
    import re
    text = (text or "").strip()
    if text == "Eigener FRN-Client":                # alter Standardtext
        return STANDARD_TEXT
    ohne = re.sub(r"^\[(?:FRN-)?DL9LA [\w.]+(?: \w+)?\]\s*", "", text)
    return STANDARD_TEXT if (text and not ohne) else ohne     # nur alte Kennung -> Standardtext


def gesendete_beschreibung(text):
    """Was andere sehen: immer "[FRN-DL9LA 0.1.2 Mac]" vorne, dahinter der eigene Text."""
    return f"{STANDARD_BESCHREIBUNG} {eigener_text(text)}".strip()


SPEICHER_ANZAHL = 6
WECHSEL_PAUSE = 3                       # Sekunden Mindestpause zwischen Abmelden und neuem Anmelden
SPEICHER_HALTEN = 10                    # Sekunden gedrueckt halten = aktuellen Server + Raum speichern


def kurzname(server):
    """Beschriftung: Servername ohne Port und ohne Domain-Endung (IP bleibt IP)."""
    import re
    host = (server or "").strip().split(":")[0]
    if re.fullmatch(r"[\d.]+", host):
        return host
    teile = host.split(".")
    return ".".join(teile[:-1]) if len(teile) > 1 else host


def system_sprache():
    """Beim ersten Start: Sprache des Systems, sofern vorhanden (sonst Englisch)."""
    try:
        from PySide6.QtCore import QLocale
        kurz = QLocale.system().name()[:2].lower()
    except Exception:
        kurz = "de"
    return kurz if kurz in ("de", "es") else "en"


def ansage_datei(stunde, eigener_ordner=""):
    """WAV fuer die Stundenansage in der Sprache der Oberflaeche (Deutsch: ansagen/, sonst ansagen/<sprache>/).
    Reihenfolge: selbst gewaehlter Ordner, dann Ordner ansagen im Einstellungsordner, dann mitgelieferte."""
    name = f"stunde_{stunde:02d}.wav"
    unter = () if sprachen.SPRACHE == "de" else (sprachen.SPRACHE,)
    ordner_liste = [eigener_ordner] if eigener_ordner else []
    ordner_liste += [os.path.join(DATEN, "ansagen", *unter), os.path.join(HIER, "ansagen", *unter)]
    for ordner in ordner_liste:
        pfad = os.path.join(ordner, name)
        if os.path.exists(pfad):
            return pfad
    return None


# ---------- Benutzerprofile (mehrere Konten, z.B. fuer DE, EU, RU)
PROFIL_FELDER = ("email", "passwort", "rufzeichen", "land", "stadt", "beschreibung", "sysman")


def profil_namen(e):
    namen = [n for n in e.get("profile", "").split(";") if n]
    if not namen:                        # erster Start mit Profilen: bisherige Daten = "Standard"
        profil_speichern(e, "Standard")
        namen = ["Standard"]
    return namen


def profil_speichern(e, name):
    for k in PROFIL_FELDER:
        e[f"profil.{name}.{k}"] = e.get(k, "")
    namen = [n for n in e.get("profile", "").split(";") if n]
    if name not in namen:
        namen.append(name)
    e["profile"] = ";".join(namen)
    e["profil"] = name


def profil_laden(e, name):
    for k in PROFIL_FELDER:
        if f"profil.{name}.{k}" in e:
            e[k] = e[f"profil.{name}.{k}"]
    e["beschreibung"] = eigener_text(e.get("beschreibung"))
    e["profil"] = name


def profil_loeschen(e, name):
    for k in PROFIL_FELDER:
        e.pop(f"profil.{name}.{k}", None)
    e["profile"] = ";".join(n for n in e.get("profile", "").split(";") if n and n != name)


def speichere_einstellungen(e):
    with open(EINSTELLUNGEN, "w", encoding="utf-8") as f:
        f.write("# Einstellungen fuer den FRN-Client\n")
        for k, w in e.items():
            f.write(f"{k} = {w}\n")
    try:
        os.chmod(EINSTELLUNGEN, 0o600)   # nur fuer den eigenen Benutzer lesbar
    except OSError:
        pass


def passwort_aus_schluesselbund_uebernehmen(e):
    """Frueher lag das Passwort im Schluesselbund. Einmalig in die Einstellungsdatei holen."""
    if e.get("passwort") or not e.get("email"):
        return
    try:
        pw = passwort_speicher.laden(e["email"])
    except Exception:
        pw = None
    if pw:
        e["passwort"] = pw
        speichere_einstellungen(e)
        try:
            passwort_speicher.loeschen(e["email"])
        except Exception:
            pass


# ------------------------------------------------------------------ Bruecke Netz -> Oberflaeche
class Bruecke(QObject):
    """Ereignisse aus dem Netzwerk-Faden sicher an die Oberflaeche weitergeben."""
    ereignis = Signal(str, object)


# ------------------------------------------------------------------ Ton
class Ton:
    """Hoeren und Sprechen. Laedt sounddevice erst bei Bedarf."""

    def __init__(self, melde_pegel, eingabe_geraet=None, ausgabe_geraet=None, lautstaerke=1.0):
        from ton_ausgabe import TonAusgabe
        self.ausgabe = TonAusgabe(geraet=ausgabe_geraet or None, lautstaerke=lautstaerke)
        self.eingabe_geraet = eingabe_geraet or None
        self.dekoder = None
        self.melde_pegel = melde_pegel
        self.verstaerkung = 2.0
        self.senden_aktiv = False
        self.mithoerer = None             # Gateway-Betrieb: Mikrofon am PC geht auch auf Funk
        self._faden = None

    # --- Hoeren
    def neuer_durchgang(self):
        self.dekoder = Dekoder()
        self.ausgabe.neuer_durchgang()

    def empfange(self, gsm):
        if self.dekoder is None:
            self.neuer_durchgang()
        pcm = self.dekoder.paket(gsm)
        self.ausgabe.spiele(pcm)
        try:
            from ton_ausgabe import pegel_db
            self.melde_pegel("netz", pegel_db(pcm))
        except Exception:
            pass

    # --- Sprechen
    def senden_ein(self, client, fertig):
        if self.senden_aktiv:
            return
        self.senden_aktiv = True
        self._faden = threading.Thread(target=self._senden, args=(client, fertig), daemon=True)
        self._faden.start()

    def senden_aus(self):
        self.senden_aktiv = False

    def _senden(self, client, fertig):
        import sounddevice as sd
        from ton_ausgabe import pegel_db
        import array
        q = queue.Queue()

        from ton_ausgabe import verstaerken, eingabe_oeffnen
        self.begrenzt = 0

        def rueckruf(pcm):
            v = self.verstaerkung
            if v != 1.0:
                pcm, n = verstaerken(pcm, v)        # Spitzen weich begrenzen statt knacken
                self.begrenzt += n
            q.put(pcm)

        enk = Enkoder()
        ergebnis = "ok"
        pakete = 0
        stream = None
        try:
            stream = eingabe_oeffnen(self.eingabe_geraet, 1600, rueckruf)
            client.senden_start()
            if not client.sendeerlaubnis.wait(3):
                ergebnis = "keine_erlaubnis"
                return
            self.melde_pegel("senden", None)
            start = time.time()
            letzter_ton = start
            sammel = bytearray()
            while self.senden_aktiv and client.lauf and time.time() - start < SENDEZEIT_MAX + 2:
                try:
                    sammel += q.get(timeout=0.5)
                    letzter_ton = time.time()
                except queue.Empty:
                    if time.time() - letzter_ton > 3:      # Mikrofon liefert nichts: nicht ewig "senden"
                        ergebnis = ("fehler:Das Mikrofon liefert keinen Ton. Bitte in den Einstellungen "
                                    "ein anderes Eingabegerät wählen (und am Mac bei Parallels das Mikrofon erlauben).")
                        break
                    continue
                while len(sammel) >= 3200:                 # immer volle 20-ms-x5-Pakete senden
                    pcm = bytes(sammel[:3200])
                    del sammel[:3200]
                    client.sende_ton(enk.paket(pcm))
                    pakete += 1
                    self.melde_pegel("mikro", pegel_db(pcm))
                    if self.mithoerer:
                        self.mithoerer(pcm)
            # Taste losgelassen: was das Mikrofon bis dahin aufgenommen hat, noch mitschicken
            if ergebnis == "ok" and client.lauf:
                ende = time.time() + 0.3
                while time.time() < ende:
                    try:
                        sammel += q.get(timeout=0.05)
                    except queue.Empty:
                        pass
                if sammel:
                    sammel += bytes((3200 - len(sammel) % 3200) % 3200)   # letztes Paket mit Stille auffuellen
                while len(sammel) >= 3200:
                    pcm = bytes(sammel[:3200])
                    del sammel[:3200]
                    client.sende_ton(enk.paket(pcm))
                    pakete += 1
        except Exception as e:  # Mikrofon oder Netz
            ergebnis = f"fehler:{e}"
        finally:
            self.senden_aktiv = False
            try:
                if client.lauf:
                    client.senden_ende()                   # zuerst den Server freigeben
            except OSError:
                pass
            if stream:                                      # Tongeraet schliessen, ohne zu haengen
                from ton_ausgabe import schliessen
                schliessen(stream)
            fertig(ergebnis, pakete)

    def schliessen(self):
        self.senden_aktiv = False
        self.ausgabe.schliessen()


# ------------------------------------------------------------------ Einstellungsdialog
class EinstellungenDialog(QDialog):
    def __init__(self, eltern, e):
        super().__init__(eltern)
        self.setWindowTitle("Einstellungen")
        self.setMinimumWidth(520)
        self.e = dict(e)
        self.eltern = eltern
        haupt = QVBoxLayout(self)
        reiter = QTabWidget()
        haupt.addWidget(reiter)

        # --- Zugangsdaten
        seite = QWidget()
        form = QFormLayout(seite)
        self.sysman = ListenAuswahl(
            sysman.SYSMAN_EINGEBAUT,
            [x for x in e.get("sysman_eigene", "").split(";") if x],
            e.get("sysman") or sysman.SYSMAN_LISTE[0],
            "Systemmanager hinzufügen", "Adresse (Name:Port), z.B. sysman.beispiel.de:10025")
        self.email = QLineEdit(e["email"])
        ruf, _, name = e["rufzeichen"].partition(",")
        self.rufzeichen = QLineEdit(ruf.strip().upper())
        self.rufzeichen.setPlaceholderText("Rufzeichen")
        self.rufzeichen.setMaxLength(15)          # FRN-uebliche Feldlaengen
        self.rufzeichen.setToolTip("Nur Großbuchstaben, Ziffern und / (z.B. für /P). Kleinbuchstaben werden umgewandelt.")
        self.rufzeichen.textEdited.connect(self._ruf_gross)
        self.name = QLineEdit(name.strip())
        self.name.setPlaceholderText("Vorname")
        self.name.setMaxLength(20)
        self.passwort = QLineEdit(e.get("passwort", "").upper())
        self.passwort.setToolTip("Nur Großbuchstaben, Kleinbuchstaben werden umgewandelt.")
        self.passwort.textEdited.connect(self._pw_gross)
        self.passwort.setPlaceholderText("Passwort aus der Mail des Systemmanagers")
        self.passwort.setMaxLength(20)
        self.email.setMaxLength(60)
        anfordern = QPushButton("Passwort anfordern")
        anfordern.setToolTip("Schickt deine Angaben an den Systemmanager. "
                             "Das Passwort kommt dann per E-Mail.")
        anfordern.clicked.connect(self._passwort_anfordern)
        pwzeile = QHBoxLayout()
        pwzeile.addWidget(self.passwort, 1)
        pwzeile.addWidget(anfordern)
        self.land = QLineEdit(e["land"])
        stadt, _, teil = e["stadt"].partition(" - ")
        self.stadt = QLineEdit(stadt.strip())
        self.stadt.setPlaceholderText("Stadt")
        self.stadt.setMaxLength(23)
        self.stadtteil = QLineEdit(teil.strip())
        self.stadtteil.setPlaceholderText("Stadtteil oder Locator")
        self.stadtteil.setMaxLength(23)
        self.beschreibung = QLineEdit(e["beschreibung"])
        self.beschreibung.setPlaceholderText("eigener Text (optional)")
        self.beschreibung.setMaxLength(50 - len(STANDARD_BESCHREIBUNG) - 1)   # gesamt 50 Zeichen
        beschr_zeile = QHBoxLayout()
        kennung = QLabel(STANDARD_BESCHREIBUNG)
        kennung.setToolTip("Steht immer vorne in der Beschreibung (Programm und Version)")
        beschr_zeile.addWidget(kennung)
        beschr_zeile.addWidget(self.beschreibung, 1)
        self.e = dict(self.e)
        profil_namen(self.e)
        self.profil = QComboBox()
        self.profil.addItems(profil_namen(self.e))
        self.profil.setCurrentText(self.e.get("profil", "Standard"))
        self._profil_aktiv = self.profil.currentText()
        self.profil.currentTextChanged.connect(self._profil_gewechselt)
        neu = QPushButton("Neu …")
        neu.setToolTip("Neues Konto anlegen, z.B. für einen anderen Systemmanager")
        neu.clicked.connect(self._profil_neu)
        weg = QPushButton("Löschen")
        weg.clicked.connect(self._profil_weg)
        umbenennen = QPushButton("Umbenennen …")
        umbenennen.clicked.connect(self._profil_umbenennen)
        pzeile = QHBoxLayout()
        pzeile.addWidget(self.profil, 1)
        pzeile.addWidget(neu)
        pzeile.addWidget(umbenennen)
        pzeile.addWidget(weg)
        form.addRow("Konto:", pzeile)
        form.addRow("Systemmanager:", self.sysman)
        form.addRow("Rufzeichen:", self.rufzeichen)
        form.addRow("Name:", self.name)
        form.addRow("E-Mail:", self.email)
        form.addRow("Passwort:", pwzeile)
        form.addRow("Land:", self.land)
        form.addRow("Stadt:", self.stadt)
        form.addRow("Stadtteil / Locator:", self.stadtteil)
        form.addRow("Beschreibung:", beschr_zeile)
        reiter.addTab(seite, "Zugangsdaten")

        # --- Audio
        seite = QWidget()
        form = QFormLayout(seite)
        eingaenge, ausgaenge = audio_geraete()
        self.eingang = QComboBox()
        self.eingang.addItems([T("Standard (Systemeinstellung)")] + eingaenge)
        self.eingang.setCurrentText(e.get("eingabe_geraet") or T("Standard (Systemeinstellung)"))
        self.mikro = QSlider(Qt.Horizontal)          # Lautstaerke 0..100 %
        self.mikro.setRange(0, 100)
        self.mikro.setValue(int(float(e.get("mikro_lautstaerke", "1") or 1) * 100))
        self.mikro_text = QLabel()
        self.mikro.valueChanged.connect(lambda v: self.mikro_text.setText(f"{v} %"))
        self.mikro_text.setText(f"{self.mikro.value()} %")
        mzeile = QHBoxLayout()
        mzeile.addWidget(self.mikro, 1)
        mzeile.addWidget(self.mikro_text)
        self.verst = QSlider(Qt.Horizontal)          # Verstaerkung x1..x10 (in Zehnteln)
        self.verst.setRange(10, 100)
        self.verst.setValue(int(float(e.get("mikro_verstaerkung", "2") or 2) * 10))
        self.verst_text = QLabel()
        self.verst.valueChanged.connect(lambda v: self.verst_text.setText(f"× {v / 10:.1f}"))
        self.verst_text.setText(f"× {self.verst.value() / 10:.1f}")
        vzeile = QHBoxLayout()
        vzeile.addWidget(self.verst, 1)
        vzeile.addWidget(self.verst_text)
        self.test_pegel = QProgressBar()
        self.test_pegel.setRange(-50, 0)
        pegel_setzen(self.test_pegel, -50)
        self.test_pegel.setFormat("%v dB")
        self.test_pegel.setToolTip("Grün = leise bis gut, Gelb (ab -12 dB) = kräftig, richtig für Sprache, "
                                   "Rot (ab -3 dB) = zu laut, Verstärkung zurücknehmen.")
        self.test_knopf = QPushButton("Mikrofon testen")
        self.test_knopf.setCheckable(True)
        self.test_knopf.toggled.connect(self._mikro_test)
        self._test_stream = None
        self._test_wert = -50.0
        self._test_uhr = QTimer(self)
        self._test_uhr.timeout.connect(lambda: pegel_setzen(self.test_pegel, self._test_wert))
        tzeile = QHBoxLayout()
        tzeile.addWidget(self.test_knopf)
        tzeile.addWidget(self.test_pegel, 1)
        self.ausgang = QComboBox()
        self.ausgang.addItems([T("Standard (Systemeinstellung)")] + ausgaenge)
        self.ausgang.setCurrentText(e.get("ausgabe_geraet") or T("Standard (Systemeinstellung)"))
        self.lautstaerke = QSlider(Qt.Horizontal)
        self.lautstaerke.setRange(10, 400)
        self.lautstaerke.setValue(int(float(e.get("lautstaerke", "1") or 1) * 100))
        self.lautstaerke_text = QLabel()
        self.lautstaerke.valueChanged.connect(
            lambda v: self.lautstaerke_text.setText(f"{v} %"))
        self.lautstaerke_text.setText(f"{self.lautstaerke.value()} %")
        lzeile = QHBoxLayout()
        lzeile.addWidget(self.lautstaerke, 1)
        lzeile.addWidget(self.lautstaerke_text)
        self.taste = TastenFeld(int(e.get("sprechtaste_code") or int(Qt.Key_Space)),
                                int(e.get("sprechtaste_nativ") or 0))
        self.taste_hinweis = QLabel()
        self.taste_hinweis.setWordWrap(True)
        self.taste.geaendert = self._taste_hinweis_zeigen
        self._taste_hinweis_zeigen()
        self.seriell = QComboBox()
        self.seriell.addItem("Aus", "")
        ports = sprechtaste_extern.serielle_ports()
        gewaehlt = e.get("ptt_seriell", "")
        for dev, text in ports:
            self.seriell.addItem(text, dev)
        if gewaehlt and self.seriell.findData(gewaehlt) < 0:
            self.seriell.addItem(gewaehlt, gewaehlt)     # gerade nicht eingesteckt
        self.seriell.setCurrentIndex(max(0, self.seriell.findData(gewaehlt)))
        self.modus = QComboBox()
        self.modus.addItems(["Gedrückt halten", "Einrasten (drücken = an, nochmal = aus)"])
        self.modus.setCurrentIndex(1 if e.get("sprechtaste_umschalten", "0") == "1" else 0)
        form.addRow("Eingabegerät:", self.eingang)
        form.addRow("Mikrofonlautstärke:", mzeile)
        form.addRow("Verstärkung:", vzeile)
        form.addRow("Pegel:", tzeile)
        hinweis2 = QLabel("Beim Sprechen sollte der Balken meist zwischen -20 und -6 dB liegen.")
        hinweis2.setWordWrap(True)
        form.addRow("", hinweis2)
        reiter.addTab(seite, "Audio Eingang")
        seite = QWidget()
        form = QFormLayout(seite)
        form.addRow("Ausgabegerät:", self.ausgang)
        form.addRow("Lautstärke:", lzeile)
        reiter.addTab(seite, "Audio Ausgang")

        # --- Sprechtaste
        seite = QWidget()
        form = QFormLayout(seite)
        hinweis = QLabel("Feld anklicken und dann die gewünschte Taste drücken (Esc = abbrechen).")
        hinweis.setWordWrap(True)
        form.addRow("Taste:", self.taste)
        form.addRow("", hinweis)
        form.addRow("", self.taste_hinweis)
        form.addRow("Verhalten:", self.modus)
        form.addRow(QLabel("<b>Taster an serieller Schnittstelle</b> (RS232 oder USB-Seriell)"))
        form.addRow("Schnittstelle:", self.seriell)
        hinweis3 = QLabel("Taster zwischen Pin 7 (RTS) und Pin 8 (CTS) am 9-poligen Stecker, wie bei den "
                          "üblichen FRN-Interfaces. Verhalten wie bei der Taste oben.")
        hinweis3.setWordWrap(True)
        form.addRow("", hinweis3)
        reiter.addTab(seite, "Sprechtaste")

        # --- Ansicht
        seite = QWidget()
        form = QFormLayout(seite)
        self.farbe = QComboBox()
        for name in farbmodi.FARBMODI:                # angezeigt uebersetzt, gespeichert deutsch
            self.farbe.addItem(T(name), name)
        self.farbe.setCurrentIndex(max(0, self.farbe.findData(e.get("farbmodus") or farbmodi.STANDARD_MODUS)))
        self.farbe.currentIndexChanged.connect(lambda i: eltern.farbmodus(self.farbe.itemData(i), speichern=False))
        self.schrift = QSpinBox()
        self.schrift.setRange(9, 20)
        self.schrift.setSuffix(" pt")
        self.schrift.setValue(int(e.get("schriftgroesse") or 13))
        self.auto_verbinden = QCheckBox("Beim Programmstart automatisch verbinden")
        self.auto_verbinden.setChecked(e.get("auto_verbinden", "0") == "1")
        self.neu_verbinden = QCheckBox("Nach Verbindungsabbruch automatisch neu verbinden")
        self.neu_verbinden.setChecked(e.get("neu_verbinden", "1") == "1")
        self.update_pruefen = QCheckBox("Beim Start nach neuer Version suchen (fragt GitHub)")
        self.update_pruefen.setChecked(e.get("update_pruefen", "1") == "1")
        form.addRow("Farbmodus:", self.farbe)
        form.addRow("Schriftgröße:", self.schrift)
        form.addRow("Verbindung:", self.auto_verbinden)
        form.addRow("", self.neu_verbinden)
        form.addRow("Updates:", self.update_pruefen)
        self.sprache = QComboBox()
        for kurz, name in sprachen.SPRACHEN:
            self.sprache.addItem(name, kurz)
        self.sprache.setCurrentIndex(max(0, self.sprache.findData(sprachen.SPRACHE)))
        self.sprache.setToolTip("Wird nach einem Neustart des Programms wirksam.")
        form.addRow("Sprache:", self.sprache)
        reiter.addTab(self._toene_seite(e), "Töne")
        reiter.addTab(seite, "Sonstiges")
        reiter.addTab(self._speicher_seite(e), "Speichertasten")
        self.gateway_seite = GatewaySeite(self, e, eingaenge, ausgaenge)
        reiter.addTab(self.gateway_seite, "Gateway")
        fett = QFont(reiter.tabBar().font())          # Reiter sind fett beschriftet (Stylesheet)
        fett.setBold(True)
        fm = QFontMetrics(fett)                      # Fenster so breit, dass alle Reiter sichtbar sind
        self.setMinimumWidth(max(520, sum(fm.horizontalAdvance(reiter.tabText(i)) + 46
                                          for i in range(reiter.count())) + 40))

        knoepfe = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        knoepfe.button(QDialogButtonBox.Save).setText("Speichern")
        knoepfe.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        knoepfe.accepted.connect(self.accept)
        knoepfe.rejected.connect(self.reject)
        haupt.addWidget(knoepfe)

    def _toene_seite(self, e):
        seite = QWidget()
        lay = QVBoxLayout(seite)
        oz = QHBoxLayout()
        self.ton_ordner = QLineEdit(e.get("ton_ordner") or os.path.join(DATEN, "toene"))
        wahl = QPushButton("Ordner wählen …")
        wahl.clicked.connect(self._ton_ordner_waehlen)
        oz.addWidget(QLabel("Speicherort:"))
        oz.addWidget(self.ton_ordner, 1)
        oz.addWidget(wahl)
        lay.addLayout(oz)
        raster = QGridLayout()
        raster.addWidget(QLabel("<b>Aktiv / Ereignis</b>"), 0, 0)
        raster.addWidget(QLabel("<b>Datei</b> (leer = eingebauter Ton)"), 0, 1)
        self.ton_felder = {}
        for z, (art, name, _m) in enumerate(toene.EREIGNISSE, start=1):
            an = QCheckBox(name)
            an.setChecked(e.get(f"ton_{art}_an", "1") == "1")
            datei = QComboBox()
            datei.setEditable(True)
            datei.setCurrentText(e.get(f"ton_{art}_datei", ""))
            datei.setMinimumWidth(220)
            such = QPushButton("…")
            such.setFixedWidth(42)
            such.clicked.connect(lambda _=False, d=datei: self._ton_datei_waehlen(d))
            test = QPushButton("▶")
            test.setFixedWidth(42)
            test.setToolTip("Probehören")
            test.clicked.connect(lambda _=False, a=art: self._ton_testen(a))
            raster.addWidget(an, z, 0)
            raster.addWidget(datei, z, 1)
            raster.addWidget(such, z, 2)
            raster.addWidget(test, z, 3)
            self.ton_felder[art] = (an, datei)
        raster.setColumnStretch(1, 1)
        lay.addLayout(raster)
        sz = QHBoxLayout()
        self.stundenansage = QCheckBox("Stundenansage zur vollen Stunde (nur bei mir, wird nicht gesendet)")
        self.stundenansage.setChecked(e.get("stundenansage", "1") == "1")
        probe = QPushButton("▶")
        probe.setFixedWidth(42)
        probe.setToolTip("Ansage der aktuellen Stunde probehören")
        probe.clicked.connect(self._ansage_testen)
        sz.addWidget(self.stundenansage, 1)
        sz.addWidget(probe)
        lay.addLayout(sz)
        az = QHBoxLayout()
        self.ansage_ordner = QLineEdit(e.get("ansage_ordner_" + sprachen.SPRACHE, ""))
        self.ansage_ordner.setPlaceholderText("leer = mitgelieferte Ansage")
        self.ansage_ordner.setToolTip("Ordner mit eigenen Dateien stunde_00.wav … stunde_23.wav (WAV, 16 Bit). "
                                      "Gilt für die eingestellte Sprache.")
        awahl = QPushButton("Ordner wählen …")
        awahl.clicked.connect(self._ansage_ordner_waehlen)
        az.addWidget(QLabel("Eigene Ansagen:"))
        az.addWidget(self.ansage_ordner, 1)
        az.addWidget(awahl)
        lay.addLayout(az)
        lz = QHBoxLayout()
        self.ton_laut = QSlider(Qt.Horizontal)
        self.ton_laut.setRange(0, 100)
        self.ton_laut.setValue(int(float(e.get("ton_lautstaerke", "0.6") or 0.6) * 100))
        lz.addWidget(QLabel("Lautstärke der Töne:"))
        lz.addWidget(self.ton_laut, 1)
        lay.addLayout(lz)
        lay.addStretch(1)
        self._ton_listen_fuellen()
        return seite

    def _ton_listen_fuellen(self):
        dateien = toene.wav_dateien(self.ton_ordner.text().strip())
        for _an, combo in self.ton_felder.values():
            jetzt = combo.currentText()
            combo.clear()
            combo.addItems([""] + dateien)
            combo.setCurrentText(jetzt)

    def _ansage_ordner_waehlen(self):
        d = QFileDialog.getExistingDirectory(self, "Ordner mit eigenen Ansagen wählen",
                                             self.ansage_ordner.text() or os.path.expanduser("~"))
        if d:
            self.ansage_ordner.setText(d)

    def _ton_ordner_waehlen(self):
        d = QFileDialog.getExistingDirectory(self, "Ordner mit Tönen wählen", self.ton_ordner.text())
        if d:
            self.ton_ordner.setText(d)
            self._ton_listen_fuellen()

    def _ton_datei_waehlen(self, combo):
        f, _ = QFileDialog.getOpenFileName(self, "Ton wählen", self.ton_ordner.text(), "WAV-Dateien (*.wav)")
        if f:
            if os.path.dirname(f) == self.ton_ordner.text().strip():
                f = os.path.basename(f)
            combo.setCurrentText(f)

    def _ton_werte(self):
        w = {"ton_ordner": self.ton_ordner.text().strip(),
             "ton_lautstaerke": f"{self.ton_laut.value() / 100:g}",
             "stundenansage": "1" if self.stundenansage.isChecked() else "0",
             "ansage_ordner_" + sprachen.SPRACHE: self.ansage_ordner.text().strip()}
        for art, (an, combo) in self.ton_felder.items():
            w[f"ton_{art}_an"] = "1" if an.isChecked() else "0"
            w[f"ton_{art}_datei"] = combo.currentText().strip()
        return w

    def _ansage_testen(self):
        probe = dict(self.e, **self._ton_werte())
        pfad = ansage_datei(time.localtime().tm_hour, self.ansage_ordner.text().strip())
        if pfad:
            toene.Toene(probe).spiele_datei(pfad)

    def _ton_testen(self, art):
        probe = dict(self.e, **self._ton_werte())
        toene.Toene(probe).spiele(art, erzwingen=True)

    def _mikro_test(self, an):
        if not an:
            self._test_stopp()
            return
        try:
            import sounddevice as sd
            import array
            from ton_ausgabe import pegel_db
            std = T("Standard (Systemeinstellung)")
            geraet = None if self.eingang.currentText() == std else self.eingang.currentText()

            from ton_ausgabe import eingabe_oeffnen

            def rueckruf(pcm8):
                a = array.array("h", pcm8)
                v = self.mikro.value() / 100 * self.verst.value() / 10
                for i, w in enumerate(a):
                    w = int(w * v)
                    a[i] = 32767 if w > 32767 else (-32768 if w < -32768 else w)
                self._test_wert = max(-50.0, min(0.0, pegel_db(a.tobytes())))

            self._test_stream = eingabe_oeffnen(geraet, 800, rueckruf)
            self._test_uhr.start(100)
            self.test_knopf.setText("Test beenden")
        except Exception as fehler:
            self.test_knopf.setChecked(False)
            QMessageBox.warning(self, "Mikrofon testen", f"Mikrofon geht nicht:\n{fehler}")

    def _test_stopp(self):
        self.gateway_seite.test_stopp()
        self._test_uhr.stop()
        if self._test_stream:
            from ton_ausgabe import schliessen
            schliessen(self._test_stream, warten=0.5)
            self._test_stream = None
        self.test_knopf.setText("Mikrofon testen")
        pegel_setzen(self.test_pegel, -50)

    def done(self, r):
        self._test_stopp()
        super().done(r)

    def reject(self):
        self.eltern.farbmodus(self.e.get("farbmodus") or farbmodi.STANDARD_MODUS, speichern=False)
        super().reject()

    # ---------- Konten
    def _zugang_merken(self):
        """Formularfelder ins gerade gewaehlte Konto schreiben."""
        self.e.update(email=self.email.text().strip(), passwort=self.passwort.text().strip().upper(),
                      rufzeichen=self._ruf_name(), land=self.land.text().strip(),
                      stadt=self._stadt_teil(), beschreibung=eigener_text(self.beschreibung.text()),
                      sysman=self.sysman.wert())
        profil_speichern(self.e, self._profil_aktiv)

    def _zugang_zeigen(self):
        ruf, _, name = self.e.get("rufzeichen", "").partition(",")
        stadt, _, teil = self.e.get("stadt", "").partition(" - ")
        self.rufzeichen.setText(ruf.strip().upper())
        self.name.setText(name.strip())
        self.stadt.setText(stadt.strip())
        self.stadtteil.setText(teil.strip())
        self.email.setText(self.e.get("email", ""))
        self.passwort.setText(self.e.get("passwort", "").upper())
        self.land.setText(self.e.get("land", ""))
        self.beschreibung.setText(self.e.get("beschreibung", ""))
        self.sysman.setze(self.e.get("sysman", ""))

    def _profil_gewechselt(self, name):
        if not name or name == self._profil_aktiv:
            return
        self._zugang_merken()
        profil_laden(self.e, name)
        self._profil_aktiv = name
        self._zugang_zeigen()

    def _profil_neu(self):
        name, ok = QInputDialog.getText(self, "Neues Konto", "Name für das Konto (z.B. EU oder RU):")
        name = name.strip().replace(";", " ").replace("=", " ")
        if not ok or not name:
            return
        if self.profil.findText(name) >= 0:
            self.profil.setCurrentText(name)
            return
        self._zugang_merken()
        for k in ("email", "passwort", "rufzeichen", "stadt"):
            self.e[k] = ""
        self.e["beschreibung"] = STANDARD_TEXT
        profil_speichern(self.e, name)
        self._profil_aktiv = name
        self.profil.blockSignals(True)
        self.profil.addItem(name)
        self.profil.setCurrentText(name)
        self.profil.blockSignals(False)
        self._zugang_zeigen()

    def _profil_umbenennen(self):
        alt = self._profil_aktiv
        name, ok = QInputDialog.getText(self, "Konto umbenennen", "Neuer Name für das Konto:", text=alt)
        name = name.strip().replace(";", " ").replace("=", " ")
        if not ok or not name or name == alt:
            return
        if self.profil.findText(name) >= 0:
            QMessageBox.information(self, "Konto", f"Ein Konto „{name}“ gibt es schon.")
            return
        self._zugang_merken()
        namen = [name if n == alt else n for n in self.e.get("profile", "").split(";") if n]
        profil_loeschen(self.e, alt)
        self.e["profile"] = ";".join(namen)
        profil_speichern(self.e, name)
        self._profil_aktiv = name
        self.profil.blockSignals(True)
        self.profil.setItemText(self.profil.currentIndex(), name)
        self.profil.blockSignals(False)

    def _profil_weg(self):
        if self.profil.count() <= 1:
            QMessageBox.information(self, "Konto", "Das letzte Konto kann nicht gelöscht werden.")
            return
        name = self._profil_aktiv
        if QMessageBox.question(self, "Konto", f"Konto „{name}“ löschen?") != QMessageBox.Yes:
            return
        profil_loeschen(self.e, name)
        self.profil.blockSignals(True)
        self.profil.removeItem(self.profil.findText(name))
        self.profil.blockSignals(False)
        self._profil_aktiv = self.profil.currentText()
        profil_laden(self.e, self._profil_aktiv)
        self._zugang_zeigen()

    def _ruf_gross(self, text):
        """Rufzeichen beim Tippen: nur A-Z, 0-9 und /, immer gross."""
        neu = re.sub(r"[^A-Z0-9/]", "", text.upper())
        if neu != text:
            pos = self.rufzeichen.cursorPosition() - (len(text) - len(neu))
            self.rufzeichen.setText(neu)
            self.rufzeichen.setCursorPosition(max(0, pos))

    def _taste_hinweis_zeigen(self):
        if sprechtaste_extern.schreibtaste(self.taste.code):
            self.taste_hinweis.setText(
                "Diese Taste wirkt nur, solange der FRN-Client vorne ist, sonst würde Schreiben in "
                "anderen Programmen senden. Für Senden auch im Hintergrund eine Taste wie F9, Pause "
                "oder Rollen wählen.")
        else:
            self.taste_hinweis.setText(
                "Diese Taste wirkt auch, wenn ein anderes Programm vorne ist."
                + (" Auf dem Mac dafür einmal unter Systemeinstellungen › Datenschutz & Sicherheit › "
                   "Eingabeüberwachung den FRN-Client erlauben." if sys.platform == "darwin" else ""))

    def _pw_gross(self, text):
        """Passwort beim Tippen/Einfuegen immer gross (der Server nimmt nur Grossbuchstaben)."""
        if text != text.upper():
            pos = self.passwort.cursorPosition()
            self.passwort.setText(text.upper())
            self.passwort.setCursorPosition(pos)

    def _ruf_name(self):
        ruf, name = self.rufzeichen.text().strip().upper(), self.name.text().strip()
        return f"{ruf}, {name}" if ruf and name else ruf or name

    def _stadt_teil(self):
        stadt, teil = self.stadt.text().strip(), self.stadtteil.text().strip()
        return f"{stadt} - {teil}" if stadt and teil else stadt or teil

    def _passwort_anfordern(self):
        ruf, mail = self._ruf_name(), self.email.text().strip()
        stadt = self._stadt_teil()
        fehler = sysman.pruefe_angaben(ruf, mail, stadt)
        if fehler:
            QMessageBox.warning(self, "Passwort anfordern", "Bitte erst ergänzen:\n\n• " + "\n• ".join(fehler))
            return
        ziel = self.sysman.wert()
        frage = (f"Deine Angaben werden an {ziel} geschickt:\n\n{ruf}\n{mail}\n"
                 f"{self.land.text().strip()}, {stadt}\n\nDas Passwort kommt dann per E-Mail. Weiter?")
        if QMessageBox.question(self, "Passwort anfordern", frage) != QMessageBox.Yes:
            return
        try:
            _, text = sysman.passwort_anfordern(ziel, ruf, mail, self.land.text().strip(), stadt,
                                                gesendete_beschreibung(self.beschreibung.text()))
        except OSError as e:
            text = f"Der Systemmanager ist nicht erreichbar: {e}"
        QMessageBox.information(self, "Passwort anfordern", text)

    def _speicher_seite(self, e):
        seite = QWidget()
        lay = QVBoxLayout(seite)
        hinweis = QLabel("Kurz drücken = verbinden.  10 Sekunden gedrückt halten = aktuellen "
                         "Server und Raum speichern.  Hier kannst du sie auch von Hand ändern.")
        hinweis.setWordWrap(True)
        lay.addWidget(hinweis)
        raster = QGridLayout()
        for sp, text in enumerate(("Nr.", "Beschriftung", "Server (Adresse:Port)", "Raum")):
            raster.addWidget(QLabel(f"<b>{T(text)}</b>"), 0, sp)
        self.speicher_felder = []
        for n in range(1, SPEICHER_ANZAHL + 1):
            name = QLineEdit(e.get(f"speicher.{n}.name", ""))
            server = QLineEdit(e.get(f"speicher.{n}.server", ""))
            server.setPlaceholderText("Server:Port")
            raum = QLineEdit(e.get(f"speicher.{n}.raum", ""))
            leeren = QPushButton("Leeren")
            leeren.clicked.connect(lambda _=False, f=(name, server, raum): [x.clear() for x in f])
            raster.addWidget(QLabel(str(n)), n, 0)
            raster.addWidget(name, n, 1)
            raster.addWidget(server, n, 2)
            raster.addWidget(raum, n, 3)
            raster.addWidget(leeren, n, 4)
            self.speicher_felder.append((name, server, raum))
        raster.setColumnStretch(2, 1)
        lay.addLayout(raster)
        lay.addStretch(1)
        return seite

    def _speicher_werte(self):
        w = {}
        for n, (name, server, raum) in enumerate(self.speicher_felder, start=1):
            adr = server.text().strip().replace(" ", "")
            w[f"speicher.{n}.server"] = adr
            w[f"speicher.{n}.raum"] = raum.text().strip()
            w[f"speicher.{n}.name"] = name.text().strip() or (kurzname(adr) if adr else "")
        return w

    def werte(self):
        e = dict(self.e)
        std = T("Standard (Systemeinstellung)")
        e.update(email=self.email.text().strip(), rufzeichen=self._ruf_name(),
                 land=self.land.text().strip(), stadt=self._stadt_teil(),
                 beschreibung=eigener_text(self.beschreibung.text()),
                 sysman=self.sysman.wert(),
                 sysman_eigene=";".join(self.sysman.eigene()),
                 mikro_lautstaerke=f"{self.mikro.value() / 100:g}",
                 mikro_verstaerkung=f"{self.verst.value() / 10:g}",
                 eingabe_geraet="" if self.eingang.currentText() == std else self.eingang.currentText(),
                 ausgabe_geraet="" if self.ausgang.currentText() == std else self.ausgang.currentText(),
                 lautstaerke=f"{self.lautstaerke.value() / 100:g}",
                 farbmodus=self.farbe.currentData(),
                 sprache=self.sprache.currentData(),
                 sprechtaste_code=str(self.taste.code),
                 sprechtaste_nativ=str(self.taste.nativ),
                 ptt_seriell=self.seriell.currentData() or "",
                 sprechtaste_umschalten="1" if self.modus.currentIndex() == 1 else "0",
                 passwort=self.passwort.text().strip().upper(),
                 schriftgroesse=str(self.schrift.value()),
                 auto_verbinden="1" if self.auto_verbinden.isChecked() else "0",
                 neu_verbinden="1" if self.neu_verbinden.isChecked() else "0",
                 update_pruefen="1" if self.update_pruefen.isChecked() else "0",
                 **self._ton_werte(), **self._speicher_werte(), **self.gateway_seite.werte())
        profil_speichern(e, self._profil_aktiv)
        return e


class ListenAuswahl(QWidget):
    """Auswahlliste mit festen Eintraegen (bleiben immer) und eigenen Eintraegen.
    ＋ fuegt einen eigenen Eintrag hinzu, ✕ loescht den gewaehlten eigenen Eintrag."""

    def __init__(self, eingebaut, eigene, aktuell, titel, hinweis):
        super().__init__()
        self.eingebaut = [a for _k, a in eingebaut]
        self.titel, self.hinweis = titel, hinweis
        self.combo = QComboBox()
        for kurz, adr in eingebaut:
            self.combo.addItem(f"{kurz}  –  {adr}", adr)
        for adr in eigene:
            if adr not in self.eingebaut:
                self.combo.addItem(T("eigener") + f"  –  {adr}", adr)
        if aktuell and self.combo.findData(aktuell) < 0:
            self.combo.addItem(T("eigener") + f"  –  {aktuell}", aktuell)
        self.combo.setCurrentIndex(max(0, self.combo.findData(aktuell)))
        plus = QPushButton("+")
        plus.setFixedWidth(40)
        plus.setToolTip(titel)
        plus.clicked.connect(self._hinzu)
        self.weg = QPushButton("✕")
        self.weg.setFixedWidth(40)
        self.weg.setToolTip("Gewählten eigenen Eintrag löschen")
        self.weg.clicked.connect(self._loeschen)
        self.combo.currentIndexChanged.connect(self._knoepfe)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.combo, 1)
        lay.addWidget(plus)
        lay.addWidget(self.weg)
        self._knoepfe()

    def _knoepfe(self):
        self.weg.setEnabled(self.wert() not in self.eingebaut)

    def setze(self, adr):
        i = self.combo.findData(adr)
        if i < 0 and adr:
            self.combo.addItem(T("eigener") + f"  –  {adr}", adr)
            i = self.combo.count() - 1
        self.combo.setCurrentIndex(max(0, i))

    def _hinzu(self):
        text, ok = QInputDialog.getText(self, self.titel, self.hinweis)
        adr = text.strip().replace(" ", "")
        if not ok or not adr:
            return
        if ":" not in adr:
            adr += ":10025"
        i = self.combo.findData(adr)
        if i < 0:
            self.combo.addItem(T("eigener") + f"  –  {adr}", adr)
            i = self.combo.count() - 1
        self.combo.setCurrentIndex(i)

    def _loeschen(self):
        if self.wert() not in self.eingebaut:
            self.combo.removeItem(self.combo.currentIndex())

    def wert(self):
        return self.combo.currentData() or ""

    def eigene(self):
        return [self.combo.itemData(i) for i in range(self.combo.count())
                if self.combo.itemData(i) not in self.eingebaut]


class TastenFeld(QPushButton):
    """Knopf zum Festlegen der Sprechtaste: anklicken, dann gewuenschte Taste druecken."""

    def __init__(self, code, nativ=0):
        super().__init__()
        self.code = code
        self.nativ = nativ          # Systemcode der Taste (fuer die Sprechtaste im Hintergrund)
        self.wartet = False
        self.geaendert = None
        self.clicked.connect(self._start)
        self._zeige()

    def _zeige(self):
        self.setText(f"{tasten_name(self.code)}   (zum Ändern klicken)")

    def _start(self):
        self.wartet = True
        self.setText("Jetzt die gewünschte Taste drücken …")
        self.grabKeyboard()

    def keyPressEvent(self, ev):
        if not self.wartet:
            return super().keyPressEvent(ev)
        self.releaseKeyboard()
        self.wartet = False
        if ev.key() != Qt.Key_Escape:
            self.code = int(ev.key())
            try:
                self.nativ = int(ev.nativeVirtualKey())
            except Exception:
                self.nativ = 0
        self._zeige()
        if self.geaendert:
            self.geaendert()

    def focusOutEvent(self, ev):
        if self.wartet:
            self.releaseKeyboard()
            self.wartet = False
            self._zeige()
        super().focusOutEvent(ev)


def tasten_name(code):
    namen = {int(Qt.Key_Space): "Leertaste", int(Qt.Key_Control): "Strg/Ctrl",
             int(Qt.Key_Alt): "Alt/Option", int(Qt.Key_Shift): "Umschalt",
             int(Qt.Key_Meta): "Ctrl (Mac)"}
    return namen.get(code) or QKeySequence(code).toString() or f"Taste {code}"


def _tonweg():
    try:
        import ton_ausgabe
        return ton_ausgabe.TONWEG
    except Exception as e:
        return f"nicht verfügbar ({e})"


def audio_geraete():
    try:
        import sounddevice as sd
        geraete = sd.query_devices()
    except Exception:
        return [], []
    ein = [d["name"] for d in geraete if d["max_input_channels"] > 0]
    aus = [d["name"] for d in geraete if d["max_output_channels"] > 0]
    return ein, aus


# ------------------------------------------------------------------ Hauptfenster
class Hauptfenster(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(PROGRAMMNAME)
        self._zugeklappt_gesehen = set()
        self.resize(1000, 650)
        self.e = lade_einstellungen()
        passwort_aus_schluesselbund_uebernehmen(self.e)
        self.bruecke = Bruecke()
        self.bruecke.ereignis.connect(self._ereignis)
        self.client = None
        self.ton = None
        self.gateway = None
        self._gw_versuche = 0
        self._hoeren = True
        self._letztes_tonpaket = 0.0
        self.sprecher = None
        self.letztes_paket = 0.0
        self.toene = toene.Toene(self.e)
        self._qrt = False
        self.toene.stumm = lambda: self._qrt or self._gleiche_soundkarte()         # QRT: keine Toene, nichts (auch Speicher-Quittung)
        self._absichtlich_getrennt = True
        self._erste_liste = False
        self._baue_oberflaeche()
        self._taste_global = None
        self._taste_seriell = None
        QTimer.singleShot(300, self._externe_sprechtaste)
        self.farbmodus(self.e.get("farbmodus") or farbmodi.STANDARD_MODUS)
        self._ton_starten()
        self._gateway_starten()
        self._ton_timer = QTimer(self)
        self._ton_timer.timeout.connect(self._ton_wache)
        self._ton_timer.start(3000)
        self.uhr = QTimer(self)
        self.uhr.timeout.connect(self._takt)
        self.uhr.start(200)
        self.sm_uhr = QTimer(self)                  # Serverliste jede Minute neu holen
        self.sm_uhr.timeout.connect(self._serverliste_holen)
        self.sm_uhr.start(60000)
        QTimer.singleShot(300, self._serverliste_holen)
        if not self.e["email"] or not self.e["rufzeichen"]:
            QTimer.singleShot(300, self.einstellungen)
        elif self.e.get("auto_verbinden") == "1":
            # nach einem Neustart (Sprache) erst warten, bis der Server die alte Verbindung abgemeldet hat
            if self._gateway_an():
                self._gw_versuche = 1         # läuft unbeaufsichtigt: bei Fehlern weiter versuchen
            QTimer.singleShot(6000 if os.environ.pop("FRN_NEUSTART", "") else 500, self.verbinden)
        if self.e.get("update_pruefen", "1") == "1":
            QTimer.singleShot(5000, lambda: self._update_suchen(still=True))

    # ---------- Aufbau
    def _baue_oberflaeche(self):
        self.menuBar().setNativeMenuBar(False)      # Menue im Fenster, auch auf dem Mac
        menue = self.menuBar().addMenu("Client")
        self._einst_aktion = menue.addAction("Einstellungen …", self.einstellungen)
        menue.addSeparator()
        if sys.platform.startswith("linux") and os.path.exists("/usr/bin/apt-get"):
            menue.addAction("Update installieren …", self._linux_update)   # .deb waehlen, Passwort, fertig
        menue.addAction("Nach neuer Version suchen …", lambda: self._update_suchen(still=False))
        menue.addAction("Über FRN-Client …", self._ueber)
        menue.addAction("Beenden", self.close)
        ansicht = self.menuBar().addMenu("Ansicht")
        farben = ansicht.addMenu("Farbmodus")
        for name in farbmodi.FARBMODI:
            a = farben.addAction(T(name))
            a.setData(name)
            a.setCheckable(True)
            a.setChecked(name == self.e.get("farbmodus"))
            a.triggered.connect(lambda _=False, n=name: self.farbmodus(n))
        self._farb_aktionen = farben.actions()
        ansicht.addSeparator()
        mini_a = ansicht.addAction("Mini-Ansicht (immer im Vordergrund)")
        mini_a.setShortcut(QKeySequence("Ctrl+M"))
        mini_a.triggered.connect(self.mini_an)
        # Sprache: eigenes Menue, immer "Language" (auch wer die eingestellte Sprache nicht versteht, findet es)
        kugel = "\U0001F310"
        titel = "Language"
        if QFontMetrics(self.menuBar().font()).inFontUcs4(ord(kugel)):
            titel = kugel + " " + titel
        self._sprach_aktionen = []
        with sprachen.roh():                          # Titel und Namen nie uebersetzen
            sprache_m = self.menuBar().addMenu(titel)
            for kurz, name in sprachen.SPRACHEN:
                a = QAction(name, self)
                a.setData(kurz)
                a.setCheckable(True)
                a.setChecked(kurz == sprachen.SPRACHE)
                a.triggered.connect(lambda _=False, k=kurz: self._sprache_waehlen(k))
                sprache_m.addAction(a)
                self._sprach_aktionen.append(a)

        oben = QHBoxLayout()
        self.server = QComboBox()
        self.server.setEditable(True)
        self.server.addItems([s for s in self.e["letzte_server"].split(";") if s])
        self.server.setCurrentText(f"{self.e['server']}:{self.e['port']}")
        self.server.setMinimumWidth(220)
        self.raum = QComboBox()
        self.raum.setEditable(True)
        self.raum.addItems([r for r in self.e["letzte_raeume"].split(";") if r])
        self.raum.setCurrentText(self.e["raum"])
        self.raum.setMinimumWidth(140)
        # anderen Server gewählt -> Räume genau dieses Servers anbieten
        self.server.currentTextChanged.connect(self._server_gewaehlt)
        # bei bestehender Verbindung: Auswahl wechselt sofort Raum bzw. Server
        self.raum.activated.connect(self._raum_ausgewaehlt)
        self.server.activated.connect(self._server_ausgewaehlt)
        self.verbinden_knopf = QPushButton("Verbinden")
        self.verbinden_knopf.setObjectName("haupt")
        self.verbinden_knopf.clicked.connect(self.verbinden_umschalten)
        self.status = QComboBox()
        self.status.addItems(["QRV", "QRL", "QRT"])
        self.status.currentIndexChanged.connect(self._status_geaendert)
        self.status.setEnabled(False)
        server_weg = QPushButton("✕")
        server_weg.setFixedWidth(32)
        server_weg.setObjectName("klein")
        server_weg.setToolTip("Diesen Server aus der Liste der zuletzt benutzten löschen")
        server_weg.clicked.connect(self._server_loeschen)
        self.konto = QComboBox()
        self.konto.setToolTip("Konto wechseln (Zugangsdaten und Systemmanager)")
        self.konto.activated.connect(self._konto_gewaehlt)
        self._konten_fuellen()
        punkt = QLabel("◉")
        punkt.setObjectName("marke_punkt")
        punkt.setAlignment(Qt.AlignCenter)
        marke = QLabel("FRN-Client")
        marke.setObjectName("marke")
        oben.addWidget(punkt)
        oben.addWidget(marke)
        oben.addSpacing(10)
        oben.addWidget(QLabel("Konto:"))
        oben.addWidget(self.konto)
        oben.addWidget(QLabel("Server:"))
        oben.addWidget(self.server)
        oben.addWidget(server_weg)
        oben.addWidget(QLabel("Raum:"))
        oben.addWidget(self.raum)
        oben.addWidget(self.verbinden_knopf)
        oben.addStretch(1)
        oben.addWidget(QLabel("Status:"))
        oben.addWidget(self.status)
        mini_knopf = QPushButton("▣  Mini")
        mini_knopf.setToolTip("Kleine Ansicht, immer im Vordergrund")
        mini_knopf.clicked.connect(self.mini_an)
        oben.addWidget(mini_knopf)
        self.zahnrad = QPushButton("⚙  Einstellungen")
        self.zahnrad.clicked.connect(lambda: self.einstellungen())
        oben.addWidget(self.zahnrad)

        # links (ein-/ausklappbar): Serverliste als Baum Sysman > Server > Raeume
        self.serverbaum = QTreeWidget()
        self.serverbaum.setHeaderHidden(True)
        self.serverbaum.itemDoubleClicked.connect(self._baum_doppelklick)
        self.serverbaum.setToolTip("Doppelklick auf einen Raum wechselt dorthin")
        self.serverbaum.setObjectName("serverbaum")
        self.serverbaum.setItemDelegate(ServerZeile(self))
        self.serverbaum.setMouseTracking(True)
        self.serverbaum.setIndentation(14)
        self.serverbaum.setAnimated(True)
        self.serverbaum.setVerticalScrollMode(QTreeWidget.ScrollPerPixel)
        self.baum_suche = QLineEdit()
        self.baum_suche.setPlaceholderText("Server, Raum oder Rufzeichen suchen …")
        self.baum_suche.setClearButtonEnabled(True)
        self.baum_suche.textChanged.connect(self._baum_filtern)
        self.seitenleiste = _karte()
        sl = self.seitenleiste.layout()
        kopf = QHBoxLayout()
        kopf.setContentsMargins(0, 0, 0, 0)
        zu_knopf = QPushButton("«")
        zu_knopf.setFixedWidth(34)
        zu_knopf.setObjectName("klein")
        zu_knopf.setFixedHeight(28)
        zu_knopf.setToolTip("Serverliste einklappen")
        zu_knopf.clicked.connect(lambda: self._seitenleiste_umschalten(False))
        kopf.addWidget(zu_knopf)
        kopf.addWidget(_titel("Serverliste"), 1)
        sl.addLayout(kopf)
        sl.addWidget(self.baum_suche)
        sl.addWidget(self.serverbaum, 1)
        self.seitenleiste.setMinimumWidth(200)
        # schmale Leiste, die nur bei eingeklappter Serverliste zu sehen ist
        self.leiste_zu = QPushButton("»")
        self.leiste_zu.setFixedWidth(34)
        self.leiste_zu.setObjectName("klein")
        self.leiste_zu.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.leiste_zu.setToolTip("Serverliste ausklappen")
        self.leiste_zu.clicked.connect(lambda: self._seitenleiste_umschalten(True))
        self._baum_fuellen([])

        self.teilnehmer = QTreeWidget()
        self.teilnehmer.setHeaderLabels(["Teilnehmer", "Band/Kanal", "Status", "Ort", "Beschreibung"])
        self.teilnehmer.setRootIsDecorated(False)
        # Darstellung als Karten: alle Angaben stehen in Spalte 0, die übrigen Spalten
        # halten nur die Daten (Rechtsklick, Vergleich usw. bleiben unverändert)
        self.teilnehmer.setObjectName("karten")
        self.teilnehmer.setHeaderHidden(True)
        for sp in range(1, 5):
            self.teilnehmer.setColumnHidden(sp, True)
        self.teilnehmer.setUniformRowHeights(True)
        self.teilnehmer.setIndentation(0)
        self.teilnehmer.setMouseTracking(True)
        self.teilnehmer.setVerticalScrollMode(QTreeWidget.ScrollPerPixel)
        self.teilnehmer.setContextMenuPolicy(Qt.CustomContextMenu)
        self.teilnehmer.customContextMenuRequested.connect(self._teilnehmer_menue)
        # oben: Reiter Teilnehmer, Ereignisse und (fuer Admins) die Verwaltungslisten
        self.reiter_oben = QTabWidget()
        self.reiter_oben.addTab(self.teilnehmer, "Teilnehmer im Raum")
        self.ereignisse = QTreeWidget()           # Ereignisprotokoll
        self.ereignisse.setHeaderLabels(["Server, Raum", "Zeitpunkt", "Typ", "Beschreibung"])
        self.ereignisse.setRootIsDecorated(False)
        for i in range(3):
            self.ereignisse.header().setSectionResizeMode(i, QHeaderView.ResizeToContents)
        self.reiter_oben.addTab(self.ereignisse, "Ereignisprotokoll")
        self._ort = ""                            # "host:port, Raum" fuer das Protokoll
        self._vorige_listen = {}
        self._eigene_aktionen = {}               # Kennung -> Zeitpunkt der eigenen Admin-Aktion
        self.admin_listen = {}            # Kennbyte -> QTreeWidget
        self._vorige_teilnehmer = None
        self.teilnehmer.setItemDelegate(TeilnehmerKarte(self))
        teil_box = _karte(self.reiter_oben)

        # unten in der Mitte: Chat
        self.chat = QTextBrowser()
        self.chat.setOpenExternalLinks(True)
        self.empfaenger = QComboBox()
        self.empfaenger.addItem("an alle", "")
        self.eingabe = QLineEdit()
        self.eingabe.setPlaceholderText("Nachricht eingeben, Enter zum Senden")
        self.eingabe.returnPressed.connect(self.chat_senden)
        senden = QPushButton("Senden")
        senden.clicked.connect(self.chat_senden)
        zeile = QHBoxLayout()
        zeile.addWidget(self.empfaenger)
        zeile.addWidget(self.eingabe, 1)
        zeile.addWidget(senden)
        chat_box = _karte()
        rl = chat_box.layout()
        chat_kopf = QHBoxLayout()
        chat_kopf.setContentsMargins(0, 0, 0, 0)
        chat_kopf.addWidget(_titel("Chat"))
        chat_kopf.addStretch(1)
        self.chat_knopf = QPushButton()                 # Chat ein-/ausklappen
        self.chat_knopf.setObjectName("klein")
        self.chat_knopf.setFixedSize(30, 26)
        self.chat_knopf.setFocusPolicy(Qt.NoFocus)      # Leertaste (Sprechtaste) nie auslösen
        self.chat_knopf.clicked.connect(lambda: self._chat_umschalten(not self.chat.isVisible()))
        chat_kopf.addWidget(self.chat_knopf)
        rl.addLayout(chat_kopf)
        rl.addWidget(self.chat, 1)
        self.chat_zeile = QWidget()
        self.chat_zeile.setLayout(zeile)
        zeile.setContentsMargins(0, 0, 0, 0)
        rl.addWidget(self.chat_zeile)
        self.chat_box = chat_box

        mitte_teiler = QSplitter(Qt.Vertical)      # oben Teilnehmer, unten Chat
        mitte_teiler.addWidget(teil_box)
        mitte_teiler.addWidget(chat_box)
        mitte_teiler.setStretchFactor(0, 3)
        mitte_teiler.setStretchFactor(1, 2)
        mitte_teiler.setSizes([480, 320])
        self.mitte_teiler = mitte_teiler
        self._chat_hoehe = 320

        teiler = QSplitter()
        teiler.addWidget(self.seitenleiste)
        teiler.addWidget(mitte_teiler)
        teiler.setStretchFactor(0, 1)
        teiler.setStretchFactor(1, 4)
        teiler.setSizes([240, 760])

        # unten: Sprechtaste und Pegel
        self.spricht_anzeige = QLabel("")
        f = QFont()
        f.setPointSize(f.pointSize() + 2)
        f.setBold(True)
        self.spricht_anzeige.setFont(f)
        self.pegel = QProgressBar()
        self.pegel.setRange(-50, 0)
        pegel_setzen(self.pegel, -50)
        self.pegel.setFormat("Mic %v dB")
        self.pegel.setToolTip("Grün = leise bis gut, Gelb (ab -12 dB) = kräftig, richtig für Sprache, Rot (ab -3 dB) = zu laut")
        self.pegel.setMinimumWidth(220)
        self.pegel.setMaximumWidth(300)
        self.netz_pegel = QProgressBar()              # Pegel dessen, was aus dem Netz kommt
        self.netz_pegel.setRange(-50, 0)
        pegel_setzen(self.netz_pegel, -50)
        self.netz_pegel.setFormat("Net %v dB")
        self.netz_pegel.setToolTip("Pegel der Gegenstation (was aus dem Netz ankommt)")
        self.netz_pegel.setMinimumWidth(220)
        self.netz_pegel.setMaximumWidth(300)
        self._netz_zeit = 0.0
        self.letzter_sprecher = None                  # (Rufzeichen/Name, Uhrzeit)
        self.sprechtaste = QPushButton("SPRECHEN")
        self.sprechtaste.setObjectName("sprechen")
        self.sprechtaste.setMinimumHeight(70)
        self.sprechtaste.setMinimumWidth(260)
        self.sprechtaste.setEnabled(False)
        self.sprechtaste.pressed.connect(self._taste_gedrueckt)
        self.sprechtaste.released.connect(self._taste_losgelassen)
        self._sprechtaste_farbe(False)
        unten = QHBoxLayout()
        unten.addWidget(self.spricht_anzeige)
        speicher = QGridLayout()                      # 6 Speichertasten fuer Server + Raum
        speicher.setSpacing(6)
        self.speicher_tasten = []
        for n in range(1, SPEICHER_ANZAHL + 1):
            b = QPushButton()
            b.setObjectName("speicher")
            b.setFocusPolicy(Qt.NoFocus)                 # Leertaste (Sprechtaste) soll sie nie ausloesen
            b.setMinimumHeight(32)
            b.setMinimumWidth(120)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.pressed.connect(lambda n=n: self._speicher_gedrueckt(n))
            b.released.connect(lambda n=n: self._speicher_losgelassen(n))
            speicher.addWidget(b, (n - 1) // 3, (n - 1) % 3)
            self.speicher_tasten.append(b)
        unten.addLayout(speicher, 1)
        balken = QVBoxLayout()
        balken.setSpacing(6)
        balken.addStretch(1)
        balken.addWidget(self.pegel)
        balken.addWidget(self.netz_pegel)
        balken.addStretch(1)
        unten.addLayout(balken)
        unten.addWidget(self.sprechtaste)
        self._speicher_halten = None                  # (Nummer, Startzeit) waehrend gedrueckt
        self._speicher_aktiv = None
        self._speicher_beschriften()

        self.rxtx = QLabel()
        self.rxtx.setObjectName("rxtx")
        self.rxtx.setAlignment(Qt.AlignCenter)
        self.rxtx.setMinimumHeight(44)
        self._rxtx("ruhe")

        mitte = QWidget()
        ml = QVBoxLayout(mitte)
        ml.setContentsMargins(12, 10, 12, 8)
        ml.setSpacing(10)
        kopf_karte = _karte()
        kopf_karte.layout().setContentsMargins(12, 8, 12, 8)
        kopf_karte.layout().addLayout(oben)
        ml.addWidget(kopf_karte)
        self._rx_schein = QGraphicsDropShadowEffect(self.rxtx)   # farbiger Schein um die RX/TX-Zeile
        self._rx_schein.setOffset(0, 6)
        self._rx_schein.setBlurRadius(28)
        self.rxtx.setGraphicsEffect(self._rx_schein)
        ml.addWidget(self.rxtx)
        mittelzeile = QHBoxLayout()
        mittelzeile.addWidget(self.leiste_zu)
        mittelzeile.addWidget(teiler, 1)
        ml.addLayout(mittelzeile, 1)
        self._seitenleiste_umschalten(self.e.get("serverliste_offen", "1") == "1", merken=False)
        self._chat_umschalten(self.e.get("chat_offen", "1") == "1", merken=False)
        unten_karte = _karte()
        unten_karte.layout().setContentsMargins(12, 10, 12, 10)
        unten_karte.layout().addLayout(unten)
        ml.addWidget(unten_karte)
        self.setCentralWidget(mitte)
        self.statusBar().showMessage("Nicht verbunden")
        self.uhr_anzeige = QLabel()                # Uhrzeit des Rechners (Systemzeit)
        self.uhr_anzeige.setToolTip("Uhrzeit dieses Rechners")
        f = self.uhr_anzeige.font()
        f.setBold(True)
        f.setPointSize(f.pointSize() + 2)
        self.uhr_anzeige.setFont(f)
        self.uhr_anzeige.setContentsMargins(8, 0, 10, 0)
        self.gw_anzeige = QLabel()
        self.gw_anzeige.setVisible(False)
        self.statusBar().addPermanentWidget(self.gw_anzeige)
        self.statusBar().addPermanentWidget(self.uhr_anzeige)
        self._uhr_text = ""
        self._angesagt = time.localtime().tm_hour if time.localtime().tm_min <= 3 else None

    # ---------- Serverliste links
    def _chat_umschalten(self, an, merken=True):
        """Chat ein-/ausklappen. Eingeklappt bekommt die Teilnehmerliste den ganzen Platz."""
        if an == self.chat.isVisible() and hasattr(self, "_chat_init"):
            return
        self._chat_init = True
        teiler = self.mitte_teiler
        if not an:
            groessen = teiler.sizes()
            if len(groessen) == 2 and groessen[1] > 80:
                self._chat_hoehe = groessen[1]
        self.chat.setVisible(an)
        self.chat_zeile.setVisible(an)
        self.chat_knopf.setText("▾" if an else "▴")
        self.chat_knopf.setToolTip("Chat einklappen" if an else "Chat aufklappen")
        if an:
            self.chat_box.setMaximumHeight(16777215)
            gesamt = sum(teiler.sizes())
            h = max(150, min(self._chat_hoehe, int(gesamt * 0.4)))
            teiler.setSizes([max(100, gesamt - h), h])
        else:
            self.chat_box.setMaximumHeight(self.chat_box.layout().contentsMargins().top()
                                           + self.chat_box.layout().contentsMargins().bottom()
                                           + self.chat_knopf.height() + 4)
        teiler.handle(1).setEnabled(an)
        if merken:
            self.e["chat_offen"] = "1" if an else "0"
            speichere_einstellungen(self.e)

    def _seitenleiste_umschalten(self, an, merken=True):
        self.seitenleiste.setVisible(an)
        self.leiste_zu.setVisible(not an)
        if merken:
            self.e["serverliste_offen"] = "1" if an else "0"
            speichere_einstellungen(self.e)

    def _baum_fuellen(self, raeume=None):
        """Merkt sich die Raeume des eigenen Servers und zeichnet den Baum neu."""
        if raeume:
            self._eigene_raeume = list(raeume)
        self._baum_zeichnen()

    def _serverliste_holen(self):
        """Fragt im Hintergrund den Systemmanager nach allen Servern (Befehl SM)."""
        if getattr(self, "_sm_laeuft", False):
            return
        self._sm_laeuft = True
        ziel = self.e.get("sysman") or sysman.SYSMAN_LISTE[0]

        def lauf():
            try:
                daten = sysman.serverliste(ziel)
                self.bruecke.ereignis.emit("serverliste", daten)
            except Exception as fehler:
                self.bruecke.ereignis.emit("serverliste_fehler", str(fehler))
        threading.Thread(target=lauf, daemon=True).start()

    def _baum_zeichnen(self):
        bekannt = {}     # Adresse -> aufgeklappt?  (was der Nutzer zuletzt eingestellt hat)
        for i in range(self.serverbaum.topLevelItemCount()):
            top = self.serverbaum.topLevelItem(i)
            for j in range(top.childCount()):
                kind = top.child(j)
                bekannt[kind.toolTip(0)] = kind.isExpanded()
        self.serverbaum.clear()
        sm_name = (self.e.get("sysman") or "Systemmanager").split(":")[0]
        sm = QTreeWidgetItem([sm_name])
        sm.setData(0, Qt.UserRole + 5, "sm")
        self.serverbaum.addTopLevelItem(sm)
        host = self.server.currentText().strip()
        verbunden_mit = host if (self.client and self.client.lauf) else ""
        aktueller_raum = self.raum.currentText()
        liste = getattr(self, "_sm_liste", None)
        if not liste:   # noch keine Liste: wenigstens den eigenen Server zeigen
            liste = [{"name": host.replace(":", " - Port: "), "host": host.partition(":")[0],
                      "port": host.partition(":")[2] or "10024",
                      "raeume": [{"name": r, "teilnehmer": []} for r in
                                 getattr(self, "_eigene_raeume", None)
                                 or [x for x in self.e.get("letzte_raeume", "").split(";") if x]]}]
        gesamt = 0
        for srv in liste:
            adr = f"{srv['host']}:{srv['port']}"
            anzahl = sum(len(r["teilnehmer"]) for r in srv["raeume"])
            gesamt += anzahl
            s_item = QTreeWidgetItem([f"{srv['host']} - {srv['port']}  ({anzahl})"])
            s_item.setToolTip(0, adr)
            eigener = adr == verbunden_mit
            s_item.setData(0, Qt.UserRole + 5, "srv")
            s_item.setData(0, Qt.UserRole + 7, adr)
            s_item.setData(0, Qt.UserRole + 8, anzahl)
            s_item.setData(0, Qt.UserRole + 9, eigener)
            if eigener:
                f = s_item.font(0)
                f.setBold(True)
                s_item.setFont(0, f)
            sm.addChild(s_item)
            for r in srv["raeume"]:
                r_item = QTreeWidgetItem([f"{r['name']}  ({len(r['teilnehmer'])})"
                                          if r["teilnehmer"] else r["name"]])
                r_item.setData(0, Qt.UserRole, (adr, r["name"]))
                r_item.setToolTip(0, "Doppelklick: in diesen Raum gehen")
                r_item.setData(0, Qt.UserRole + 5, "raum")
                r_item.setData(0, Qt.UserRole + 7, r["name"])
                r_item.setData(0, Qt.UserRole + 8, len(r["teilnehmer"]))
                r_item.setData(0, Qt.UserRole + 9, eigener and r["name"] == aktueller_raum)
                if eigener and r["name"] == aktueller_raum:
                    f = r_item.font(0)
                    f.setBold(True)
                    r_item.setFont(0, f)
                for t in r["teilnehmer"]:
                    t_item = QTreeWidgetItem([t.get("ON", "?")])
                    t_item.setIcon(0, symbol(teilnehmer_typ(t), status_farbe(t), verbotszeichen(t)))
                    t_item.setData(0, Qt.UserRole + 5, "tn")
                    t_item.setData(0, Qt.UserRole + 7, t.get("ON", "?"))
                    t_item.setToolTip(0, ", ".join(x for x in (t.get("BC"), t.get("CT"), t.get("NN"), t.get("DS")) if x))
                    r_item.addChild(t_item)
                s_item.addChild(r_item)
            s_item.setExpanded(bekannt.get(adr, eigener and adr not in self._zugeklappt_gesehen))
            if eigener:
                self._zugeklappt_gesehen.add(adr)
        if getattr(self, "_sm_liste", None):
            sm.setText(0, f"{sm_name}  ({len(self._sm_liste)} Server, {gesamt} TN)")
        elif getattr(self, "_sm_fehler", None):
            sm.setText(0, f"{sm_name}  – nicht erreichbar, neuer Versuch gleich")
        else:
            sm.setText(0, f"{sm_name}  – Serverliste wird geladen …")
        sm.setExpanded(True)
        self._baum_filtern()

    def _baum_filtern(self, _text=None):
        """Suchfeld über der Serverliste: zeigt nur Server, deren Name oder Räume passen."""
        such = self.baum_suche.text().strip().lower() if hasattr(self, "baum_suche") else ""
        for i in range(self.serverbaum.topLevelItemCount()):
            top = self.serverbaum.topLevelItem(i)
            for j in range(top.childCount()):
                srv = top.child(j)
                treffer_raum = False
                for k in range(srv.childCount()):
                    raum = srv.child(k)
                    tn_treffer = bool(such) and any(
                        such in (raum.child(n).data(0, Qt.UserRole + 7) or "").lower()
                        for n in range(raum.childCount()))
                    passt = not such or such in (raum.data(0, Qt.UserRole + 7) or "").lower() or tn_treffer
                    if tn_treffer:
                        raum.setExpanded(True)
                    treffer_raum = treffer_raum or (bool(such) and passt)
                    raum.setHidden(bool(such) and not passt and such not in (srv.data(0, Qt.UserRole + 7) or "").lower())
                passt_srv = not such or such in (srv.data(0, Qt.UserRole + 7) or "").lower() or treffer_raum
                srv.setHidden(not passt_srv)
                if such and treffer_raum:
                    srv.setExpanded(True)

    def _baum_doppelklick(self, item, _spalte):
        ziel = item.data(0, Qt.UserRole)
        if not ziel:
            return
        adr, raum = ziel
        if adr != self.server.currentText().strip():
            if self.client and self.client.lauf:
                self.trennen(leise=True)
            self.server.setCurrentText(adr)
        self.raum_wechseln(raum)

    def _sprechtaste_farbe(self, sendet):
        self.sprechtaste.setProperty("sendet", "true" if sendet else "false")
        self.sprechtaste.style().unpolish(self.sprechtaste)
        self.sprechtaste.style().polish(self.sprechtaste)

    def _rxtx(self, modus, text=""):
        """Anzeige oben: Ruhe, RX (jemand spricht) oder TX (du sendest)."""
        f = farbmodi.farben(self.e.get("farbmodus"))
        verlauf = farbmodi.verlauf
        if modus == "rx":
            inhalt, hg, fg, schein = f"{time.strftime('%H:%M:%S')}  –  RX: {text}", \
                verlauf("#15964a", "#22c55e"), "#ffffff", "#22c55e"
        elif modus == "tx":
            inhalt, hg, fg, schein = f"{time.strftime('%H:%M:%S')}  –  TX: {text or 'du sendest'}", \
                verlauf("#c81e1e", "#ef4444"), "#ffffff", "#ef4444"
        elif modus == "tx_ende":                     # letzte Sekunden der Sendezeit
            inhalt, hg, fg, schein = f"{time.strftime('%H:%M:%S')}  –  TX: {text}", \
                verlauf("#c2570c", "#f59e0b"), "#ffffff", "#f59e0b"
        elif modus == "warte":
            inhalt, hg, fg, schein = "TX: warte auf Sendeerlaubnis …", \
                verlauf("#8a6410", "#c08a1a"), "#fff8e6", "#c08a1a"
        else:
            verbunden = bool(self.client and self.client.lauf)
            if verbunden and self.letzter_sprecher:
                inhalt = T("Bereit  ·  zuletzt: {}").replace("{}", f"{self.letzter_sprecher[0]}  ({self.letzter_sprecher[1]})")
            else:
                inhalt = "Bereit  ·  kein Durchgang" if verbunden else "Nicht verbunden"
            hg, fg, schein = f["flaeche"], f["gedimmt"], None
        self._rxtx_modus = modus
        punkt = "●  " if schein else ""
        self.rxtx.setText(punkt + inhalt)
        rand = "none" if schein else f"1px solid {f['rand']}"
        self.rxtx.setStyleSheet(f"QLabel#rxtx{{background:{hg};color:{fg};border-radius:14px;border:{rand};"
                                f"font-size:19px;font-weight:bold;letter-spacing:0.5px;padding:8px 18px}}")
        schein_an = getattr(self, "_rx_schein", None)
        if schein_an is not None:
            schein_an.setEnabled(bool(schein))
            if schein:
                c = QColor(schein)
                c.setAlpha(110)
                schein_an.setColor(c)
        mini = getattr(self, "mini", None)
        if mini is not None and mini.isVisible():
            mini.aktualisieren()

    def mini_an(self):
        if getattr(self, "mini", None) is None:
            self.mini = MiniFenster(self)
        pos = (self.e.get("mini_pos") or "").split(",")
        self.mini.adjustSize()
        if len(pos) == 2 and all(x.lstrip("-").isdigit() for x in pos):
            p = QPoint(int(pos[0]), int(pos[1]))
            if QApplication.screenAt(p + QPoint(20, 20)) is not None:   # nur, wenn der Bildschirm noch da ist
                self.mini.move(p)
        else:
            r = (self.screen() or QApplication.primaryScreen()).availableGeometry()
            self.mini.move(r.right() - self.mini.width() - 30, r.top() + 60)
        self.mini.aktualisieren()
        self.mini.show()
        self.mini.raise_()
        self.mini.activateWindow()
        self.hide()

    def mini_aus(self):
        if getattr(self, "mini", None) is not None:
            self.mini.hide()
        self.show()
        self.raise_()
        self.activateWindow()

    def farbmodus(self, name, speichern=True):
        if speichern:
            self.e["farbmodus"] = name
        QApplication.instance().setStyleSheet(farbmodi.stylesheet(name, int(self.e.get('schriftgroesse') or 13)))
        for a in getattr(self, "_farb_aktionen", []):
            a.setChecked(a.data() == name)
        if speichern:
            speichere_einstellungen(self.e)
        self._farbe_jetzt = name
        self._markiere_sprecher(self.sprecher)
        if hasattr(self, "rxtx"):
            if getattr(self, "_rxtx_modus", "ruhe") in ("ruhe", "warte"):
                self._rxtx(getattr(self, "_rxtx_modus", "ruhe"))

    def _ton_starten(self, leise=False):
        try:
            self.ton = Ton(lambda art, wert: self.bruecke.ereignis.emit("pegel_" + art, wert),
                           self.e.get("eingabe_geraet"), self.e.get("ausgabe_geraet"),
                           float(self.e.get("lautstaerke", "1") or 1))
            self.ton.verstaerkung = mikro_faktor(self.e)
        except Exception as fehler:
            self.ton = None
            if not leise:
                self.chat_hinweis(f"Ton nicht verfügbar: {fehler} Der Client versucht es alle paar Sekunden weiter.")

    def _ton_wache(self):
        """Fehlt der Ton (Gerät beim Start nicht bereit, abgezogen, von Windows gewechselt),
        im laufenden Betrieb weiter versuchen und die Sprechtaste ohne Neustart freigeben."""
        if self.ton is not None or QApplication.activeModalWidget() is not None:
            return
        if self.gateway is None:                   # Gateway hält eigene Tonströme offen
            import ton_ausgabe
            ton_ausgabe.neu_einlesen()
        self._ton_starten(leise=True)
        if self.ton is None:
            return
        if self.gateway:
            self.ton.mithoerer = self.gateway.netz_ton
        verbunden = bool(self.client and self.client.lauf)
        self.sprechtaste.setEnabled(verbunden and self.status.currentIndex() == 0)
        self.chat_hinweis("Ton wieder verfügbar.")

    # ---------- Gateway-Betrieb
    def _gateway_an(self):
        return self.e.get("gateway") == "1"

    def _anmeldeart(self):
        """Band/Kanal und Art, wie der Server und die anderen Teilnehmer sie sehen."""
        if self._gateway_an():
            return {"band": self.e.get("gw_band", "").strip() or "Gateway", "client_typ": "1"}
        return {"band": "PC Only", "client_typ": "0"}

    def _gateway_starten(self):
        self._gateway_stoppen()
        self.gw_anzeige.setVisible(self._gateway_an())
        if self.ton:
            self.ton.mithoerer = None
        if not self._gateway_an():
            return
        self._gw_zeigen((False, False, False))
        self.gateway = gateway.Gateway(self.e, self.bruecke.ereignis.emit, self.toene, lambda: self.client,
                                       lambda: bool(self.ton and self.ton.senden_aktiv))
        self.gateway.setze_status(self.status.currentIndex())
        if self.ton:
            self.ton.mithoerer = self.gateway.netz_ton
        self.gateway.start()

    def _gateway_stoppen(self):
        if self.gateway is not None:
            self.gateway.stopp()
            self.gateway = None

    def _gleiche_soundkarte(self):
        """PC-Lautsprecher und Funk am selben Ausgang: dann keine PC-Töne, sie gingen ungewollt auf Funk."""
        return self._gateway_an() and (self.e.get("gw_ausgabe") or "") == (self.e.get("ausgabe_geraet") or "")

    def _gw_zeigen(self, z):
        cos, ptt, bereit = z
        if not bereit:
            text, farbe = "GATEWAY  ·  nicht bereit", "#c08a1a"
        elif ptt:
            text, farbe = "GATEWAY  ·  sendet auf Funk", "#ef4444"
        elif cos:
            text, farbe = "GATEWAY  ·  empfängt vom Funk", "#22c55e"
        else:
            text, farbe = "GATEWAY  ·  bereit", None
        self.gw_anzeige.setText(text)
        self.gw_anzeige.setStyleSheet(f"color:{farbe};font-weight:bold" if farbe else "font-weight:bold")

    # ---------- Tastatur: Leertaste als Sprechtaste (ausser beim Chat-Schreiben)
    def eventFilter(self, obj, ev):
        typ = ev.type()
        if typ in (QEvent.KeyPress, QEvent.KeyRelease) and \
                int(ev.key()) == int(self.e.get("sprechtaste_code") or int(Qt.Key_Space)):
            fokus = QApplication.focusWidget()
            im_dialog = QApplication.activeModalWidget() is not None
            tippt = isinstance(fokus, (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)) or \
                (isinstance(fokus, QComboBox) and fokus.isEditable())
            mini = getattr(self, "mini", None)
            aktiv = self.isActiveWindow() or (mini is not None and mini.isActiveWindow())
            if self._taste_global is not None and not im_dialog and aktiv:
                return True               # die Abfrage im Hintergrund erledigt das schon
            if not tippt and not im_dialog and aktiv:
                if not ev.isAutoRepeat():
                    if typ == QEvent.KeyPress:
                        self._taste_gedrueckt()
                    else:
                        self._taste_losgelassen()
                return True               # Leertaste nicht an Knoepfe/Felder weitergeben
        return super().eventFilter(obj, ev)

    # ---------- Verbinden
    def verbinden_umschalten(self):
        if self.client and self.client.lauf:
            self.trennen()
        else:
            self.verbinden()

    def _passwort_holen(self):
        if not self.e.get("passwort"):
            self.einstellungen(nur_passwort_hinweis=True)
        return (self.e.get("passwort") or "").upper()

    def _abmeldung_laeuft(self):
        """True, solange die alte Verbindung noch nicht sauber zu ist oder die Mindestpause läuft."""
        alt = self.client
        if alt and alt.lauf:
            return False
        if alt and not alt.abgemeldet.is_set():
            return True
        return time.time() - getattr(self, "_getrennt_um", 0) < WECHSEL_PAUSE

    def _wechsel_sperren(self, gesperrt):
        """Während der Zwangspause: Verbinden, Server/Raum, Serverliste, Konto, Speichertasten sperren."""
        self._wechsel_wartet = gesperrt
        for w in (self.verbinden_knopf, self.server, self.raum, self.serverbaum, self.konto):
            w.setEnabled(not gesperrt)
        for b in self.speicher_tasten:
            b.setEnabled(not gesperrt and not (self.ton and self.ton.senden_aktiv))

    def _warte_und_verbinde(self):
        if self._abmeldung_laeuft():
            QTimer.singleShot(200, self._warte_und_verbinde)
            return
        raum = self._wartendes_ziel
        self._wartendes_ziel = None
        self._wechsel_sperren(False)
        self.verbinden(raum or None)

    def verbinden(self, raum=None):
        if self._abmeldung_laeuft():
            # Alte Anmeldung ist noch nicht weg: erst warten, sonst meldet der Server doppelt an.
            # Kommen in der Zeit weitere Wünsche, gilt nur der letzte.
            schon_wartend = getattr(self, "_wechsel_wartet", False)
            self._wartendes_ziel = raum or ""
            self.statusBar().showMessage("Melde ab, bitte kurz warten …")
            if not schon_wartend:
                self._wechsel_sperren(True)
                QTimer.singleShot(200, self._warte_und_verbinde)
            return
        if not self.e["email"] or not self.e["rufzeichen"]:
            self.einstellungen()
            if not self.e["email"] or not self.e["rufzeichen"]:
                return
        passwort = self._passwort_holen()
        if not passwort:
            return
        text = self.server.currentText().strip()
        host, _, port = text.partition(":")
        port = port or "10024"
        raum = raum or self.raum.currentText().strip() or "Test"
        self.e.update(server=host, port=port, raum=raum)
        self.statusBar().showMessage(f"Verbinde mit {host}:{port}, Raum {raum} …")
        QApplication.processEvents()
        self.client = FrnClient(self._vom_netz,
                                logdatei=os.path.join(DATEN, "frn_mitschnitt.log"))
        try:
            self.client.verbinden(host, int(port), dict(self.e, raum=raum, **self._anmeldeart(),
                                                                beschreibung=gesendete_beschreibung(self.e.get("beschreibung"))), passwort)
        except AnmeldeFehler as fehler:
            self._getrennt_um = time.time()
            if self._gateway_an() and self._gw_versuche:      # unbeaufsichtigt: kein Fenster, weiter versuchen
                self._gw_spaeter(f"Anmeldung abgelehnt: {fehler}", 300)
                return
            if not self._gateway_an() and host.lower() == STARTSERVER and raum.lower() != AUSWEICHRAUM.lower() \
                    and getattr(fehler, "code", "") in ("WRONG", "NOK"):
                if self._in_ausweichraum(host, port, passwort, fehler):
                    return
            self.statusBar().showMessage("Anmeldung abgelehnt")
            self.toene.spiele("fehler")
            QMessageBox.warning(self, PROGRAMMNAME, f"Anmeldung nicht möglich:\n{fehler}")
            return
        except (OSError, TimeoutError, ConnectionError, ValueError) as fehler:
            self.client.trennen()                # halb offene Verbindung sauber schließen
            self._getrennt_um = time.time()
            self.statusBar().showMessage("Keine Verbindung")
            if self._gateway_an() and self._gw_versuche:
                self._gw_spaeter(f"Keine Verbindung zu {host}:{port}: {fehler}", min(60, 10 * self._gw_versuche))
                return
            self.toene.spiele("keine_verbindung")
            QMessageBox.warning(self, PROGRAMMNAME, f"Keine Verbindung zu {host}:{port}:\n{fehler}")
            return
        self._nach_anmeldung(host, port, raum)

    def _in_ausweichraum(self, host, port, passwort, fehler):
        """Anmeldung abgelehnt: einmal im Raum Zelle versuchen (gemerkter Raum bleibt der alte)."""
        self.statusBar().showMessage(f"Anmeldung abgelehnt, versuche Raum {AUSWEICHRAUM} …")
        QApplication.processEvents()
        self.client = FrnClient(self._vom_netz, logdatei=os.path.join(DATEN, "frn_mitschnitt.log"))
        try:
            self.client.verbinden(host, int(port), dict(self.e, raum=AUSWEICHRAUM, **self._anmeldeart(),
                                                        beschreibung=gesendete_beschreibung(self.e.get("beschreibung"))),
                                  passwort)
        except (AnmeldeFehler, OSError, TimeoutError, ConnectionError, ValueError):
            try:
                self.client.trennen()
            except Exception:
                pass
            self._getrennt_um = time.time()
            return False
        gemerkt = self.e.get("raum")
        self._nach_anmeldung(host, port, AUSWEICHRAUM, merken=False)
        self.e["raum"] = gemerkt
        self.chat_hinweis(f"Anmeldung abgelehnt: {fehler} Du bist jetzt im Raum {AUSWEICHRAUM}. "
                          "Bitte die Zugangsdaten in den Einstellungen prüfen.")
        return True

    def _nach_anmeldung(self, host, port, raum, merken=True):
        if merken:
            self._merke(host, port, raum)
        self._letzte_info = None                 # Info-Nachricht nach jedem Verbinden zeigen
        self._absichtlich_getrennt = False
        self._erste_liste = True
        self._gw_versuche = 0
        if self.gateway:
            self.gateway.spiele("verbunden")
        self.toene.spiele("verbunden")
        self.verbinden_knopf.setText("Trennen")
        self._ton_wache()                        # Ton beim Start nicht bekommen: jetzt gleich noch einmal
        self.sprechtaste.setEnabled(self.ton is not None and self.status.currentIndex() == 0)
        self.status.setEnabled(True)
        self.statusBar().showMessage(f"Verbunden mit {host}:{port}, Raum {self.client.raum}")
        if self.status.currentIndex() != 0:     # QRL/QRT bleibt auch nach Raumwechsel
            self._status_geaendert(self.status.currentIndex())
        self.setWindowTitle(f"{PROGRAMMNAME} – {self.client.raum} @ {host}")
        self.chat_hinweis(f"Verbunden, Raum {self.client.raum}")
        zugang = {"OWNER": "Serverbesitzer", "NETOWNER": "Raumbesitzer", "ADMIN": "Admin"}.get(
            getattr(self.client, "zugang", ""))
        if zugang:
            self.chat_hinweis(f"Deine Rechte hier: {zugang} (Rechtsklick auf Teilnehmer für Verwaltung)")
        self._ort = f"{host}:{port}, {self.client.raum}"
        rolle = {"Serverbesitzer": "als Serverbesitzer", "Raumbesitzer": "als Raumbesitzer",
                 "Admin": "als Admin"}.get(zugang, "")
        self._ereignis_merken(f"verbunden {rolle} mit {host}:{port}/{self.client.raum}".replace("  ", " "),
                              "Zugang")
        self._rxtx("ruhe")

    def trennen(self, absichtlich=True, leise=False):
        if absichtlich and not leise and self.client and self.client.lauf:
            self.toene.spiele("getrennt")
        self._absichtlich_getrennt = absichtlich
        if absichtlich:
            self._gw_versuche = 0
        if self.gateway and self.client and (self.client.lauf or not absichtlich):
            self.gateway.spiele("getrennt")
        if self.client and self._ort and (self.client.lauf or not absichtlich):
            if not absichtlich:
                self._ereignis_merken("Verbindung verloren", "Verbindung")
            self._ereignis_merken(f"getrennt von {self._ort.replace(', ', '/')}", "Zugang")
        self._vorige_listen = {}
        if self.ton:
            self.ton.senden_aus()
        if self.client:
            if self.client.lauf or not self.client.abgemeldet.is_set():
                self._getrennt_um = time.time()
            self.client.trennen()
        self.verbinden_knopf.setText("Verbinden")
        self.sprechtaste.setEnabled(False)
        self.status.setEnabled(False)
        self.teilnehmer.clear()
        self._vorige_teilnehmer = None
        for baum in self.admin_listen.values():
            self.reiter_oben.removeTab(self.reiter_oben.indexOf(baum))
            baum.deleteLater()
        self.admin_listen = {}
        self.statusBar().showMessage("Nicht verbunden")
        self.setWindowTitle(PROGRAMMNAME)
        self.sprecher = None
        self.letzter_sprecher = None
        pegel_setzen(self.netz_pegel, -50)
        self._rxtx("ruhe")

    def _neu_verbinden(self):
        if not self._absichtlich_getrennt and not (self.client and self.client.lauf):
            if self._gateway_an():
                if QApplication.activeModalWidget() is not None:    # z. B. Einstellungen offen
                    QTimer.singleShot(5000, self._neu_verbinden)
                    return
                self._gw_versuche += 1
            self.verbinden()

    def _gw_dtmf(self, code, server, raum):
        """Raumwechsel, den jemand am Funkgerät per DTMF ausgelöst hat."""
        if not self.gateway or QApplication.activeModalWidget() is not None:
            return
        server = server or self.server.currentText().strip()
        adr, jetzt_raum = self._verbunden_mit()
        self._ereignis_merken(f"DTMF {code}: {server}/{raum}", "Gateway")
        if adr and adr.lower() == server.lower() and raum == jetzt_raum:
            return
        self._gw_versuche = 1                    # niemand am PC: bei Fehlern kein Fenster, weiter versuchen
        self.server.setCurrentText(server)
        self.raum_wechseln(raum)
        if getattr(self, "_wechsel_wartet", False):
            self._gw_versuche = 1                # das Trennen hat den Zähler zurückgesetzt

    def _gw_antwort(self, d):
        """Privatnachricht an das Gateway: eingestellten Text zurückschicken, je Absender alle 10 Minuten."""
        text = self.e.get("gw_antwort", "").strip()
        if not (text and self._gateway_an() and d.get("privat") and d.get("id") and self.client and self.client.lauf):
            return
        alt = self.__dict__.setdefault("_gw_beantwortet", {})
        if time.monotonic() - alt.get(d["id"], -1e9) < 600:
            return
        alt[d["id"]] = time.monotonic()
        try:
            self.client.chat(text, an_id=d["id"])
        except OSError:
            pass

    def _gw_spaeter(self, grund, sekunden):
        """Gateway-Betrieb: nicht aufgeben, wenn der Server gerade weg ist."""
        self._absichtlich_getrennt = False
        self.chat_hinweis(f"{grund} Neuer Versuch in {sekunden} Sekunden.")
        self._ereignis_merken(grund, "Verbindung")
        QTimer.singleShot(sekunden * 1000, self._neu_verbinden)

    def raum_wechseln(self, raum):
        if not raum:
            return
        self.raum.setCurrentText(raum)
        if self.client and self.client.lauf:
            self.trennen(leise=True)
        self.verbinden(raum)

    def _server_loeschen(self):
        weg = self.server.currentText().strip()
        liste = [x for x in self.e["letzte_server"].split(";") if x and x != weg]
        self.e["letzte_server"] = ";".join(liste)
        speichere_einstellungen(self.e)
        self.server.clear()
        self.server.addItems(liste)
        self.server.setCurrentText(liste[0] if liste else "")

    def _raeume_von(self, adr):
        """Räume eines Servers: aus der Systemmanager-Liste, sonst zuletzt gemerkt."""
        h, _, p = adr.strip().lower().partition(":")
        p = p or "10024"
        for srv in getattr(self, "_sm_liste", None) or []:
            if srv["host"].lower() == h and str(srv["port"]) == p:
                return [r["name"] for r in srv["raeume"]]
        return [r for r in self.e.get(f"raeume@{h}:{p}", "").split(";") if r]

    def _verbunden_mit(self):
        if self.client and self.client.lauf:
            return f"{self.e.get('server')}:{self.e.get('port')}", self.e.get("raum")
        return None, None

    def _raum_ausgewaehlt(self, _index=None):
        adr, raum = self._verbunden_mit()
        neu = self.raum.currentText().strip()
        if adr and neu and (neu != raum or self.server.currentText().strip() != adr):
            self.raum_wechseln(neu)

    def _server_ausgewaehlt(self, _index=None):
        adr, _raum = self._verbunden_mit()
        neu = self.server.currentText().strip()
        if adr and neu and neu != adr:
            self.raum_wechseln(self.raum.currentText().strip() or "Test")

    def _server_gewaehlt(self, adr):
        adr = adr.strip()
        if not adr or (self.client and self.client.lauf
                       and adr == f"{self.e.get('server')}:{self.e.get('port')}"):
            return
        raeume = self._raeume_von(adr)
        h, _, p = adr.lower().partition(":")
        zuletzt = self.e.get(f"raum@{h}:{p or '10024'}", "")
        if zuletzt in raeume:
            raum = zuletzt
        elif "Test" in raeume:
            raum = "Test"
        else:
            raum = raeume[0] if raeume else ""
        self.raum.blockSignals(True)
        self.raum.clear()
        self.raum.addItems(raeume)
        self.raum.setCurrentText(raum)
        self.raum.blockSignals(False)

    def _merke(self, host, port, raum):
        eintrag = f"{host}:{port}"
        self.e[f"raum@{host.lower()}:{port}"] = raum
        server = [eintrag] + [s for s in self.e["letzte_server"].split(";") if s and s != eintrag]
        self.e["letzte_server"] = ";".join(server[:10])
        speichere_einstellungen(self.e)
        self.server.blockSignals(True)
        self.server.clear()
        self.server.addItems(server[:10])
        self.server.setCurrentText(eintrag)
        self.server.blockSignals(False)

    # ---------- Ereignisse vom Netz (laufen hier im Oberflaechen-Faden)
    def _ereignis(self, art, d):
        if art == "ext_taste":
            self._externe_taste(*d)
            return
        if art == "teilnehmer":
            self._zeige_teilnehmer(d)
            if self._erste_liste:
                self._erste_liste = False
                if len(d) <= 1:
                    self.toene.spiele("leerer_raum")
        elif art == "raeume":
            self._baum_fuellen(d)
            aktuell = self.raum.currentText()
            self.raum.blockSignals(True)
            self.raum.clear()
            self.raum.addItems(d)
            self.raum.setCurrentText(aktuell)
            self.raum.blockSignals(False)
            self.e["letzte_raeume"] = ";".join(d)
            self.e[f"raeume@{self.e.get('server', '').lower()}:{self.e.get('port')}"] = ";".join(d)
            speichere_einstellungen(self.e)
        elif art == "serverliste":
            self._sm_laeuft = False
            self._sm_liste = d
            self._sm_fehler = None
            self._baum_zeichnen()
            self.serverbaum.setToolTip(f"Serverliste vom {time.strftime('%H:%M:%S')}. "
                                       "Doppelklick auf einen Raum wechselt dorthin.")
        elif art == "serverliste_fehler":
            self._sm_laeuft = False
            self._sm_fehler = d
            self.serverbaum.setToolTip(f"Serverliste nicht abrufbar: {d}")
            self._baum_zeichnen()
            QTimer.singleShot(10000, self._serverliste_holen)   # bald neu versuchen
        elif art == "liste":
            self._zeige_admin_liste(d)
        elif art == "chat":
            self._zeige_chat(d)
            if d.get("id") != (self.client.eigene_id if self.client else None):
                self.toene.spiele("chat")
                self._gw_antwort(d)
                if not self.chat.isVisible():     # Nachricht eines Teilnehmers: Chat klappt auf
                    self._chat_umschalten(True)   # (ohne Fokus zu nehmen, Sprechtaste bleibt frei)
        elif art == "spricht":
            wer = (d["wer"] or {}).get("ON", f"Teilnehmer {d['nr']}")
            ort = (d["wer"] or {}).get("CT", "")
            if self.sprecher is None:
                self.sprecher = wer
                self.spricht_anzeige.setText("")
                self._rxtx("rx", f"{wer};  {ort}" if ort else wer)
                self._markiere_sprecher(wer)
            self.letztes_paket = time.time()             # Ton selbst spielt _vom_netz ab
        elif art == "getrennt":
            self.chat_hinweis(f"Verbindung getrennt: {d}")
            war_gewollt = self._absichtlich_getrennt
            self.trennen(absichtlich=False)
            if not war_gewollt:
                self.toene.spiele("keine_verbindung")
                if self.e.get("neu_verbinden", "1") == "1":
                    self.chat_hinweis("Verbinde in 5 Sekunden neu …")
                    QTimer.singleShot(5000, self._neu_verbinden)
        elif art == "gw_zustand":
            if self.gateway:
                self._gw_zeigen(d)
        elif art == "gw_pegel":
            if self.gateway and not (self.ton and self.ton.senden_aktiv):
                pegel_setzen(self.pegel, d)      # im Gateway-Betrieb zeigt „Mic“ den Ton vom Funkgerät
        elif art == "gw_tx":
            if d:
                self._rxtx("tx", "vom Funk ins Netz")
            elif self._rxtx_modus == "tx":
                self._rxtx("ruhe")
            self._markiere_sprecher(self.sprecher)
        elif art == "gw_info":
            self._ereignis_merken(d, "Gateway")
        elif art == "gw_dtmf":
            self._gw_dtmf(*d)
        elif art == "gw_fehler":
            self._ereignis_merken(d, "Gateway")
            self.chat_hinweis(d)
        elif art == "pegel_mikro":
            pegel_setzen(self.pegel, d)
            mini = getattr(self, "mini", None)
            if mini is not None and mini.isVisible() and not self._netz_zeit:
                if mini.pegel.format() != "Mic %v dB":
                    mini.pegel.setFormat("Mic %v dB")
                pegel_setzen(mini.pegel, d)
        elif art == "update":
            self._update_ergebnis(*d)
        elif art == "update_stand":
            da, gesamt = d
            if gesamt:
                self._update_dlg.setValue(int(da * 100 / gesamt))
        elif art == "update_geladen":
            self._update_geladen(*d)
        elif art == "pegel_netz":
            pegel_setzen(self.netz_pegel, d)
            self._netz_zeit = time.time()
            mini = getattr(self, "mini", None)
            if mini is not None and mini.isVisible():     # Mini hat nur einen Balken: bei Empfang "Net"
                if mini.pegel.format() != "Net %v dB":
                    mini.pegel.setFormat("Net %v dB")
                pegel_setzen(mini.pegel, d)
        elif art == "pegel_senden":
            self.toene.spiele("quittung")
            self._tx_start = time.time()
            self._tx_rest = None
            self._tx_gewarnt = False
            self._rxtx("tx", f"du sendest  ·  noch {SENDEZEIT_MAX // 60}:{SENDEZEIT_MAX % 60:02d}")
            self._sprechtaste_farbe(True)
            self._markiere_sprecher(None)
        elif art == "senden_fertig":
            ergebnis, pakete = d
            begrenzt = getattr(self.ton, "begrenzt", 0) if self.ton else 0
            if begrenzt > 400:
                self._ereignis_merken(f"Mikro war beim Senden zu laut ({begrenzt} Spitzen begrenzt). "
                                      "Mikro-Verstärkung etwas zurücknehmen.", "Ton")
            self._tx_start = None
            self.sprechtaste.setText("SPRECHEN")
            self._sprechtaste_farbe(False)
            pegel_setzen(self.pegel, -50)
            if getattr(self, "mini", None) is not None:
                pegel_setzen(self.mini.pegel, -50)
            self._rxtx("ruhe")
            self._markiere_sprecher(None)
            if ergebnis == "keine_erlaubnis":
                self.toene.spiele("abgelehnt")
                self.chat_hinweis("Keine Sendeerlaubnis (spricht gerade jemand?)")
            elif ergebnis.startswith("fehler:"):
                self.chat_hinweis("Senden abgebrochen: " + ergebnis[7:])

    def _uhr_takt(self):
        jetzt = time.localtime()
        tage = {"de": ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"),
                "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
                "es": ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")}.get(sprachen.SPRACHE)
        datum = "%Y-%m-%d" if sprachen.SPRACHE == "en" else "%d.%m.%Y" if sprachen.SPRACHE == "de" else "%d/%m/%Y"
        text = f"{tage[jetzt.tm_wday]} " + time.strftime(datum + "  %H:%M:%S", jetzt)
        if text != self._uhr_text:
            self._uhr_text = text
            self.uhr_anzeige.setText(text)
        sende = bool(self.ton and self.ton.senden_aktiv)
        # waehrend man selbst sendet keine Ansage: wird nach dem Durchgang nachgeholt (bis hh:03:59, ein Durchgang dauert max. 3 Min)
        if jetzt.tm_min <= 3 and self._angesagt != jetzt.tm_hour and not sende:
            self._angesagt = jetzt.tm_hour
            if self.e.get("stundenansage", "1") == "1":
                pfad = ansage_datei(jetzt.tm_hour, self.e.get("ansage_ordner_" + sprachen.SPRACHE, ""))
                if pfad:
                    self.toene.spiele_datei(pfad)
                    if self.gateway and self.e.get("gw_stundenansage") == "1":
                        self.gateway.spiele_datei(pfad)
                    self._ereignis_merken(f"Stundenansage {jetzt.tm_hour} Uhr", "Info")

    def _vom_netz(self, art, d):
        """Laeuft im Netz-Faden. Ton sofort dekodieren und abspielen, damit eine beschaeftigte
        Oberflaeche (z.B. Serverliste neu aufbauen) keine Luecken im Ton macht."""
        if art == "spricht":
            ton, gw = self.ton, self.gateway
            if gw and self._hoeren:
                try:
                    pcm = gw.netz_paket(d["gsm"], d["nr"])
                    if pcm and (self.e.get("gw_mithoeren") != "1" or self._gleiche_soundkarte()):
                        ton = None
                        from ton_ausgabe import pegel_db
                        self.bruecke.ereignis.emit("pegel_netz", pegel_db(pcm))
                except Exception as f:
                    self.bruecke.ereignis.emit("gw_info", f"Ton aus dem Netz fehlerhaft: {f}")
            if ton and self._hoeren:
                jetzt = time.time()
                if jetzt - self._letztes_tonpaket > 1.5:
                    ton.neuer_durchgang()
                self._letztes_tonpaket = jetzt
                try:
                    ton.empfange(d["gsm"])
                except Exception:
                    pass
        self.bruecke.ereignis.emit(art, d)

    # ---------- Speichertasten
    def _speicher_beschriften(self):
        for n, b in enumerate(self.speicher_tasten, start=1):
            adr = self.e.get(f"speicher.{n}.server", "")
            raum = self.e.get(f"speicher.{n}.raum", "")
            if adr:
                name = self.e.get(f"speicher.{n}.name") or kurzname(adr)
                b.setText(f"{name} · {raum}" if raum else name)
                b.setToolTip(f"Speicher {n}: {adr}, Raum {raum or '–'}\n"
                             f"Kurz drücken = verbinden, {SPEICHER_HALTEN} s halten = neu speichern")
            else:
                b.setText(f"Speicher {n}")
                b.setToolTip(f"Leer. {SPEICHER_HALTEN} Sekunden gedrückt halten = "
                             "aktuellen Server und Raum hier speichern")
            b.setProperty("belegt", "true" if adr else "false")
            b.style().unpolish(b)
            b.style().polish(b)
        self._speicher_aktiv = None
        self._speicher_aktiv_pruefen()

    def _speicher_aktiv_pruefen(self):
        """Die Taste, deren Server und Raum gerade verbunden ist, voll einfärben."""
        ort = self._ort.lower() if (self.client and self.client.lauf) else ""
        if ort == self._speicher_aktiv:
            return
        self._speicher_aktiv = ort
        for n, b in enumerate(self.speicher_tasten, start=1):
            adr = self.e.get(f"speicher.{n}.server", "").strip().lower()
            raum = self.e.get(f"speicher.{n}.raum", "").strip().lower()
            aktiv = bool(ort and adr and f"{adr}, {raum}" == ort)
            if (b.property("aktiv") == "true") != aktiv:
                b.setProperty("aktiv", "true" if aktiv else "false")
                b.style().unpolish(b)
                b.style().polish(b)

    def _speicher_gedrueckt(self, n):
        self._speicher_halten = (n, time.time())

    def _speicher_halten_takt(self):
        if not self._speicher_halten:
            return
        n, start = self._speicher_halten
        rest = SPEICHER_HALTEN - (time.time() - start)
        b = self.speicher_tasten[n - 1]
        if rest > 0:
            if time.time() - start > 1:              # erst nach 1 s anzeigen, sonst flackert ein kurzer Druck
                b.setText(f"Speichern in {int(rest) + 1} s …")
            return
        self._speicher_halten = None
        adr = self.server.currentText().strip()
        raum = self.raum.currentText().strip()
        if not adr:
            self.chat_hinweis("Kein Server ausgewählt, nichts gespeichert.")
            self._speicher_beschriften()
            return
        if ":" not in adr:
            adr += ":10024"
        self.e[f"speicher.{n}.server"] = adr
        self.e[f"speicher.{n}.raum"] = raum
        self.e[f"speicher.{n}.name"] = kurzname(adr)
        speichere_einstellungen(self.e)
        self.toene.spiele("quittung", erzwingen=True)
        self._speicher_beschriften()
        self._speicher_fertig = n                      # das Loslassen danach nicht als Klick werten
        self.chat_hinweis(f"Speicher {n}: {kurzname(adr)}, Raum {raum} gespeichert.")

    def _speicher_losgelassen(self, n):
        if getattr(self, "_speicher_fertig", None) == n:
            self._speicher_fertig = None
            return
        if not self._speicher_halten:
            return
        self._speicher_halten = None
        self._speicher_beschriften()
        self._speicher_waehlen(n)

    def _speicher_waehlen(self, n):
        """Mit Server und Raum aus Speicherplatz n verbinden (Taste oder Mini-Ansicht)."""
        adr = self.e.get(f"speicher.{n}.server", "")
        raum = self.e.get(f"speicher.{n}.raum", "") or "Test"
        if not adr:
            self.chat_hinweis(f"Speicher {n} ist leer. {SPEICHER_HALTEN} Sekunden gedrückt halten, "
                              "um den aktuellen Server und Raum zu speichern.")
            return
        if self.ton and self.ton.senden_aktiv:
            return
        self.server.setCurrentText(adr)                # fuellt auch die Raumliste
        self.raum_wechseln(raum)

    def _sendezeit_takt(self):
        """Zaehler fuer die Sendezeit: 3:00 herunter, Warnton bei 10 s, bei 0 automatisch aufhoeren."""
        if not getattr(self, "_tx_start", None):
            return
        rest = max(0, int(SENDEZEIT_MAX - (time.time() - self._tx_start) + 0.999))
        if rest == self._tx_rest:
            return
        self._tx_rest = rest
        zeit = f"{rest // 60}:{rest % 60:02d}"
        self.sprechtaste.setText(f"SENDEN  {zeit}")
        self._rxtx("tx_ende" if rest <= 15 else "tx", f"du sendest  ·  noch {zeit}")
        if rest <= 10 and not self._tx_gewarnt:
            self._tx_gewarnt = True
            self.toene.spiele("sendezeit")
        if rest == 0 and self.ton and self.ton.senden_aktiv:
            self.ton.senden_aus()
            self.chat_hinweis("Sendezeit von 3 Minuten erreicht, Durchgang automatisch beendet.")
            self._ereignis_merken("Sendezeit von 3 Minuten erreicht, Durchgang beendet.", "Info")

    def _takt(self):
        self._hoeren = self.status.currentIndex() != 2      # QRT: nichts hören
        self._speicher_halten_takt()
        self._speicher_aktiv_pruefen()
        sende = bool(self.ton and self.ton.senden_aktiv)
        if self.menuBar().isEnabled() == sende:           # beim Senden: Menüs und Speichertasten gesperrt
            self.menuBar().setEnabled(not sende)
            for b in self.speicher_tasten:
                b.setEnabled(not sende and not getattr(self, "_wechsel_wartet", False))
        frei = not (self.client and self.client.lauf)        # Einstellungen nur, wenn nicht verbunden
        if self.zahnrad.isEnabled() != frei:
            self.zahnrad.setEnabled(frei)
            self._einst_aktion.setEnabled(frei)
            self.zahnrad.setToolTip("" if frei else "Gesperrt, solange du verbunden bist. Erst trennen.")
        self._uhr_takt()
        self._sendezeit_takt()
        if self._netz_zeit and time.time() - self._netz_zeit > 0.6:   # kein Ton mehr aus dem Netz
            self._netz_zeit = 0.0
            pegel_setzen(self.netz_pegel, -50)
            if getattr(self, "mini", None) is not None:   # Mini-Balken zurück auf Mikrofon
                self.mini.pegel.setFormat("Mic %v dB")
                pegel_setzen(self.mini.pegel, -50)
        if self.sprecher and time.time() - self.letztes_paket > 1.5:
            if self.ton:
                a = self.ton.ausgabe
                if a.aussetzer or a.geraet_aussetzer:
                    self._ereignis_merken(
                        f"Ton von [{self.sprecher}]: {a.aussetzer} Lücken (Internet), "
                        f"{a.geraet_aussetzer} Aussetzer der Tonausgabe (Rechner)", "Ton")
            self.letzter_sprecher = (self.sprecher, time.strftime("%H:%M"))
            self.sprecher = None
            if self.status.currentIndex() != 2:
                self.toene.spiele("roger")
            self._markiere_sprecher(None)
            if self._rxtx_modus == "rx":
                self._rxtx("ruhe")

    def _ereignis_merken(self, text, typ="Info"):
        it = QTreeWidgetItem([self._ort, time.strftime("%d.%m.%Y %H:%M:%S"), typ, text])
        self.ereignisse.addTopLevelItem(it)
        while self.ereignisse.topLevelItemCount() > 3000:
            self.ereignisse.takeTopLevelItem(0)
        self.ereignisse.scrollToItem(it)

    def _teilnehmer_vergleichen(self, liste):
        neu = {t.get("ID"): t for t in liste if t.get("ID")}
        alt = self._vorige_teilnehmer
        self._vorige_teilnehmer = neu
        if alt is None:
            return
        for i, t in neu.items():
            name = t.get("ON", "?")
            if i not in alt:
                self._ereignis_merken(f"Teilnehmer [{name}] hat sich verbunden.", "Verbindung")
                continue
            a = alt[i]
            if a.get("M") != t.get("M") and not self._selbst_ausgeloest(i):
                self._ereignis_merken(f"[{name}] wurde {'stummgeschaltet' if ist_stumm(t) else 'wieder freigeschaltet'}", "Admin")
            if basis_status(a) != basis_status(t):
                self._ereignis_merken(f"[{name}] Status jetzt {STATUS_TEXT.get(basis_status(t), basis_status(t))}", "Status")
            if nur_hoeren(a) != nur_hoeren(t):
                self._ereignis_merken(f"[{name}] darf {'nur noch hören' if nur_hoeren(t) else 'wieder sprechen'}", "Zugriff")
        for i, a in alt.items():
            if i not in neu:
                self._ereignis_merken(f"Teilnehmer [{a.get('ON', '?')}] hat sich getrennt.", "Verbindung")

    def _ist_admin(self):
        return bool(self.client and getattr(self.client, "zugang", "") in ("OWNER", "NETOWNER", "ADMIN"))

    def _ist_besitzer(self):
        return bool(self.client and getattr(self.client, "zugang", "") in ("OWNER", "NETOWNER"))

    ADMIN_REITER = {9: "Stummliste", 8: "Sperrliste", 6: "Adminliste", 7: "Zugangsliste", 10: "Zugangsmodus",
                    11: "Raum-Info"}

    LISTEN_EREIGNIS = {6: "Adminliste", 7: "Zugangsliste", 8: "Sperrliste", 9: "Stummliste",
                       10: "Zugangsmodus", 11: "Raum-Info"}

    def _selbst_ausgeloest(self, kennung):
        return time.time() - self._eigene_aktionen.get(kennung, 0) < 5

    def _liste_vergleichen(self, kb, zeilen):
        self._ereignis_merken(f"{self.LISTEN_EREIGNIS.get(kb, kb)} aktualisiert", "Admin")
        neu = {(z.get("ID") or z.get("EA") or str(z)): z for z in zeilen}
        alt = self._vorige_listen.get(kb)
        self._vorige_listen[kb] = neu
        if alt is None or kb not in (6, 8, 9):
            return
        wort = {6: ("Adminrechte gegeben", "Adminrechte entzogen"), 8: ("gesperrt", "entsperrt"),
                9: ("stummgeschaltet", "freigeschaltet")}[kb]
        typ = "Adminrechte" if kb == 6 else "Admin"
        for k, z in neu.items():
            if k not in alt and not self._selbst_ausgeloest(k):
                von = f"[{z['AI']}] hat " if z.get("AI") else ""
                self._ereignis_merken(f"{von}[{z.get('ON', k)}] {wort[0]}", typ)
        for k, z in alt.items():
            if k not in neu and not self._selbst_ausgeloest(k):
                self._ereignis_merken(f"[{z.get('ON', k)}] {wort[1]}", typ)

    # ---------- Zugriffsliste
    def _zugriff_seite(self):
        if 7 in self.admin_listen:
            return self.admin_listen[7]
        seite = QWidget()
        lay = QVBoxLayout(seite)
        self.zg_nur_liste = QCheckBox("Nur aufgeführte Teilnehmer dürfen in den Raum")
        self.zg_nur_sprechen = QCheckBox("Nur Teilnehmer mit Häkchen dürfen sprechen")
        for box, art in ((self.zg_nur_liste, "nur_liste"), (self.zg_nur_sprechen, "nur_sprechen")):
            box.toggled.connect(lambda an, a=art: self._zugriff_schalter(a, an))
            lay.addWidget(box)
        self.zg_baum = QTreeWidget()
        self.zg_baum.setRootIsDecorated(False)
        self.zg_baum.setHeaderLabels(["Darf sprechen", "E-Mail", "Rufzeichen, Name"])
        self.zg_baum.header().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.zg_baum.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.zg_baum.itemChanged.connect(self._zugriff_haekchen)
        self.zg_baum.setContextMenuPolicy(Qt.CustomContextMenu)
        self.zg_baum.customContextMenuRequested.connect(self._zugriff_menue)
        lay.addWidget(self.zg_baum, 1)
        knoepfe = QHBoxLayout()
        hinzu = QPushButton("Hinzufügen …")
        hinzu.clicked.connect(self._zugriff_hinzu)
        weg = QPushButton("Entfernen")
        weg.clicked.connect(self._zugriff_weg)
        knoepfe.addWidget(hinzu)
        knoepfe.addWidget(weg)
        knoepfe.addStretch(1)
        lay.addLayout(knoepfe)
        lay.addWidget(_titel("Info-Nachricht (Begrüßung im Raum)"))
        self.zg_info = QLineEdit()
        self.zg_info.setMaxLength(1000)
        self.zg_info.setPlaceholderText("Text, den Teilnehmer beim Betreten des Raums sehen")
        info_senden = QPushButton("Übernehmen")
        info_senden.clicked.connect(self._info_senden)
        zeile = QHBoxLayout()
        zeile.addWidget(self.zg_info, 1)
        zeile.addWidget(info_senden)
        lay.addLayout(zeile)
        self.admin_listen[7] = seite
        self.reiter_oben.addTab(seite, "Zugriffsliste")
        return seite

    def _zugriff_daten(self, kb, zeilen):
        seite = self._zugriff_seite()
        if kb == 10:
            werte = [z.strip() for z in zeilen] + ["0", "0"]
            for box, w in ((self.zg_nur_liste, werte[0]), (self.zg_nur_sprechen, werte[1])):
                box.blockSignals(True)
                box.setChecked(w == "1")
                box.blockSignals(False)
            return
        self.zg_baum.blockSignals(True)
        self.zg_baum.clear()
        for z in zeilen:
            f = felder(z) or {"EA": z}
            # Server schickt die E-Mail in <ID>; <AI> heisst "nur hoeren" (0 = darf sprechen)
            mail = f.get("ID") or f.get("EA", "")
            tx = "1" if f.get("AI", "1") == "0" else "0"
            it = QTreeWidgetItem(["", mail, f.get("ON", "")])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(0, Qt.Checked if tx == "1" else Qt.Unchecked)
            it.setToolTip(1, z)                 # Rohdaten zum Nachsehen
            self.zg_baum.addTopLevelItem(it)
        self.zg_baum.blockSignals(False)
        self.reiter_oben.setTabText(self.reiter_oben.indexOf(seite), f"Zugriffsliste ({len(zeilen)})")

    def _zugriff_senden(self, *args, schalter=False):
        if not (self.client and self.client.lauf):
            return False
        if not schalter and len(args) > 1 and not args[1]:
            self.chat_hinweis("Keine E-Mail-Adresse für diesen Eintrag, Befehl nicht gesendet.")
            return False
        try:
            if schalter:
                self.client.zugriff_schalter(*args)
            else:
                self.client.zugriff(*args, netz=self.client.raum)
        except OSError as fehler:
            self.chat_hinweis(f"Befehl nicht gesendet: {fehler}")
            return False
        return True

    def _zugriff_schalter(self, art, an):
        text = {"nur_liste": "Nur aufgeführte Teilnehmer dürfen in den Raum",
                "nur_sprechen": "Nur Teilnehmer mit Häkchen dürfen sprechen"}[art]
        if self._zugriff_senden(art, an, schalter=True):
            self._ereignis_merken(f"{text}: {'ein' if an else 'aus'}", "Zugriff")

    def _info_popup(self, text, sekunden=8):
        """Info-Nachricht als Hinweisfenster, das von selbst wieder verschwindet."""
        box = QMessageBox(QMessageBox.Information, f"Info – {self.client.raum if self.client else ''}",
                          text, QMessageBox.Ok, self)
        box.setWindowModality(Qt.NonModal)
        box.setAttribute(Qt.WA_DeleteOnClose)
        box.show()
        QTimer.singleShot(sekunden * 1000, box, box.close)   # Timer stirbt mit dem Fenster

    def _info_senden(self):
        text = self.zg_info.text().strip()
        if not (self.client and self.client.lauf):
            return
        try:
            self.client.info_nachricht(text)
        except OSError as fehler:
            self.chat_hinweis(f"Befehl nicht gesendet: {fehler}")
            return
        self._ereignis_merken(f"Info-Nachricht gesetzt: {text or '(leer)'}", "Admin")

    def _zugriff_hinzu(self):
        mail, ok = QInputDialog.getText(self, "Zugriffsliste", "E-Mail-Adresse des Teilnehmers:")
        mail = mail.strip()
        if ok and mail and self._zugriff_senden("hinzu", mail):
            self._ereignis_merken(f"[{mail}] zur Zugriffsliste hinzugefügt", "Zugriff")

    def _zugriff_weg(self):
        it = self.zg_baum.currentItem()
        if not it:
            return
        mail = it.text(1)
        if QMessageBox.question(self, PROGRAMMNAME, f"{mail} aus der Zugriffsliste entfernen?") != QMessageBox.Yes:
            return
        if self._zugriff_senden("weg", mail):
            self._ereignis_merken(f"[{mail}] aus der Zugriffsliste entfernt", "Zugriff")

    def _zugriff_haekchen(self, it, spalte):
        if spalte != 0:
            return
        an = it.checkState(0) == Qt.Checked
        if self._zugriff_senden("sprechen" if an else "nicht_sprechen", it.text(1)):
            self._ereignis_merken(f"[{it.text(1)}] darf {'jetzt' if an else 'nicht mehr'} sprechen", "Zugriff")

    def _zugriff_menue(self, pos):
        it = self.zg_baum.itemAt(pos)
        if not it:
            return
        menue = QMenu(self)
        weg = menue.addAction("Aus der Zugriffsliste entfernen")
        if menue.exec(self.zg_baum.viewport().mapToGlobal(pos)) == weg:
            self.zg_baum.setCurrentItem(it)
            self._zugriff_weg()

    def _zeige_admin_liste(self, d):
        kb = d.get("kennbyte")
        self._liste_vergleichen(kb, [felder(z) for z in d.get("zeilen", [])])
        if kb in (7, 10):
            self._zugriff_daten(kb, d.get("zeilen", []))
            return
        if kb == 11:                                # Info-Nachricht des Raums
            text = " ".join(z.strip() for z in d.get("zeilen", []) if z.strip())
            if self._ist_besitzer():
                self._zugriff_seite()
                self.zg_info.setText(text)
            if text and text != getattr(self, "_letzte_info", None):
                self.chat_hinweis(f"Info vom Raum: {text}")
                self._info_popup(text)
            self._letzte_info = text
            return
        baum = self.admin_listen.get(kb)
        if baum is None:
            baum = QTreeWidget()
            baum.setRootIsDecorated(False)
            baum.setContextMenuPolicy(Qt.CustomContextMenu)
            baum.customContextMenuRequested.connect(lambda pos, b=baum, k=kb: self._admin_liste_menue(b, k, pos))
            self.admin_listen[kb] = baum
            self.reiter_oben.addTab(baum, self.ADMIN_REITER.get(kb, d.get("art", str(kb))))
        zeilen = [felder(z) or {"Eintrag": z} for z in d.get("zeilen", [])]
        spalten = []
        for z in zeilen:
            for k in z:
                if k not in spalten:
                    spalten.append(k)
        namen = {"ON": "Rufzeichen, Name", "ID": "Kennung", "EA": "E-Mail", "AI": "Admin",
                 "CMNT": "Kommentar",
                 "AN": "Admin", "DT": "Zeitpunkt", "TS": "Zeitpunkt", "CT": "Ort", "NN": "Land",
                 "BC": "Band", "IP": "Adresse", "NI": "Netz", "CM": "Kommentar", "DS": "Beschreibung"}
        baum.clear()
        baum.setColumnCount(max(1, len(spalten)))
        baum.setHeaderLabels([namen.get(k, k) for k in spalten] or ["(leer)"])
        for z in zeilen:
            it = QTreeWidgetItem([z.get(k, "") for k in spalten])
            it.setData(0, Qt.UserRole, z.get("ID") or z.get("IP") or z.get("EA") or "")
            baum.addTopLevelItem(it)
        i = self.reiter_oben.indexOf(baum)
        self.reiter_oben.setTabText(i, f"{self.ADMIN_REITER.get(kb, d.get('art'))} ({len(zeilen)})")

    def _admin_liste_menue(self, baum, kb, pos):
        it = baum.itemAt(pos)
        if not it or not self.client or not self.client.lauf:
            return
        kennung = it.data(0, Qt.UserRole)
        aktion = {9: ("stumm_aus", "Stummschaltung aufheben"), 8: ("sperren_aus", "Sperre aufheben"),
                  6: ("admin_aus", "Adminrechte entziehen")}.get(kb)
        if not aktion or not kennung:
            return
        menue = QMenu(self)
        a = menue.addAction(aktion[1])
        if menue.exec(baum.viewport().mapToGlobal(pos)) == a:
            self._verwalten(aktion[0], kennung, it.text(0))

    def _verwalten(self, aktion, kennung, name):
        texte = {"stumm": "stummgeschaltet", "stumm_aus": "wieder freigeschaltet",
                 "sperren": "gesperrt", "sperren_aus": "entsperrt",
                 "admin": "zum Admin gemacht", "admin_aus": "als Admin entfernt"}
        kommentar = ""
        if aktion in ("stumm", "sperren"):
            wort = "stummschalten" if aktion == "stumm" else "sperren"
            kommentar, ok = QInputDialog.getText(
                self, PROGRAMMNAME, f"{name} {wort}.\nKommentar (freiwillig, z.B. Grund):")
            if not ok:
                return
        try:
            self.client.verwalten(aktion, kennung, kommentar)
        except OSError as fehler:
            self.chat_hinweis(f"Befehl nicht gesendet: {fehler}")
            return
        self._eigene_aktionen[kennung] = time.time()
        ich = self.e.get("rufzeichen", "ich")
        self._ereignis_merken(f"[{ich}] hat [{name}] {texte[aktion]}",
                              "Adminrechte" if aktion.startswith("admin") else "Admin")
        self.chat_hinweis(f"{name} {texte[aktion]} (Befehl gesendet)")

    def _zeige_teilnehmer(self, liste):
        self._teilnehmer_vergleichen(liste)
        self.teilnehmer.clear()
        auswahl = self.empfaenger.currentData()
        self.empfaenger.blockSignals(True)
        self.empfaenger.clear()
        self.empfaenger.addItem("an alle", "")
        for t in liste:
            ort = ", ".join(x for x in (t.get("CT"), t.get("NN")) if x)
            item = QTreeWidgetItem([t.get("ON", "?"), t.get("BC", ""),
                                    STATUS_TEXT.get(basis_status(t), basis_status(t))
                                    + (T(" · nur hören") if nur_hoeren(t) else ""), ort,
                                    t.get("DS", "")])
            item.setData(0, Qt.UserRole, t.get("ID", ""))
            item.setData(0, Qt.UserRole + 1, status_farbe(t))
            item.setData(0, Qt.UserRole + 2, teilnehmer_typ(t))
            item.setData(0, Qt.UserRole + 3, verbotszeichen(t))
            item.setData(0, Qt.UserRole + 4, ist_stumm(t))
            item.setIcon(0, symbol(teilnehmer_typ(t), status_farbe(t), verbotszeichen(t)))
            if ist_stumm(t):
                item.setToolTip(0, "von einem Admin stummgeschaltet")
            elif nur_hoeren(t):
                item.setToolTip(0, "darf laut Zugriffsliste nur hören")
            else:
                item.setToolTip(0, "\n".join(x for x in (t.get("ON"), t.get("BC"), ort, t.get("DS")) if x))
            if t.get("ID") == (self.client.eigene_id if self.client else None):
                f = item.font(0)
                f.setBold(True)
                item.setFont(0, f)
            elif basis_status(t) == "1":
                for s in range(5):
                    item.setForeground(s, QColor(farbmodi.farbe(self.e.get("farbmodus"), "gedimmt")))
            self.teilnehmer.addTopLevelItem(item)
            if t.get("ID") and t.get("ID") != (self.client.eigene_id if self.client else None):
                self.empfaenger.addItem(T(f"privat an {t.get('ON', '?')}"), t.get("ID"))
        i = self.empfaenger.findData(auswahl)
        self.empfaenger.setCurrentIndex(max(0, i))
        self.empfaenger.blockSignals(False)
        self._markiere_sprecher(self.sprecher)
        self.statusBar().showMessage(
            f"Verbunden, Raum {self.client.raum if self.client else ''}, {len(liste)} Teilnehmer")

    def _markiere_sprecher(self, wer):
        eigene = self.client.eigene_id if self.client else None
        ich_sende = bool(self.ton and self.ton.senden_aktiv) or bool(self.gateway and self.gateway.zustand == "senden")
        for i in range(self.teilnehmer.topLevelItemCount()):
            it = self.teilnehmer.topLevelItem(i)
            aktiv = (wer is not None and it.text(0) == wer) or \
                    (ich_sende and it.data(0, Qt.UserRole) == eigene)
            it.setIcon(0, symbol(it.data(0, Qt.UserRole + 2) or "pc",
                                 FARBE_SENDET if aktiv else (it.data(0, Qt.UserRole + 1) or FARBE_DA),
                                 bool(it.data(0, Qt.UserRole + 3))))
            it.setData(0, Qt.UserRole + 6, bool(aktiv))

    def _teilnehmer_menue(self, pos):
        it = self.teilnehmer.itemAt(pos)
        if not it:
            return
        tid = it.data(0, Qt.UserRole)
        menue = QMenu(self)
        privat = menue.addAction(f"Private Nachricht an {it.text(0)}")
        aktionen = {}
        eigen = tid == (self.client.eigene_id if self.client else None)
        if self._ist_admin() and tid and not eigen:
            menue.addSeparator()
            stumm = bool(it.data(0, Qt.UserRole + 4))
            aktionen[menue.addAction("Stummschaltung aufheben" if stumm else "Stummschalten")] = \
                "stumm_aus" if stumm else "stumm"
            aktionen[menue.addAction("Sperren (blockieren)")] = "sperren"
            if self._ist_besitzer():
                aktionen[menue.addAction("Adminrechte geben")] = "admin"
                aktionen[menue.addAction("Adminrechte entziehen")] = "admin_aus"
        gewaehlt = menue.exec(self.teilnehmer.viewport().mapToGlobal(pos))
        if gewaehlt in aktionen:
            self._verwalten(aktionen[gewaehlt], tid, it.text(0))
            return
        if gewaehlt == privat:
            i = self.empfaenger.findData(tid)
            if i >= 0:
                self.empfaenger.setCurrentIndex(i)
            self.eingabe.setFocus()

    # ---------- Chat
    def _zeige_chat(self, d):
        zeit = time.strftime("%H:%M")
        von = _html(d["von"])
        text = _html(d["text"]).replace("\n", "<br>")
        if d["privat"]:
            self.chat.append(f'<span style="color:#888">{zeit}</span> '
                             f'<b style="color:{self._chatfarbe("privat")}">[privat] {von}:</b> {text}')
        else:
            self.chat.append(f'<span style="color:#888">{zeit}</span> '
                             f'<b style="color:{self._chatfarbe("name")}">{von}:</b> {text}')
        self.chat.moveCursor(QTextCursor.End)

    def _chatfarbe(self, art):
        f = farbmodi.FARBMODI.get(self.e.get("farbmodus"), farbmodi.FARBMODI[farbmodi.STANDARD_MODUS])
        hg = f["hintergrund"].lstrip("#")
        hell = sum(int(hg[i:i + 2], 16) for i in (0, 2, 4)) > 3 * 150
        if art == "privat":
            return "#8a3fb8" if hell else "#c792ea"
        if art == "name":
            return farbmodi.farbe(self.e.get("farbmodus"), "akzent")
        return "#2457b3" if hell else "#8fb4ff"

    def chat_hinweis(self, text):
        self.chat.append(f'<i style="color:{self._chatfarbe("hinweis")}">{time.strftime("%H:%M")} {_html(T(text))}</i>')

    def chat_senden(self):
        text = self.eingabe.text().strip()
        if not text:
            return
        if not (self.client and self.client.lauf):
            self.chat_hinweis("Nicht verbunden.")
            return
        an = self.empfaenger.currentData() or ""
        self.client.chat(text, an_id=an)
        if an:
            self.chat.append(f'<span style="color:#888">{time.strftime("%H:%M")}</span> '
                             f'<b style="color:{self._chatfarbe("privat")}">[privat an '
                             f'{_html(self.empfaenger.currentText()[len(T("privat an ")):])}]</b> {_html(text)}')
        self.eingabe.clear()

    def _status_geaendert(self, index):
        """QRV = hören und senden, QRL = nur hören, QRT = weder hören noch senden."""
        self._qrt = index == 2
        self._hoeren = index != 2
        if self.gateway:
            self.gateway.setze_status(index)
        if self.client and self.client.lauf:
            self.client.status(index)          # 0 = QRV, 1 = QRL, 2 = QRT
        if index != 0 and self.ton and self.ton.senden_aktiv:
            self.ton.senden_aus()
        if index == 2 and self.ton:            # laufende Wiedergabe sofort abbrechen
            with self.ton.ausgabe.sperre:
                self.ton.ausgabe.puffer.clear()
        self.sprechtaste.setEnabled(index == 0 and self.ton is not None
                                    and bool(self.client and self.client.lauf))
        self.sprechtaste.setToolTip({0: "", 1: "QRL: nur hören, Senden gesperrt",
                                     2: "QRT: weder hören noch senden"}[index])
        self._rxtx(getattr(self, "_rxtx_modus", "ruhe")) if getattr(self, "_rxtx_modus", "ruhe") in ("ruhe", "warte") else None
        self.statusBar().showMessage({0: "QRV – hören und senden", 1: "QRL – nur hören",
                                      2: "QRT – stumm, Senden gesperrt"}[index], 5000)

    # ---------- Sprechtaste im Hintergrund und an der seriellen Schnittstelle
    def _externe_sprechtaste(self):
        """(Neu) starten nach Programmstart und nach den Einstellungen."""
        for t in (self._taste_global, self._taste_seriell):
            if t is not None:
                t.stopp()
        self._taste_global = self._taste_seriell = None
        qt_code = int(self.e.get("sprechtaste_code") or int(Qt.Key_Space))
        if not sprechtaste_extern.schreibtaste(qt_code):
            try:
                self._taste_global = sprechtaste_extern.taste_starten(
                    qt_code, int(self.e.get("sprechtaste_nativ") or 0),
                    lambda an: self.bruecke.ereignis.emit("ext_taste", ("Taste", an)))
            except Exception as f:
                self._ereignis_merken(f"Sprechtaste im Hintergrund nicht verfügbar: {f}", "Info")
                if sys.platform == "darwin" and "Eingabe" in str(f):
                    self.chat_hinweis("Damit die Sprechtaste auch im Hintergrund geht: Systemeinstellungen › "
                                      "Datenschutz & Sicherheit › Eingabeüberwachung › FRN-Client erlauben, "
                                      "dann den FRN-Client neu starten.")
        port = self.e.get("ptt_seriell", "")
        if port and port in ptt_ausgang.benutzte_ports(self.e):
            self.chat_hinweis(f"Der Sprechtaster an {port} ist aus: Diese Schnittstelle benutzt das Gateway.")
        elif port:
            try:
                self._taste_seriell = sprechtaste_extern.seriell_starten(
                    port, lambda an: self.bruecke.ereignis.emit("ext_taste", ("Seriell", an)))
                self._ereignis_merken(f"Sprechtaster an {port} bereit (RTS/CTS)", "Info")
            except Exception as f:
                self.chat_hinweis(f"Sprechtaster an {port} nicht verfügbar: {f}")

    def _externe_taste(self, quelle, gedrueckt):
        if QApplication.activeModalWidget() is not None:      # z. B. Einstellungen offen
            return
        if quelle == "Seriell" and not (self.client and self.client.lauf):
            self.statusBar().showMessage(T("Sprechtaster gedrückt") if gedrueckt else T("Sprechtaster losgelassen"), 2000)
        if gedrueckt:
            self._taste_gedrueckt()
        else:
            self._taste_losgelassen()

    # ---------- Sprechtaste
    def _taste_gedrueckt(self):
        if not (self.client and self.client.lauf and self.ton):
            return
        if self.gateway and self.gateway.zustand in ("frage", "senden"):
            self.chat_hinweis("Gerade wird vom Funk ins Netz gesendet.")
            return
        if self.status.currentIndex() != 0 and not self.ton.senden_aktiv:
            self.chat_hinweis("Senden geht nur im Status QRV.")
            return
        if self.e.get("sprechtaste_umschalten") == "1" and self.ton.senden_aktiv:
            self.ton.senden_aus()
            return
        self.ton.verstaerkung = mikro_faktor(self.e)
        self._rxtx("warte")
        self.ton.senden_ein(self.client,
                            lambda erg, n: self.bruecke.ereignis.emit("senden_fertig", (erg, n)))

    def _taste_losgelassen(self):
        if self.e.get("sprechtaste_umschalten") == "1":
            return
        if self.ton:
            self.ton.senden_aus()

    # ---------- Einstellungen
    def einstellungen(self, nur_passwort_hinweis=False):
        if self.client and self.client.lauf:      # verbunden: Einstellungen gesperrt
            self.chat_hinweis("Einstellungen sind gesperrt, solange du verbunden bist. Bitte erst trennen.")
            return
        self._gateway_stoppen()                  # Soundkarte und PTT für die Tests im Dialog freigeben
        dlg = EinstellungenDialog(self, self.e)
        if nur_passwort_hinweis:
            dlg.passwort.setFocus()
        if dlg.exec() != QDialog.Accepted:
            self._gateway_starten()
            return
        geraete_vorher = (self.e.get("eingabe_geraet"), self.e.get("ausgabe_geraet"))
        self.e = dlg.werte()
        self.toene.e = self.e
        self._externe_sprechtaste()
        self._speicher_beschriften()
        self._konten_fuellen()
        self._sm_liste = None
        self._serverliste_holen()
        speichere_einstellungen(self.e)
        self.farbmodus(self.e["farbmodus"])
        if self.e.get("sprache") and self.e["sprache"] != sprachen.SPRACHE:
            QMessageBox.information(self, PROGRAMMNAME, {
                "de": "Die Sprache wird beim nächsten Programmstart umgestellt.",
                "en": "The language will change the next time the program starts.",
                "es": "El idioma cambiará la próxima vez que se inicie el programa."}.get(self.e["sprache"], ""))
        if self.ton:
            self.ton.verstaerkung = mikro_faktor(self.e)
            self.ton.ausgabe.lautstaerke = float(self.e.get("lautstaerke", "1") or 1)
            if (self.e.get("eingabe_geraet"), self.e.get("ausgabe_geraet")) != geraete_vorher \
                    and not self.ton.senden_aktiv:
                self.ton.schliessen()
                self._ton_starten()
        self._gateway_starten()

    def _konten_fuellen(self):
        self.konto.blockSignals(True)
        self.konto.clear()
        self.konto.addItems(profil_namen(self.e))
        self.konto.setCurrentText(self.e.get("profil", "Standard"))
        self.konto.blockSignals(False)

    def _konto_gewaehlt(self, _i=None):
        name = self.konto.currentText()
        if not name or name == self.e.get("profil"):
            return
        sysman_vorher = self.e.get("sysman")
        profil_speichern(self.e, self.e.get("profil", "Standard"))   # altes Konto sichern
        profil_laden(self.e, name)
        speichere_einstellungen(self.e)
        self.chat_hinweis(f"Konto gewechselt: {name} ({self.e.get('rufzeichen', '')})")
        if self.e.get("sysman") != sysman_vorher:
            self._sm_liste = None
            self._serverliste_holen()
        if self.client and self.client.lauf:      # verbunden -> mit neuem Konto neu anmelden
            self.trennen(leise=True)
            self.verbinden()

    def _linux_update(self, datei=None):
        """Neue .deb-Datei direkt installieren (Ubuntus App Center kann das nicht ueber eine alte Version)."""
        if self.client and self.client.lauf:
            if datei:
                self.trennen()
            else:
                self.chat_hinweis("Einstellungen sind gesperrt, solange du verbunden bist. Bitte erst trennen.")
                return
        if not datei:
            datei, _ = QFileDialog.getOpenFileName(self, "Neue Version wählen (frn-client_….deb)",
                                                   os.path.expanduser("~"), "Debian-Paket (frn-client_*.deb *.deb)")
        if not datei:
            return
        from PySide6.QtCore import QProcess
        self._update_prozess = QProcess(self)
        self._update_prozess.finished.connect(self._linux_update_fertig)
        self.chat_hinweis(f"Update wird installiert: {os.path.basename(datei)}")
        self._update_prozess.start("pkexec", ["/usr/bin/apt-get", "install", "-y", "--allow-downgrades",
                                              os.path.abspath(datei)])

    def _linux_update_fertig(self, code, _status=None):
        if code == 0:
            box = QMessageBox(QMessageBox.Information, PROGRAMMNAME, "Update installiert. Jetzt neu starten?", parent=self)
            jetzt = box.addButton(T("Jetzt neu starten"), QMessageBox.AcceptRole)
            box.addButton(T("Später"), QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is jetzt:
                self._neu_starten()
        else:
            fehler = bytes(self._update_prozess.readAllStandardError()).decode("utf-8", "replace").strip()
            QMessageBox.warning(self, PROGRAMMNAME, f"Update nicht installiert:\n{fehler[-600:] or code}")

    def _sprache_waehlen(self, kurz):
        for a in self._sprach_aktionen:
            a.setChecked(a.data() == kurz)
        if kurz == sprachen.SPRACHE and self.e.get("sprache", sprachen.SPRACHE) == kurz:
            return
        self.e["sprache"] = kurz
        speichere_einstellungen(self.e)
        if kurz == sprachen.SPRACHE:
            return
        text, jetzt, spaeter = {
            "de": ("Die Sprache wird nach einem Neustart umgestellt. Jetzt neu starten?", "Jetzt neu starten", "Später"),
            "en": ("The language changes after a restart. Restart now?", "Restart now", "Later"),
            "es": ("El idioma cambia tras reiniciar. ¿Reiniciar ahora?", "Reiniciar ahora", "Más tarde")}[kurz]
        with sprachen.roh():                           # schon in der neuen Sprache, nicht noch einmal uebersetzen
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Question)
            box.setWindowTitle(PROGRAMMNAME)
            box.setText(text)
            ja = box.addButton(jetzt, QMessageBox.AcceptRole)
            box.addButton(spaeter, QMessageBox.RejectRole)
        ja.setMinimumWidth(QFontMetrics(ja.font()).horizontalAdvance(jetzt) * 6 // 5 + 40)
        box.exec()
        if box.clickedButton() is ja:
            self._neu_starten()

    def _neu_starten(self):
        """Programm beenden und sofort wieder starten (gleicher Weg wie beim normalen Start)."""
        from PySide6.QtCore import QProcess
        oben = os.path.dirname(HIER)
        if hasattr(sys, "_MEIPASS"):                                   # Mac (PyInstaller)
            befehl, args = sys.executable, []
        elif os.path.exists(os.path.join(oben, "FRN-Client.pyw")):     # Windows
            befehl, args = sys.executable, [os.path.join(oben, "FRN-Client.pyw")]
        elif os.path.exists(os.path.join(oben, "FRN-Client")) and sys.platform.startswith("linux"):
            befehl, args = os.path.join(oben, "FRN-Client"), []         # Linux-Startskript
        else:                                                          # aus dem Quelltext
            befehl, args = sys.executable, [os.path.abspath(sys.argv[0])] + sys.argv[1:]
        self.close()                                   # trennt sauber und speichert
        umgebung = dict(os.environ, FRN_NEUSTART="1")
        from PySide6.QtCore import QProcessEnvironment
        pe = QProcessEnvironment()
        for k, v in umgebung.items():
            pe.insert(k, v)
        p = QProcess()
        p.setProgram(befehl)
        p.setArguments(args)
        p.setProcessEnvironment(pe)
        p.startDetached()
        QApplication.instance().quit()

    def _update_suchen(self, still):
        """Im Hintergrund das neueste Release erfragen; still = beim Start (nur melden, wenn neu)."""
        def lauf():
            try:
                version, seite, dateien = neueste_version()
                self.bruecke.ereignis.emit("update", (still, version, seite, "", dateien))
            except Exception as fehler:
                self.bruecke.ereignis.emit("update", (still, "", UPDATE_SEITE, str(fehler), []))
        threading.Thread(target=lauf, daemon=True).start()

    def _update_ergebnis(self, still, version, seite, fehler, dateien):
        neu = bool(version) and _versions_tupel(version) > _versions_tupel(VERSION)
        if still and not neu:
            return                                     # beim Start: nur melden, wenn es etwas Neues gibt
        if not version:
            QMessageBox.warning(self, PROGRAMMNAME, f"Keine Verbindung zu GitHub:\n{fehler[-300:]}")
            return
        if not neu:
            QMessageBox.information(self, PROGRAMMNAME, f"Du hast die neueste Version ({VERSION}).")
            return
        paket = update_paket(version, dateien)
        box = QMessageBox(QMessageBox.Information, PROGRAMMNAME,
                          f"Neue Version {version} ist verfügbar (installiert: {VERSION}).", parent=self)
        installieren = None
        if paket:
            box.setInformativeText(T("„Installieren“ lädt die neue Version, prüft sie und installiert sie."))
            installieren = box.addButton(T("Installieren"), QMessageBox.AcceptRole)
            box.setDefaultButton(installieren)
        elif sys.platform.startswith("linux") and os.path.exists("/usr/bin/apt-get"):
            box.setInformativeText(T("Die neue .deb-Datei herunterladen und über Client › „Update installieren …“ einspielen."))
        laden = box.addButton(T("Zur Download-Seite"), QMessageBox.ActionRole if paket else QMessageBox.AcceptRole)
        box.addButton(T("Später"), QMessageBox.RejectRole)
        laden.setMinimumWidth(QFontMetrics(laden.font()).horizontalAdvance(laden.text()) * 6 // 5 + 40)
        box.exec()
        if installieren is not None and box.clickedButton() is installieren:
            self._update_laden(paket, seite)
        elif box.clickedButton() is laden:
            self._seite_oeffnen(seite)

    def _seite_oeffnen(self, seite):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl(seite))

    def _update_laden(self, paket, seite):
        """Neue Version im Hintergrund laden und die Pruefsumme von GitHub vergleichen."""
        if self.client and self.client.lauf:
            self.trennen()
        from PySide6.QtWidgets import QProgressDialog
        import tempfile
        name, adresse, soll = paket
        ordner = tempfile.mkdtemp(prefix="frn-update-")
        ziel = os.path.join(ordner, name)
        self._update_seite = seite
        self._update_abbruch = False
        dlg = QProgressDialog(f"{name} wird geladen …", T("Abbrechen"), 0, 100, self)
        dlg.setWindowTitle(PROGRAMMNAME)
        dlg.setMinimumDuration(0)
        dlg.setAutoClose(False)
        dlg.setAutoReset(False)
        dlg.canceled.connect(lambda: setattr(self, "_update_abbruch", True))
        dlg.show()
        self._update_dlg = dlg

        def lauf():
            import hashlib
            import urllib.request
            try:
                anfrage = urllib.request.Request(adresse, headers={"User-Agent": "FRN-Client"})
                h = hashlib.sha256()
                with urllib.request.urlopen(anfrage, timeout=30, context=_ssl_kontext()) as antwort, \
                        open(ziel, "wb") as f:
                    gesamt = int(antwort.headers.get("Content-Length") or 0)
                    da = 0
                    while True:
                        if self._update_abbruch:
                            raise RuntimeError("abgebrochen")
                        block = antwort.read(256 * 1024)
                        if not block:
                            break
                        f.write(block)
                        h.update(block)
                        da += len(block)
                        self.bruecke.ereignis.emit("update_stand", (da, gesamt))
                if h.hexdigest() != soll:
                    os.remove(ziel)
                    raise RuntimeError("Prüfsumme stimmt nicht")
                self.bruecke.ereignis.emit("update_geladen", (ziel, ""))
            except Exception as fehler:
                self.bruecke.ereignis.emit("update_geladen", ("", str(fehler)))
        threading.Thread(target=lauf, daemon=True).start()

    def _update_geladen(self, pfad, fehler):
        self._update_dlg.close()
        if not pfad:
            if fehler == "abgebrochen":
                return
            box = QMessageBox(QMessageBox.Warning, PROGRAMMNAME, f"Update konnte nicht geladen werden: {fehler}", parent=self)
            seite = box.addButton(T("Zur Download-Seite"), QMessageBox.AcceptRole)
            box.addButton(T("Schließen"), QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is seite:
                self._seite_oeffnen(self._update_seite)
            return
        try:
            if sys.platform == "win32":
                self._update_windows(pfad)
            elif sys.platform == "darwin":
                self._update_mac(pfad)
            else:
                self._linux_update(pfad)
        except Exception as f:
            QMessageBox.warning(self, PROGRAMMNAME, f"Update konnte nicht gestartet werden: {f}")
            self._seite_oeffnen(self._update_seite)

    def _update_windows(self, zip_pfad):
        """Setup aus der ZIP holen, starten (Windows fragt nach Admin-Rechten) und das Programm beenden."""
        import zipfile
        with zipfile.ZipFile(zip_pfad) as z:
            setup = [n for n in z.namelist() if n.lower().endswith("-setup.exe")]
            if not setup:
                raise RuntimeError("kein Setup in der ZIP-Datei")
            z.extract(setup[0], os.path.dirname(zip_pfad))
        os.startfile(os.path.join(os.path.dirname(zip_pfad), setup[0]))
        self.close()
        QApplication.instance().quit()

    def _update_mac(self, dmg):
        """Nach dem Beenden die App in Programme ersetzen und neu starten (eigenes kleines Skript)."""
        import shlex
        from PySide6.QtCore import QProcess
        app = os.path.abspath(os.path.join(os.path.dirname(sys.executable), "..", ".."))
        if not (hasattr(sys, "_MEIPASS") and app.endswith(".app") and os.access(os.path.dirname(app), os.W_OK)):
            QProcess.startDetached("/usr/bin/open", [dmg])          # Ausweg: DMG oeffnen, von Hand ziehen
            QMessageBox.information(self, PROGRAMMNAME,
                                    "Bitte das Programm beenden und FRN-Client aus dem geöffneten Fenster "
                                    "in „Programme“ ziehen (vorhandenes ersetzen).")
            return
        a, d = shlex.quote(app), shlex.quote(dmg)
        skript = f"""
while kill -0 {os.getpid()} 2>/dev/null; do sleep 0.5; done
M=$(mktemp -d /tmp/frn-update.XXXXXX)
if ! hdiutil attach -nobrowse -readonly -mountpoint "$M" {d} >/dev/null; then open {d}; exit 1; fi
if [ -d "$M/FRN-Client.app" ] && rm -rf {a}.alt && mv {a} {a}.alt && ditto "$M/FRN-Client.app" {a}; then
  rm -rf {a}.alt
  hdiutil detach "$M" -quiet
  xattr -dr com.apple.quarantine {a} 2>/dev/null
  open {a}
else
  [ -d {a}.alt ] && [ ! -d {a} ] && mv {a}.alt {a}
  hdiutil detach "$M" -quiet
  open {d}
fi
"""
        QProcess.startDetached("/bin/sh", ["-c", skript])
        self.close()
        QApplication.instance().quit()

    def _ueber(self):
        QMessageBox.about(self, "Über FRN-Client",
                          f"<b>FRN-Client DL9LA</b><br>Version {VERSION}<br><br>"
                          "Inoffizieller Client für das Free Radio Network (PC- und Gateway-Betrieb).<br>"
                          "Freie Software unter der GNU GPL v3 oder neuer, ohne jede Gewährleistung.<br>"
                          "Mitgelieferte Bausteine und ihre Lizenzen: Datei DRITTANBIETER.md "
                          "und Ordner LIZENZEN im Programmordner.<br><br>"
                          f"Tonausgabe über: {_tonweg()}<br>"
                          f"Einstellungen und Mitschnitt:<br><small>{_html(DATEN)}</small>")

    def closeEvent(self, ev):
        self._gateway_stoppen()                  # zuerst die PTT aus
        self.trennen()
        if self.ton:
            self.ton.schliessen()
        speichere_einstellungen(self.e)
        super().closeEvent(ev)


class MiniFenster(QWidget):
    """Kleine Ansicht: immer im Vordergrund, frei verschiebbar, nur Verbindung, wer spricht und PTT."""

    def __init__(self, haupt):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.haupt = haupt
        self.setWindowTitle(PROGRAMMNAME)
        self.setObjectName("mini")
        self.setAttribute(Qt.WA_TranslucentBackground)       # runde Ecken ohne weißen Rand
        self._ziehen = None
        rahmen = QFrame(self)
        rahmen.setObjectName("karte")
        aussen = QVBoxLayout(self)
        aussen.setContentsMargins(0, 0, 0, 0)
        aussen.addWidget(rahmen)
        lay = QVBoxLayout(rahmen)
        lay.setContentsMargins(8, 6, 8, 8)
        lay.setSpacing(5)

        kopf = QHBoxLayout()
        kopf.setSpacing(6)
        punkt = QLabel("◉")
        punkt.setObjectName("marke_punkt")
        self.ort = QPushButton()
        self.ort.setObjectName("miniort")
        self.ort.setCursor(Qt.PointingHandCursor)
        self.ort.setToolTip("Klicken: gespeicherten Server/Raum oder anderen Raum wählen")
        self.ort.setFont(_schrift(self.ort.font(), 0, fett=True))
        self.ort.clicked.connect(self._ort_menue)
        gross = QPushButton("⤢")
        gross.setObjectName("klein")
        gross.setFixedSize(24, 24)
        gross.setToolTip("Zurück zur großen Ansicht")
        gross.clicked.connect(haupt.mini_aus)
        kopf.addWidget(punkt)
        kopf.addWidget(self.ort, 1)
        kopf.addWidget(gross)
        lay.addLayout(kopf)

        self.anzeige = QLabel()
        self.anzeige.setObjectName("minirxtx")
        self.anzeige.setAlignment(Qt.AlignCenter)
        self.anzeige.setWordWrap(True)
        self.anzeige.setMinimumHeight(28)
        lay.addWidget(self.anzeige)

        self.ptt = QPushButton("SPRECHEN")
        self.ptt.setObjectName("sprechen")
        self.ptt.setMinimumHeight(60)
        self.ptt.pressed.connect(haupt._taste_gedrueckt)
        self.ptt.released.connect(haupt._taste_losgelassen)
        lay.addWidget(self.ptt)
        self.pegel = QProgressBar()
        self.pegel.setRange(-50, 0)
        self.pegel.setFormat("Mic %v dB")
        self.pegel.setFixedHeight(16)
        self.pegel.setStyleSheet("font-size:11px")
        pegel_setzen(self.pegel, -50)
        lay.addWidget(self.pegel)
        self.setFixedWidth(220)

    def aktualisieren(self):
        h = self.haupt
        f = farbmodi.farben(h.e.get("farbmodus"))
        c = h.client
        if c and c.lauf:
            host = getattr(h, "_ort", "") or ""
            self.ort.setText(f"{kurzname(host.split(',')[0])} · {c.raum}  ▾")
            self.ort.setToolTip(f"{host.split(',')[0]}, {T('Raum')} {c.raum}\n" +
                                T("Klicken: gespeicherten Server/Raum oder anderen Raum wählen"))
        else:
            self.ort.setText(T("Nicht verbunden") + "  ▾")
        self.ort.setStyleSheet(f"QPushButton#miniort{{background:transparent;border:none;text-align:left;"
                               f"padding:2px 4px;color:{f['text']}}}"
                               f"QPushButton#miniort:hover{{background:{f['feld']};border-radius:8px}}")
        modus = getattr(h, "_rxtx_modus", "ruhe")
        text = h.rxtx.text().replace("●  ", "")
        if "  –  " in text:
            text = text.split("  –  ", 1)[1]
        farben = {"rx": ("#15964a", "#22c55e"), "tx": ("#c81e1e", "#ef4444"),
                  "tx_ende": ("#c2570c", "#f59e0b"), "warte": ("#8a6410", "#c08a1a")}
        if modus in farben:
            hg, fg, rand = farbmodi.verlauf(*farben[modus]), "#ffffff", "none"
        else:
            hg, fg, rand = f["flaeche"], f["gedimmt"], f"1px solid {f['rand']}"
            z = h.letzter_sprecher if (c and c.lauf) else None
            if z:
                text = T("Zuletzt: {}").replace("{}", f"{z[0].split(',')[0]}  {z[1]}")       # nur Rufzeichen, passt in eine Zeile
            else:
                text = T("Bereit") if c and c.lauf else "–"
        self.anzeige.setText(text)
        self.anzeige.setStyleSheet(f"QLabel#minirxtx{{background:{hg};color:{fg};border-radius:12px;"
                                   f"border:{rand};font-size:13px;font-weight:bold;padding:3px 6px}}")
        self.ptt.setEnabled(h.sprechtaste.isEnabled())
        self.ptt.setText(h.sprechtaste.text())
        self.ptt.setToolTip(h.sprechtaste.toolTip())
        sendet = h.sprechtaste.property("sendet") or "false"
        if self.ptt.property("sendet") != sendet:
            self.ptt.setProperty("sendet", sendet)
            self.ptt.style().unpolish(self.ptt)
            self.ptt.style().polish(self.ptt)

    def _ort_menue(self):
        """Klick auf Server/Raum: Speicherplätze und Räume des aktuellen Servers zur Auswahl."""
        h = self.haupt
        menue = QMenu(self)
        gesperrt = bool(getattr(h, "_wechsel_wartet", False) or (h.ton and h.ton.senden_aktiv))
        ort = h._ort.lower() if (h.client and h.client.lauf and h._ort) else ""
        belegt = False
        for n in range(1, len(h.speicher_tasten) + 1):
            adr = h.e.get(f"speicher.{n}.server", "")
            if not adr:
                continue
            if not belegt:
                menue.addAction(T("Speicher")).setEnabled(False)
                belegt = True
            raum = h.e.get(f"speicher.{n}.raum", "")
            name = h.e.get(f"speicher.{n}.name") or kurzname(adr)
            a = menue.addAction(f"{name} · {raum}" if raum else name)
            a.setCheckable(True)
            a.setChecked(bool(ort) and f"{adr.strip().lower()}, {raum.strip().lower()}" == ort)
            a.setEnabled(not gesperrt)
            a.triggered.connect(lambda _=False, n=n: h._speicher_waehlen(n))
        if not belegt:
            leer = menue.addAction(T("Keine Speicherplätze belegt"))
            leer.setEnabled(False)
        raeume = [h.raum.itemText(i) for i in range(h.raum.count()) if h.raum.itemText(i)]
        if h.client and h.client.lauf and raeume:
            menue.addSeparator()
            menue.addAction(T("Räume auf diesem Server")).setEnabled(False)
            for r in raeume:
                a = menue.addAction(r)
                a.setCheckable(True)
                a.setChecked(r == h.client.raum)
                a.setEnabled(not gesperrt and r != h.client.raum)
                a.triggered.connect(lambda _=False, r=r: h.raum_wechseln(r))
        menue.exec(self.ort.mapToGlobal(QPoint(0, self.ort.height())))

    # Fenster mit der Maus an jeder freien Stelle verschieben
    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._ziehen = ev.globalPosition().toPoint() - self.frameGeometry().topLeft()
            ev.accept()

    def mouseMoveEvent(self, ev):
        if self._ziehen is not None and ev.buttons() & Qt.LeftButton:
            self.move(ev.globalPosition().toPoint() - self._ziehen)
            ev.accept()

    def mouseReleaseEvent(self, ev):
        if self._ziehen is not None:
            self._ziehen = None
            p = self.pos()
            self.haupt.e["mini_pos"] = f"{p.x()},{p.y()}"
            speichere_einstellungen(self.haupt.e)

    def mouseDoubleClickEvent(self, ev):
        self.haupt.mini_aus()

    def closeEvent(self, ev):          # Fenster zu (z. B. Alt+F4, Cmd+Q) = Programm beenden
        super().closeEvent(ev)
        if not self.haupt.isVisible():
            self.haupt.close()


def _karte(inhalt=None):
    """Abgerundete Fläche (Karte) wie im übrigen Design; inhalt = Widget, das hineinkommt."""
    k = QFrame()
    k.setObjectName("karte")
    lay = QVBoxLayout(k)
    lay.setContentsMargins(12, 10, 12, 12)
    lay.setSpacing(6)
    if inhalt is not None:
        lay.addWidget(inhalt)
    return k


class ZeilenFarbe(QStyledItemDelegate):
    """Zeigt die Hintergrundfarbe einer Zeile (z. B. wer gerade spricht) auch mit Stylesheet an."""

    def paint(self, maler, option, index):
        hg = index.data(Qt.BackgroundRole)
        if hg is not None and hg.color().alpha():
            maler.fillRect(option.rect, hg)
        super().paint(maler, option, index)


class StatusPille(ZeilenFarbe):
    """Zeichnet die Status-Spalte der Teilnehmerliste als farbige Pille (QRV grün, QRL gelb, QRT grau)."""

    def paint(self, maler, option, index):
        text = index.data() or ""
        if not text:
            return super().paint(maler, option, index)
        hg = index.data(Qt.BackgroundRole)
        if hg is not None and hg.color().alpha():
            maler.fillRect(option.rect, hg)
        self.initStyleOption(option, index)
        option.text = ""
        QApplication.style().drawControl(QStyle.CE_ItemViewItem, option, maler, option.widget)
        farbe = QColor(index.siblingAtColumn(0).data(Qt.UserRole + 1) or FARBE_DA)
        maler.save()
        maler.setRenderHint(QPainter.Antialiasing)
        fm = option.fontMetrics
        b = fm.horizontalAdvance(text) + 20
        h = fm.height() + 6
        r = option.rect
        kasten = r.adjusted(2, (r.height() - h) // 2, 0, 0)
        kasten.setWidth(min(b, r.width() - 4))
        kasten.setHeight(h)
        hg = QColor(farbe)
        hg.setAlpha(45)
        maler.setPen(Qt.NoPen)
        maler.setBrush(hg)
        maler.drawRoundedRect(kasten, h / 2, h / 2)
        f = option.font
        f.setBold(True)
        maler.setFont(f)
        hell = farbmodi.ist_hell(getattr(self.parent(), "e", {}).get("farbmodus"))
        maler.setPen(farbe.darker(150) if hell else farbe.lighter(115))
        maler.drawText(kasten, Qt.AlignCenter, text)
        maler.restore()


def _schrift(basis, delta=0, fett=False):
    """Schrift relativ zur Grundschrift (funktioniert mit Pixel- und Punktgrößen)."""
    f = QFont(basis)
    if f.pixelSize() > 0:
        f.setPixelSize(max(8, f.pixelSize() + delta))
    elif f.pointSizeF() > 0:
        f.setPointSizeF(max(6.0, f.pointSizeF() + delta * 0.75))
    f.setBold(fett)
    return f


def _pille(maler, rechts, mitte_y, text, farbe, fm, gefuellt=True, max_breite=150):
    """Zeichnet eine abgerundete Plakette, rechtsbündig bis x=rechts. Gibt ihren linken Rand zurück."""
    text = fm.elidedText(text, Qt.ElideRight, max_breite)
    b = fm.horizontalAdvance(text) + 18
    h = fm.height() + 6
    kasten = QRectF(rechts - b, mitte_y - h / 2, b, h)
    c = QColor(farbe)
    if gefuellt:
        hg = QColor(c)
        hg.setAlpha(48)
        maler.setPen(Qt.NoPen)
        maler.setBrush(hg)
    else:
        rand = QColor(c)
        rand.setAlpha(150)
        maler.setPen(QPen(rand, 1))
        maler.setBrush(Qt.NoBrush)
    maler.drawRoundedRect(kasten, h / 2, h / 2)
    maler.setPen(c)
    maler.drawText(kasten, Qt.AlignCenter, text)
    return rechts - b


class TeilnehmerKarte(QStyledItemDelegate):
    """Teilnehmer als Karte: Symbol je Art, farbiger Rand (Status), Rufzeichen groß,
    Ort und Beschreibung darunter, rechts Status- und Kanal-Plakette."""

    def _farben(self):
        fenster = self.parent()
        name = getattr(fenster, "e", {}).get("farbmodus")
        return farbmodi.farben(name), farbmodi.ist_hell(name)

    def sizeHint(self, option, index):
        fm = option.fontMetrics
        return QSize(200, fm.height() * 2 + 26)

    def paint(self, maler, option, index):
        f, hell = self._farben()
        m = index.model()
        zeile = index.row()
        daten = [m.index(zeile, sp, index.parent()).data() or "" for sp in range(5)]
        on, band, status, ort, beschr = daten
        statusfarbe = QColor(index.data(Qt.UserRole + 1) or FARBE_DA)
        typ = index.data(Qt.UserRole + 2) or "pc"
        verbot = bool(index.data(Qt.UserRole + 3))
        spricht = bool(index.data(Qt.UserRole + 6))
        fenster = self.parent()
        client = getattr(fenster, "client", None)
        eigen = bool(client and index.data(Qt.UserRole) and index.data(Qt.UserRole) == client.eigene_id)
        gedimmt_zeile = index.data(Qt.ForegroundRole) is not None
        gewaehlt = bool(option.state & QStyle.State_Selected)
        ueber = bool(option.state & QStyle.State_MouseOver)

        maler.save()
        maler.setRenderHint(QPainter.Antialiasing)
        r = QRectF(option.rect).adjusted(2, 3, -4, -3)
        akzent = QColor(f["akzent"])
        rot = QColor(FARBE_SENDET)
        # Kartenfläche
        hg = QColor(f["feld"])
        if spricht:
            hg = QColor(farbmodi._mische(f["feld"], FARBE_SENDET, 0.16))
        elif gewaehlt:
            hg = QColor(farbmodi._mische(f["feld"], f["akzent"], 0.16))
        elif ueber:
            hg = QColor(farbmodi._mische(f["feld"], f["akzent"], 0.07))
        rand = rot if spricht else akzent if gewaehlt else QColor(f["rand"])
        maler.setPen(QPen(rand, 1.5 if (spricht or gewaehlt) else 1))
        maler.setBrush(hg)
        maler.drawRoundedRect(r, 12, 12)
        # farbiger Streifen links (Status)
        streifen = rot if spricht else statusfarbe
        pfad = QPainterPath()
        pfad.addRoundedRect(r, 12, 12)
        maler.setClipPath(pfad)
        maler.fillRect(QRectF(r.left(), r.top(), 4, r.height()), streifen)
        maler.setClipping(False)
        # Symbolkasten
        k = min(40.0, r.height() - 14)
        kasten = QRectF(r.left() + 14, r.center().y() - k / 2, k, k)
        kh = QColor(streifen)
        kh.setAlpha(40)
        maler.setPen(Qt.NoPen)
        maler.setBrush(kh)
        maler.drawRoundedRect(kasten, 10, 10)
        gr = int(k * 0.55)
        pm = symbol(typ, (FARBE_SENDET if spricht else statusfarbe.name()), verbot, gr).pixmap(gr, gr)
        maler.drawPixmap(int(kasten.center().x() - gr / 2), int(kasten.center().y() - gr / 2), pm)
        punkt = QRectF(kasten.right() - 8, kasten.bottom() - 8, 11, 11)
        maler.setPen(QPen(hg, 2))
        maler.setBrush(streifen)
        maler.drawEllipse(punkt)
        # Plaketten rechts
        klein = _schrift(option.font, -2, True)
        maler.setFont(klein)
        fmk = QFontMetrics(klein)
        x = r.right() - 14
        mitte = r.center().y()
        frequenz = band if typ == "gateway" else ""    # Gateways: Frequenz vorne beim Rufzeichen
        if band and not frequenz:
            x = _pille(maler, x, mitte, band, QColor(f["gedimmt"]), fmk, gefuellt=False, max_breite=130) - 8
        st_text = T("sendet") if spricht else status
        st_farbe = rot if spricht else statusfarbe
        if hell and not spricht:
            st_farbe = st_farbe.darker(150)
        x = _pille(maler, x, mitte, st_text, st_farbe if hell else st_farbe.lighter(110), fmk) - 12
        # Text
        tx = kasten.right() + 14
        breite = max(40.0, x - tx)
        rufz, _, name = on.partition(", ")
        gross = _schrift(option.font, 3, True)
        fmg = QFontMetrics(gross)
        textfarbe = QColor(f["gedimmt"]) if gedimmt_zeile else QColor(f["text"])
        y1 = r.top() + (r.height() - fmg.height() - option.fontMetrics.height() - 4) / 2
        maler.setFont(gross)
        maler.setPen(textfarbe)
        # Platz für die Frequenz-Plakette reservieren, damit sie immer sichtbar bleibt
        fmf = QFontMetrics(_schrift(option.font, -1, True))
        freq_t = fmf.elidedText(frequenz, Qt.ElideRight, int(max(40, breite * 0.6))) if frequenz else ""
        freq_b = fmf.horizontalAdvance(freq_t) + 20 if freq_t else 0
        rufz_t = fmg.elidedText(rufz, Qt.ElideRight, int(max(30, breite - freq_b - 8)))
        maler.drawText(QRectF(tx, y1, breite, fmg.height()), Qt.AlignLeft | Qt.AlignVCenter, rufz_t)
        nx = tx + fmg.horizontalAdvance(rufz_t) + 8
        maler.setFont(option.font)
        name_platz = tx + breite - nx - (freq_b + 8 if freq_b else 0)
        if name and name_platz > 20:
            maler.setPen(QColor(f["gedimmt"]) if gedimmt_zeile else QColor(farbmodi._mische(f["text"], f["gedimmt"], 0.3)))
            name_t = option.fontMetrics.elidedText(name, Qt.ElideRight, int(name_platz))
            maler.drawText(QRectF(nx, y1, name_platz, fmg.height()), Qt.AlignLeft | Qt.AlignVCenter, name_t)
            nx += option.fontMetrics.horizontalAdvance(name_t) + 8
        if freq_t:                                     # Frequenz gut lesbar, farbig hinterlegt
            fkasten = QRectF(nx, y1 + (fmg.height() - fmf.height() - 6) / 2, freq_b, fmf.height() + 6)
            fc = QColor(f["akzent"])
            fh = QColor(fc)
            fh.setAlpha(55)
            maler.setPen(QPen(QColor(fc.red(), fc.green(), fc.blue(), 140), 1))
            maler.setBrush(fh)
            maler.drawRoundedRect(fkasten, fkasten.height() / 2, fkasten.height() / 2)
            maler.setFont(_schrift(option.font, -1, True))
            maler.setPen(fc.darker(160) if hell else fc.lighter(125))
            maler.drawText(fkasten, Qt.AlignCenter, freq_t)
            maler.setFont(option.font)
            nx += freq_b + 8
        if eigen and nx + 30 < tx + breite:
            maler.setFont(klein)
            _pille(maler, nx + fmk.horizontalAdvance(T("du")) + 18, y1 + fmg.height() / 2, T("du"), akzent, fmk,
                   gefuellt=False)
        zeile2 = "  ·  ".join(x for x in (ort, beschr) if x)
        maler.setFont(option.font)
        maler.setPen(QColor(f["gedimmt"]))
        maler.drawText(QRectF(tx, y1 + fmg.height() + 4, breite, option.fontMetrics.height()),
                       Qt.AlignLeft | Qt.AlignVCenter,
                       option.fontMetrics.elidedText(zeile2, Qt.ElideRight, int(breite)))
        maler.restore()


class ServerZeile(QStyledItemDelegate):
    """Serverliste: Server als Zeile mit Teilnehmerzahl, Räume als Chips, aktueller Raum hervorgehoben."""

    def _farben(self):
        name = getattr(self.parent(), "e", {}).get("farbmodus")
        return farbmodi.farben(name), farbmodi.ist_hell(name)

    def sizeHint(self, option, index):
        art = index.data(Qt.UserRole + 5) or ""
        h = option.fontMetrics.height()
        return QSize(100, {"srv": h + 18, "raum": h + 14, "tn": h + 8}.get(art, h + 16))

    def paint(self, maler, option, index):
        art = index.data(Qt.UserRole + 5) or ""
        if not art:
            return super().paint(maler, option, index)
        f, hell = self._farben()
        maler.save()
        maler.setRenderHint(QPainter.Antialiasing)
        r = QRectF(option.rect).adjusted(0, 2, -4, -2)
        name = index.data(Qt.UserRole + 7) or ""
        zahl = index.data(Qt.UserRole + 8)
        aktiv = bool(index.data(Qt.UserRole + 9))
        ueber = bool(option.state & QStyle.State_MouseOver)
        gewaehlt = bool(option.state & QStyle.State_Selected)
        akzent = QColor(f["akzent"])
        fm = option.fontMetrics
        klein = _schrift(option.font, -2, True)
        fmk = QFontMetrics(klein)
        if art == "sm":
            maler.setFont(klein)
            maler.setPen(QColor(f["gedimmt"]))
            maler.drawText(r.adjusted(4, 0, 0, 0), Qt.AlignLeft | Qt.AlignVCenter,
                           fmk.elidedText(index.data() or "", Qt.ElideRight, int(r.width() - 8)).upper())
            maler.restore()
            return
        if aktiv and art == "raum":
            verlauf = QLinearGradient(r.topLeft(), r.bottomRight())
            verlauf.setColorAt(0, QColor(f["akzent"]))
            verlauf.setColorAt(1, QColor(f["akzent2"]))
            maler.setPen(Qt.NoPen)
            maler.setBrush(verlauf)
            maler.drawRoundedRect(r, 9, 9)
        elif art in ("srv", "raum") and (ueber or gewaehlt or aktiv):
            c = QColor(farbmodi._mische(f["flaeche"], f["akzent"], 0.18 if gewaehlt else 0.12 if aktiv else 0.07))
            maler.setPen(QPen(QColor(f["akzent"]) if (aktiv and art == "srv") else Qt.transparent, 1))
            maler.setBrush(c)
            maler.drawRoundedRect(r, 9, 9)
        x = r.left() + 8
        rechts = r.right() - 8
        mitte = r.center().y()
        weiss = QColor("#ffffff")
        if zahl:
            maler.setFont(klein)
            farbe_z = weiss if (aktiv and art == "raum") else (akzent if art == "srv" else QColor(f["gedimmt"]))
            rechts = _pille(maler, rechts, mitte, str(zahl), farbe_z, fmk, gefuellt=True) - 6
        if art == "srv":
            host, _, port = name.partition(":")
            fett = QFont(option.font)
            fett.setBold(True)
            fmf = QFontMetrics(fett)
            maler.setFont(fett)
            maler.setPen(QColor(f["text"]))
            platz = rechts - x
            port_t = f":{port}" if port else ""
            host_t = fmf.elidedText(host, Qt.ElideMiddle, int(max(20, platz - fm.horizontalAdvance(port_t) - 4)))
            maler.drawText(QRectF(x, r.top(), platz, r.height()), Qt.AlignLeft | Qt.AlignVCenter, host_t)
            maler.setFont(option.font)
            maler.setPen(QColor(f["gedimmt"]))
            px = x + fmf.horizontalAdvance(host_t) + 2
            maler.drawText(QRectF(px, r.top(), max(0, rechts - px), r.height()), Qt.AlignLeft | Qt.AlignVCenter, port_t)
        elif art == "raum":
            maler.setFont(option.font)
            maler.setPen(weiss if aktiv else QColor(f["gedimmt"]))
            maler.drawText(QRectF(x, r.top(), 14, r.height()), Qt.AlignLeft | Qt.AlignVCenter, "#")
            if aktiv:
                fett = QFont(option.font)
                fett.setBold(True)
                maler.setFont(fett)
            maler.setPen(weiss if aktiv else QColor(f["text"]))
            maler.drawText(QRectF(x + 14, r.top(), rechts - x - 14, r.height()), Qt.AlignLeft | Qt.AlignVCenter,
                           fm.elidedText(name, Qt.ElideRight, int(rechts - x - 14)))
        else:                                    # Teilnehmer im Raum
            icon = index.data(Qt.DecorationRole)
            if icon is not None:
                icon.paint(maler, int(x), int(mitte - 8), 16, 16)
            maler.setFont(option.font)
            maler.setPen(QColor(f["gedimmt"]))
            maler.drawText(QRectF(x + 22, r.top(), rechts - x - 22, r.height()), Qt.AlignLeft | Qt.AlignVCenter,
                           fm.elidedText(name, Qt.ElideRight, int(rechts - x - 22)))
        maler.restore()


def _titel(text):
    lbl = QLabel(text)
    lbl.setObjectName("titel")
    return lbl


def _html(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    if getattr(sys, "frozen", False):          # fertiges Programm: Fehler in eine Datei schreiben
        try:
            sys.stderr = open(os.path.join(DATEN, "frn_client_fehler.log"), "a", encoding="utf-8", buffering=1)
            sys.stdout = sys.stderr
        except OSError:
            pass
    if sys.platform == "win32":                # eigenes Symbol in der Taskleiste statt Python
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DL9LA.FRN-Client")
        except Exception:
            pass
    if sys.platform.startswith("linux") and os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY") \
            and not os.environ.get("QT_QPA_PLATFORM"):
        # Unter Wayland darf ein Programm weder "immer im Vordergrund" noch die eigene Fensterposition
        # setzen (Mini-Ansicht). Über XWayland (X11) geht beides.
        os.environ["QT_QPA_PLATFORM"] = "xcb"
    sprachen.installieren(lade_einstellungen().get("sprache") or system_sprache())
    app = QApplication(sys.argv)
    app.setApplicationName(PROGRAMMNAME)
    try:                                        # Qt-eigene Knoepfe (Ja/Nein/Abbrechen) in der gewaehlten Sprache
        from PySide6.QtCore import QTranslator, QLibraryInfo
        if sprachen.SPRACHE != "en":
            app._qt_uebersetzer = QTranslator(app)
            if app._qt_uebersetzer.load(f"qtbase_{sprachen.SPRACHE}",
                                        QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
                app.installTranslator(app._qt_uebersetzer)
    except Exception:
        pass
    symboldatei = os.path.join(HIER, "frn.ico")
    if os.path.exists(symboldatei):
        app.setWindowIcon(QIcon(symboldatei))
    app.setStyle("Fusion")
    fenster = Hauptfenster()
    app.installEventFilter(fenster)
    fenster.show()
    QShortcut(QKeySequence("Ctrl+Q"), fenster, activated=fenster.close)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
