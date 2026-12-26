# -*- coding: utf-8 -*-
# FRN-Client – Funkgerät tasten (PTT) und Rauschsperre lesen (COS) für den Gateway-Betrieb
# Copyright (C) 2026 Marizio, DL9LA – GPL-3.0-or-later
"""Ansteuerung des Funkgeräts im Gateway-Betrieb.

PTT (Ausgang), Einstellung gw_ptt:
  keine      nichts schalten (Funkgerät tastet selbst über seine VOX)
  seriell    RS232 oder USB-Seriell (FTDI, Prolific, CH340, CP210x …) über RTS oder DTR
  pilotton   Dauerton auf dem rechten Kanal der Soundkarte (macht ton_ausgabe.py), Ton auf dem linken
  cm108      USB-Soundkarte bzw. Interface mit C-Media-Chip (CM108/CM119, SSS1621/1623, AIOC): GPIO 1 bis 4
  relais     USB-Relaiskarte mit CH340 (serielle Schnittstelle, Befehl A0 01 01 A2)
  hidrelais  USB-Relaiskarte ohne Treiber (HID, „USBRelay“)
  cat        CAT-Befehl über serielle Schnittstelle (Icom, Kenwood, Yaesu oder eigener Befehl)
  rigctld    Netzwerk-Schnittstelle von Hamlib (rigctld)
  gpio       GPIO-Anschluss unter Linux (z. B. Raspberry Pi)

COS (Eingang), Einstellung gw_cos:
  vox        Tonpegel (macht gateway.py, braucht keine Hardware)
  seriell    CTS, DSR, DCD oder RI
  cm108      Lautstärke-Eingänge (VOL-/VOL+) oder GPIO des C-Media-Chips
  gpio       GPIO-Anschluss unter Linux

Eine serielle Schnittstelle wird nur einmal geöffnet, auch wenn PTT und COS daran hängen.
"""
import glob
import os
import socket
import struct
import sys
import threading
import time

LINUX = sys.platform.startswith("linux")

PTT_ARTEN = [("keine", "Keine (Funkgerät mit eigener VOX)"),
             ("seriell", "Serielle Schnittstelle, RTS/DTR (RS232, USB-Seriell, FTDI …)"),
             ("pilotton", "Pilotton über die Soundkarte (rechter Kanal)"),
             ("cm108", "USB-Soundinterface mit GPIO (CM108, CM119, AIOC …)"),
             ("relais", "USB-Relaiskarte, seriell (CH340)"),
             ("hidrelais", "USB-Relaiskarte, HID (USBRelay)"),
             ("cat", "CAT-Befehl (Icom, Kenwood, Yaesu …)"),
             ("rigctld", "Hamlib-Netzwerk (rigctld)")]
COS_ARTEN = [("vox", "VOX (Tonpegel vom Funkgerät)"),
             ("seriell", "Serielle Schnittstelle (CTS, DSR, DCD, RI)"),
             ("cm108", "USB-Soundinterface (CM108, CM119, AIOC …)")]
if LINUX:
    PTT_ARTEN.append(("gpio", "GPIO-Anschluss (z. B. Raspberry Pi)"))
    COS_ARTEN.append(("gpio", "GPIO-Anschluss (z. B. Raspberry Pi)"))
COS_ARTEN.append(("aus", "Aus (nur vom Netz zum Funk)"))

# Belegung wie bei FRN üblich: PTT an RTS oder DTR, Rauschsperre an CTS oder DSR
SERIELL_PTT = [("DTR", "DTR (Pin 4)"), ("RTS", "RTS (Pin 7)")]
SERIELL_COS = [("CTS", "CTS (Pin 8)"), ("DSR", "DSR (Pin 6)"), ("DCD", "DCD (Pin 1)"), ("RI", "RI (Pin 9)")]
FREIE_LEITUNG = [("aus", "Aus"), ("an", "Dauernd an (Versorgung für das Interface)"),
                 ("funk", "An, solange der Funk in den Raum geht"), ("verbunden", "An, solange der Server verbunden ist")]
CM108_COS = [("VOLDN", "VOL- (üblich)"), ("VOLUP", "VOL+"), ("GPIO1", "GPIO 1"), ("GPIO2", "GPIO 2"),
             ("GPIO3", "GPIO 3"), ("GPIO4", "GPIO 4")]
CAT_VORLAGEN = [("icom", "Icom (CI-V)"), ("kenwood", "Kenwood, Elecraft (TX; RX;)"),
                ("yaesu", "Yaesu (TX1; TX0;)"), ("eigen", "Eigener Befehl")]
BAUDRATEN = ("1200", "2400", "4800", "9600", "19200", "38400", "57600", "115200")


class PttFehler(Exception):
    pass


# ---------------------------------------------------------------- serielle Schnittstelle (gemeinsam)
class _Port:
    """Eine geöffnete Schnittstelle, die sich PTT und COS teilen können."""
    offen = {}                     # Gerätename -> _Port
    sperre = threading.Lock()

    def __init__(self, name, baud, rts, dtr):
        import serial
        s = serial.Serial()
        s.port = name
        s.baudrate = baud
        s.timeout = 0
        s.write_timeout = 1
        s.rts = rts                # vor dem Öffnen setzen, damit das Funkgerät nicht kurz sendet
        s.dtr = dtr
        s.open()
        self.name, self.s, self.nutzer = name, s, 0

    @classmethod
    def holen(cls, name, baud=9600, rts=False, dtr=False):
        if not name:
            raise PttFehler("Keine Schnittstelle gewählt")
        with cls.sperre:
            p = cls.offen.get(name)
            if p is None:
                p = cls.offen[name] = cls(name, baud, rts, dtr)
            p.nutzer += 1
            return p

    def pruefen(self):
        """Wirft einen Fehler, wenn der Adapter abgezogen wurde (auch unter Windows)."""
        self.s.in_waiting

    def loslassen(self):
        with _Port.sperre:
            self.nutzer -= 1
            if self.nutzer > 0:
                return
            _Port.offen.pop(self.name, None)
        try:
            self.s.close()
        except Exception:
            pass


# ---------------------------------------------------------------- HID (CM108, HID-Relais)
CM108_VID = {0x0D8C, 0x0C76}               # C-Media, Solid State System
CM108_EXTRA = {(0x1209, 0x7388)}           # AIOC (All-In-One-Cable)
RELAIS_ID = (0x16C0, 0x05DF)


def _hid_alle():
    """[(Pfad, VID, PID, Name)] aller HID-Geräte."""
    if LINUX:                              # direkt über den Kernel, ohne Zusatzbibliothek
        liste = []
        for d in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
            vid = pid = 0
            name = ""
            try:
                with open(os.path.join(d, "device", "uevent"), encoding="utf-8", errors="replace") as f:
                    for z in f:
                        k, _, w = z.strip().partition("=")
                        if k == "HID_ID":
                            _bus, v, p = w.split(":")
                            vid, pid = int(v, 16), int(p, 16)
                        elif k == "HID_NAME":
                            name = w
            except (OSError, ValueError):
                continue
            liste.append(("/dev/" + os.path.basename(d), vid, pid, name))
        return liste
    import hid
    return [(d["path"].decode("utf-8", "replace") if isinstance(d["path"], bytes) else d["path"],
             d["vendor_id"], d["product_id"], d.get("product_string") or "") for d in hid.enumerate()]


def _ist_cm108(v, p):
    return v in CM108_VID or (v, p) in CM108_EXTRA


def hid_geraete(art):
    """[(Pfad, Anzeigename)] für 'cm108' oder 'hidrelais'."""
    try:
        alle = _hid_alle()
    except Exception:
        return []
    passt = _ist_cm108 if art == "cm108" else (lambda v, p: (v, p) == RELAIS_ID)
    treffer, gesehen = [], set()
    for pfad, v, p, name in alle:
        if passt(v, p) and pfad not in gesehen:
            gesehen.add(pfad)
            kurz = pfad if LINUX else f"{v:04x}:{p:04x}"
            treffer.append((pfad, f"{name or 'USB'} ({kurz})"))
    return treffer


class _Hid:
    def __init__(self, pfad, art):
        if not pfad:                       # „automatisch“: erstes passendes Gerät
            da = hid_geraete(art)
            if not da:
                raise PttFehler("Kein passendes USB-Gerät gefunden")
            pfad = da[0][0]
        self.sperre = threading.Lock()
        if LINUX:
            try:
                self.fd = os.open(pfad, os.O_RDWR | os.O_NONBLOCK)
            except PermissionError:
                raise PttFehler(f"Kein Zugriff auf {pfad}. Gerät einmal ab- und wieder anstecken.")
            self.d = None
        else:
            import hid
            self.d = hid.device()
            self.d.open_path(pfad.encode("utf-8"))
            self.d.set_nonblocking(1)

    def schreiben(self, daten):            # daten[0] = Report-Nummer
        with self.sperre:
            n = os.write(self.fd, bytes(daten)) if self.d is None else self.d.write(list(daten))
        if n <= 0:
            raise PttFehler("USB-Gerät nimmt den Befehl nicht an")

    def merkmal(self, daten):              # Feature-Report
        with self.sperre:
            if self.d is None:
                import fcntl
                fcntl.ioctl(self.fd, 0xC0004806 | (len(daten) << 16), bytes(daten))    # HIDIOCSFEATURE
                return
            n = self.d.send_feature_report(list(daten))
        if n <= 0:
            raise PttFehler("USB-Gerät nimmt den Befehl nicht an")

    def lesen(self):
        """Neueste Meldung oder None."""
        letzte = None
        while True:
            if self.d is None:
                try:
                    r = os.read(self.fd, 64)
                except BlockingIOError:
                    r = b""
            else:
                r = bytes(self.d.read(64) or b"")
            if not r:
                return letzte
            letzte = r

    def zu(self):
        try:
            os.close(self.fd) if self.d is None else self.d.close()
        except Exception:
            pass


class _HidGeteilt:
    """CM108: PTT und COS am selben Gerät -> nur einmal öffnen."""
    offen = {}
    sperre = threading.Lock()

    @classmethod
    def holen(cls, pfad):
        with cls.sperre:
            h = cls.offen.get(pfad)
            if h is None:
                h = cls.offen[pfad] = _Hid(pfad, "cm108")
                h.nutzer = 0
            h.nutzer += 1
            return h

    @classmethod
    def loslassen(cls, h):
        with cls.sperre:
            h.nutzer -= 1
            if h.nutzer > 0:
                return
            for k in [k for k, v in cls.offen.items() if v is h]:
                del cls.offen[k]
        h.zu()


# ---------------------------------------------------------------- GPIO unter Linux (/dev/gpiochipN)
class _Gpio:
    _HOLEN, _LESEN, _SETZEN = 0xC16CB403, 0xC040B408, 0xC040B409       # GPIO-Zeichengerät, Fassung 1

    def __init__(self, chip, nummer, ausgang, startwert=0, pullup=False):
        import fcntl
        self.ioctl = fcntl.ioctl
        flags = 2 if ausgang else (1 | (32 if pullup else 0))
        anfrage = struct.pack("<64II64s32sIi", nummer, *([0] * 63), flags,
                              bytes([1 if startwert else 0]), b"frn-client", 1, 0)
        fd = os.open(chip or "/dev/gpiochip0", os.O_RDWR)
        try:
            antwort = self.ioctl(fd, self._HOLEN, anfrage)
        finally:
            os.close(fd)
        self.fd = struct.unpack("<i", antwort[-4:])[0]

    def setzen(self, wert):
        self.ioctl(self.fd, self._SETZEN, bytes([1 if wert else 0]) + bytes(63))

    def lesen(self):
        return bool(self.ioctl(self.fd, self._LESEN, bytes(64))[0])

    def zu(self):
        try:
            os.close(self.fd)
        except OSError:
            pass


# ---------------------------------------------------------------- PTT
class PttKeine:
    def setze(self, an):
        pass

    def zu(self):
        pass


class PttPilot:
    """Schaltet den Pilotton der Tonausgabe; gateway.py trägt sie nach dem Öffnen in „aus“ ein."""
    aus = None

    def setze(self, an):
        if self.aus is not None:
            self.aus.pilot_an = bool(an)

    def zu(self):
        self.aus = None


class PttSeriell:
    def __init__(self, port, leitung, umgekehrt, frei="aus"):
        """frei: was die andere der beiden Ausgangsleitungen macht (siehe FREIE_LEITUNG)."""
        self.leitung, self.frei, self.frei_an = leitung, frei, frei == "an"
        self.andere = "DTR" if leitung == "RTS" else "RTS"
        self.umgekehrt = umgekehrt
        aus = {n: umgekehrt if n == leitung else self.frei_an for n in ("RTS", "DTR")}
        self.p = _Port.holen(port, rts=aus["RTS"], dtr=aus["DTR"])
        for n, wert in aus.items():        # falls die Schnittstelle schon offen war
            setattr(self.p.s, n.lower(), wert)

    def setze(self, an):
        setattr(self.p.s, self.leitung.lower(), bool(an) != self.umgekehrt)
        self.p.pruefen()

    def anzeige(self, funk, verbunden):
        an = {"an": True, "funk": funk, "verbunden": verbunden}.get(self.frei, False)
        if an != self.frei_an:
            self.frei_an = an
            setattr(self.p.s, self.andere.lower(), an)

    def zu(self):
        self.p.loslassen()


class PttCm108:
    def __init__(self, pfad, gpio, umgekehrt):
        self.maske = 1 << (gpio - 1)
        self.umgekehrt = umgekehrt
        self.h = _HidGeteilt.holen(pfad)

    def setze(self, an):
        wert = self.maske if bool(an) != self.umgekehrt else 0
        # Report-Nummer, OR0, OR1 = Werte, OR2 = Richtung (1 = Ausgang), OR3
        self.h.schreiben([0, 0, wert, self.maske, 0])

    def zu(self):
        _HidGeteilt.loslassen(self.h)


class PttRelais:
    def __init__(self, port, kanal, umgekehrt):
        self.kanal, self.umgekehrt = kanal, umgekehrt
        self.p = _Port.holen(port, 9600)

    def setze(self, an):
        w = 1 if bool(an) != self.umgekehrt else 0
        self.p.s.write(bytes([0xA0, self.kanal, w, (0xA0 + self.kanal + w) & 0xFF]))

    def zu(self):
        self.p.loslassen()


class PttHidRelais:
    def __init__(self, pfad, kanal, umgekehrt):
        self.kanal, self.umgekehrt = kanal, umgekehrt
        self.h = _Hid(pfad, "hidrelais")

    def setze(self, an):
        self.h.merkmal([0, 0xFF if bool(an) != self.umgekehrt else 0xFD, self.kanal, 0, 0, 0, 0, 0, 0])

    def zu(self):
        self.h.zu()


def cat_befehl(text):
    """„TX;“ -> Bytes. Mit „hex:“ davor als Hexzahlen, z. B. „hex:FE FE 94 E0 1C 00 01 FD“."""
    text = (text or "").strip()
    if text.lower().startswith("hex:"):
        return bytes.fromhex(text[4:].replace(" ", ""))
    return text.replace("\\r", "\r").replace("\\n", "\n").encode("latin-1")


class PttCat:
    def __init__(self, port, baud, vorlage, civ, an, aus):
        if vorlage == "icom":
            adr = int((civ or "94").strip().lower().replace("0x", "").rstrip("h"), 16)
            if not 0 <= adr <= 0xDF:
                raise PttFehler("CI-V-Adresse ungültig")
            self.an, self.aus = (bytes([0xFE, 0xFE, adr, 0xE0, 0x1C, 0x00, w, 0xFD]) for w in (1, 0))
        elif vorlage == "kenwood":
            self.an, self.aus = b"TX;", b"RX;"
        elif vorlage == "yaesu":
            self.an, self.aus = b"TX1;", b"TX0;"
        else:
            self.an, self.aus = cat_befehl(an), cat_befehl(aus)
            if not self.an or not self.aus:
                raise PttFehler("CAT-Befehl für Ein und Aus fehlt")
        self.p = _Port.holen(port, baud)

    def setze(self, an):
        s = self.p.s
        s.reset_input_buffer()             # Antworten des Funkgeräts nicht sammeln
        s.write(self.an if an else self.aus)

    def zu(self):
        self.p.loslassen()


class PttRigctld:
    def __init__(self, adresse):
        host, _, port = (adresse or "127.0.0.1:4532").partition(":")
        self.s = socket.create_connection((host, int(port or 4532)), timeout=2)
        self.s.settimeout(2)

    def setze(self, an):
        self.s.sendall(b"T 1\n" if an else b"T 0\n")
        antwort = b""
        while b"\n" not in antwort:
            d = self.s.recv(200)
            if not d:
                raise PttFehler("rigctld hat die Verbindung beendet")
            antwort += d
        if b"RPRT 0" not in antwort:
            raise PttFehler(f"rigctld meldet: {antwort.decode('latin-1').strip()}")

    def zu(self):
        try:
            self.s.close()
        except OSError:
            pass


class PttGpio:
    def __init__(self, chip, nummer, umgekehrt):
        self.umgekehrt = umgekehrt
        self.g = _Gpio(chip, nummer, True, startwert=umgekehrt)

    def setze(self, an):
        self.g.setzen(bool(an) != self.umgekehrt)

    def zu(self):
        self.g.zu()


def _zahl(e, k, std):
    try:
        return int(float(e.get(k) or std))
    except ValueError:
        return std


def ptt_oeffnen(e):
    """PTT-Ausgang nach den Einstellungen öffnen; danach ist die PTT aus."""
    art = e.get("gw_ptt") or "keine"
    um = e.get("gw_ptt_umgekehrt") == "1"
    port = e.get("gw_ptt_port", "")
    kanal = max(1, _zahl(e, "gw_ptt_kanal", 1))
    if art == "seriell":
        p = PttSeriell(port, e.get("gw_ptt_leitung") or "DTR", um, e.get("gw_frei") or "aus")
    elif art == "pilotton":
        p = PttPilot()
    elif art == "cm108":
        p = PttCm108(e.get("gw_ptt_hid", ""), min(4, _zahl(e, "gw_ptt_gpio", 3)), um)
    elif art == "relais":
        p = PttRelais(port, kanal, um)
    elif art == "hidrelais":
        p = PttHidRelais(e.get("gw_ptt_hid", ""), kanal, um)
    elif art == "cat":
        p = PttCat(port, _zahl(e, "gw_cat_baud", 9600), e.get("gw_cat") or "icom", e.get("gw_civ") or "94",
                   e.get("gw_cat_an", ""), e.get("gw_cat_aus", ""))
    elif art == "rigctld":
        p = PttRigctld(e.get("gw_rigctld", ""))
    elif art == "gpio":
        p = PttGpio(e.get("gw_gpiochip", ""), _zahl(e, "gw_ptt_gpionr", 17), um)
    else:
        return PttKeine()
    try:
        p.setze(False)
    except Exception:
        p.zu()
        raise
    return p


# ---------------------------------------------------------------- COS (ohne VOX)
class CosSeriell:
    def __init__(self, port, leitung, umgekehrt):
        self.p = _Port.holen(port, rts=False, dtr=False)
        self.feld = {"CTS": "cts", "DSR": "dsr", "DCD": "cd", "RI": "ri"}[leitung]
        self.umgekehrt = umgekehrt

    def lesen(self):
        return bool(getattr(self.p.s, self.feld)) != self.umgekehrt

    def zu(self):
        self.p.loslassen()


class CosCm108:
    def __init__(self, pfad, eingang, umgekehrt):
        self.byte, self.maske = {"VOLUP": (0, 1), "VOLDN": (0, 2), "GPIO1": (1, 1), "GPIO2": (1, 2),
                                 "GPIO3": (1, 4), "GPIO4": (1, 8)}[eingang]
        self.umgekehrt = umgekehrt
        self.roh = False                   # der Chip meldet nur Änderungen, also letzten Stand merken
        self.h = _HidGeteilt.holen(pfad)

    def lesen(self):
        r = self.h.lesen()
        if r and len(r) > self.byte:
            if len(r) == 5:                # mit Report-Nummer davor
                r = r[1:]
            self.roh = bool(r[self.byte] & self.maske)
        return self.roh != self.umgekehrt

    def zu(self):
        _HidGeteilt.loslassen(self.h)


class CosGpio:
    def __init__(self, chip, nummer, umgekehrt):
        self.umgekehrt = umgekehrt
        self.g = _Gpio(chip, nummer, False, pullup=umgekehrt)      # nach Masse schaltend: Pull-up an

    def lesen(self):
        return self.g.lesen() != self.umgekehrt

    def zu(self):
        self.g.zu()


def cos_oeffnen(e):
    """COS-Eingang öffnen, None bei VOX und „Aus“."""
    art = e.get("gw_cos") or "vox"
    um = e.get("gw_cos_umgekehrt") == "1"
    if art == "seriell":
        return CosSeriell(e.get("gw_cos_port", ""), e.get("gw_cos_leitung") or "CTS", um)
    if art == "cm108":
        return CosCm108(e.get("gw_cos_hid", ""), e.get("gw_cos_eingang") or "VOLDN", um)
    if art == "gpio":
        return CosGpio(e.get("gw_gpiochip", ""), _zahl(e, "gw_cos_gpionr", 4), um)
    return None


def benutzte_ports(e):
    """Schnittstellen, die der Gateway-Betrieb belegt (dort darf kein Sprechtaster mehr hängen)."""
    if e.get("gateway") != "1":
        return set()
    ports = set()
    if e.get("gw_ptt") in ("seriell", "relais", "cat"):
        ports.add(e.get("gw_ptt_port", ""))
    if e.get("gw_cos") == "seriell":
        ports.add(e.get("gw_cos_port", ""))
    ports.discard("")
    return ports
