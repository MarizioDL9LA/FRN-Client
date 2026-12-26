# -*- coding: utf-8 -*-
# FRN-Client – Gateway-Betrieb: verbindet ein Funkgerät (Soundkarte, PTT, Rauschsperre) mit dem FRN-Raum
# Copyright (C) 2026 Marizio, DL9LA – GPL-3.0-or-later
"""Gateway-Steuerung.

Netz -> Funk:  Ton aus dem Raum geht an die Funk-Soundkarte, dabei wird die PTT gezogen.
               Danach Roger-Piep, Haltezeit, PTT aus.
Funk -> Netz:  Geht die Rauschsperre auf (COS oder VOX), wird im Raum gesendet.
               Danach Quittungston auf Funk.

Alles läuft in einem eigenen Faden mit 20-ms-Takt. Hängt die Oberfläche, arbeitet das Gateway
weiter; geht hier etwas schief, wird zuerst die PTT ausgeschaltet.

melde(art, daten) meldet an die Oberfläche:
  gw_zustand  (cos, ptt, bereit)     gw_pegel  dB vom Funkgerät
  gw_tx       True/False: Funk wird gerade ins Netz gesendet
  gw_info     Text für das Ereignisprotokoll      gw_fehler  Text für Chat und Protokoll
"""
import array
import collections
import math
import os
import threading
import time

import ptt_ausgang
import toene as toene_modul


def _ton():
    """Tonbaustein erst bei Bedarf laden: fehlt PortAudio, soll der Client trotzdem starten."""
    import ton_ausgabe
    return ton_ausgabe
from gsm_codec import Dekoder, Enkoder

RATE = 8000
PAKET = 3200                       # Bytes je FRN-Tonpaket (200 ms)
TAKT = 0.02
NETZ_ENDE = 0.8                    # so lange kein Tonpaket = Durchgang vorbei
NETZ_PUFFER = 0.6                  # so viel sammelt die Tonausgabe von selbst vor dem Abspielen
SENDEZEIT_MAX = 180                # Funk -> Netz, wie beim Sprechen am PC

STANDARD = {
    "gateway": "0", "gw_band": "", "gw_eingabe": "", "gw_ausgabe": "",
    "gw_ein_pegel": "1", "gw_aus_pegel": "1", "gw_hochpass": "1", "gw_agc_ein": "0", "gw_agc_aus": "0",
    "gw_ptt": "keine", "gw_ptt_leitung": "DTR", "gw_ptt_umgekehrt": "0", "gw_frei": "aus", "gw_pilot_links": "0",
    "gw_ptt_gpio": "3", "gw_ptt_kanal": "1",
    "gw_cos": "vox", "gw_cos_umgekehrt": "0", "gw_vox_schwelle": "-35", "gw_vox_nachlauf": "800",
    "gw_vorlauf": "300", "gw_haltezeit": "500", "gw_max_senden": "240", "gw_abfall": "400",
    "gw_oeffnen": "100", "gw_schliessen": "300", "gw_kanal_frei": "1", "gw_mithoeren": "1",
    "gw_ton_quittung": "1", "gw_ton_leerer_raum": "1", "gw_ton_roger": "1", "gw_ton_abgelehnt": "1",
    "gw_ton_keine_verbindung": "1", "gw_ton_verbunden": "0", "gw_ton_beginn": "0", "gw_netz_beginn": "0", "gw_netz_ende": "0", "gw_ton_getrennt": "0",
    "gw_stundenansage": "0", "gw_kennung": "aus", "gw_kennung_min": "10", "gw_kennung_datei": "", "gw_kennung_ordner": "",
    "gw_pause": "0", "gw_start_sperre": "0", "gw_dtmf": "0", "gw_dtmf_befehle": "", "gw_antwort": "",
}
TOENE = [("quittung", "Quittungston nach jedem Durchgang vom Funk"),
         ("leerer_raum", "Quittung bei leerem Raum (niemand hört zu)"),
         ("roger", "Roger-Piep nach jedem Durchgang aus dem Netz"),
         ("abgelehnt", "Abgelehnt (Raum war belegt oder Senden gesperrt)"),
         ("keine_verbindung", "Keine Verbindung zum Server"),
         ("verbunden", "Verbunden"), ("getrennt", "Getrennt"),
         ("beginn", "Kurzer Ton am Anfang jeder Sendung auf Funk")]
BEGINN = [(1000, 60), (0, 30), (1300, 60)]             # Funk: Anfang einer Sendung
NETZ_BEGINN, NETZ_SCHLUSS = [(1200, 80)], [(1400, 70), (0, 40), (1000, 70)]
DTMF_ZEIT = 15                                         # so lange darf das Eintippen eines Codes dauern


def zahl(e, k):
    try:
        return float(str(e.get(k) or STANDARD.get(k) or 0).replace(",", "."))
    except ValueError:
        return float(STANDARD.get(k) or 0)


def an(e, k):
    return (e.get(k) or STANDARD.get(k)) == "1"


# ---------------------------------------------------------------- Tonbearbeitung
class Hochpass:
    """Hochpass 300 Hz, 4. Ordnung: nimmt CTCSS-Töne, Brummen und Rumpeln aus dem Ton."""

    def __init__(self, f=300.0):
        self.stufen = []
        for q in (0.5412, 1.3066):                     # Butterworth
            w = 2 * math.pi * f / RATE
            al = math.sin(w) / (2 * q)
            c = math.cos(w)
            a0 = 1 + al
            b = (1 + c) / 2 / a0
            self.stufen.append([b, -2 * b, b, -2 * c / a0, (1 - al) / a0, 0.0, 0.0])

    def __call__(self, a):
        werte = a
        for s in self.stufen:
            b0, b1, b2, a1, a2, z1, z2 = s
            aus = []
            for x in werte:
                y = b0 * x + z1
                z1 = b1 * x - a1 * y + z2
                z2 = b2 * x - a2 * y
                aus.append(y)
            s[5], s[6] = z1, z2
            werte = aus
        return array.array("h", [32767 if y > 32767 else -32768 if y < -32768 else int(y) for y in werte])


class Agc:
    """Einfache Lautstärke-Automatik: regelt auf gleichmäßige Spitzen, Pausen werden nicht hochgezogen."""
    ZIEL, MAX, STILLE = 14000, 8.0, 400

    def __init__(self):
        self.v = 1.0

    def __call__(self, a):
        block = 160
        for i in range(0, len(a), block):
            st = a[i:i + block]
            spitze = max(max(st), -min(st))
            alt = self.v
            if spitze > self.STILLE:
                soll = min(self.MAX, self.ZIEL / spitze)
                self.v += (soll - self.v) * (0.6 if soll < self.v else 0.04)
            n = len(st)
            for j in range(n):
                w = int(st[j] * (alt + (self.v - alt) * j / n))
                a[i + j] = 32767 if w > 32767 else -32768 if w < -32768 else w
        return a


def auf_8000(pcm, rate, kanaele):
    """Tondatei auf 8000 Hz mono umrechnen."""
    a = array.array("h", pcm)
    if kanaele > 1:
        a = array.array("h", [sum(a[i:i + kanaele]) // kanaele for i in range(0, len(a) - kanaele + 1, kanaele)])
    if rate == RATE or not a:
        return a.tobytes()
    n = int(len(a) * RATE / rate)
    s = rate / RATE
    aus = array.array("h")
    if s > 1:                                          # Mittelwert je Schritt, wirkt als Tiefpass
        for i in range(n):
            st = a[int(i * s):max(int(i * s) + 1, int((i + 1) * s))]
            aus.append(sum(st) // len(st))
    else:
        for i in range(n):
            p = i * s
            k = int(p)
            b = a[min(k + 1, len(a) - 1)]
            aus.append(int(a[k] + (b - a[k]) * (p - k)))
    return aus.tobytes()


class Dtmf:
    """Erkennt DTMF-Töne im Empfangston (Goertzel-Filter). Aufruf liefert die neu erkannten Zeichen."""
    ZEILEN, SPALTEN = (697, 770, 852, 941), (1209, 1336, 1477, 1633)
    TASTEN = ("123A", "456B", "789C", "*0#D")
    BLOCK = 205

    def __init__(self):
        self.k = [2 * math.cos(2 * math.pi * f / RATE) for f in self.ZEILEN + self.SPALTEN]
        self.rest = array.array("h")
        self.letztes, self.anzahl, self.pause = "", 0, 2

    def _zeichen(self, b):
        energie = sum(x * x for x in b)
        if energie < self.BLOCK * 300 * 300:
            return ""
        p = []
        for k in self.k:
            s1 = s2 = 0.0
            for x in b:
                s1, s2 = x + k * s1 - s2, s1
            p.append(2 * (s1 * s1 + s2 * s2 - k * s1 * s2) / (self.BLOCK * energie))
        z, s = max(range(4), key=lambda i: p[i]), max(range(4), key=lambda i: p[4 + i])
        pz, ps = p[z], p[4 + s]
        if pz + ps < 0.6 or not 0.1 < pz / ps < 10:    # reiner Zweiton, sonst ist es Sprache
            return ""
        if any(p[i] > pz / 5 for i in range(4) if i != z) or any(p[4 + i] > ps / 5 for i in range(4) if i != s):
            return ""
        return self.TASTEN[z][s]

    def __call__(self, a):
        self.rest.extend(a)
        aus = ""
        while len(self.rest) >= self.BLOCK:
            c = self._zeichen(self.rest[:self.BLOCK])
            del self.rest[:self.BLOCK]
            self.anzahl = self.anzahl + 1 if c == self.letztes else 1
            self.letztes = c
            if not c:
                self.pause = self.anzahl
            elif self.anzahl == 2 and self.pause:      # zwei Blöcke gleich, davor eine Pause
                aus += c
                self.pause = 0
        return aus


def dtmf_befehle(text):
    """„*01#=Raum“ oder „*02#=server:port/Raum“, einer je Zeile -> {Code: (Server oder "", Raum)}."""
    aus = {}
    for z in (text or "").replace(";", "\n").splitlines():
        code, _, ziel = z.partition("=")
        code, ziel = "".join(code.split()).upper(), ziel.strip()
        if not code or not ziel or set(code) - set("0123456789ABCD*#"):
            continue
        server, strich, raum = ziel.partition("/")
        aus[code] = (server.strip(), raum.strip()) if strich and ":" in server else ("", ziel)
    return {c: z for c, z in aus.items() if z[1]}


MORSE = {"A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....",
         "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---", "P": ".--.",
         "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
         "Y": "-.--", "Z": "--..", "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
         "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.", "/": "-..-."}


def morse(text, hz=800, wpm=18, laut=8000):
    punkt = int(RATE * 1.2 / wpm)
    aus = array.array("h")

    def ton(n):
        for i in range(n):
            h = min(1.0, i / 40, (n - i) / 40)
            aus.append(int(laut * h * math.sin(2 * math.pi * hz * i / RATE)))
    for z in text.upper():
        if z == " ":
            aus.extend([0] * punkt * 4)
        for m in MORSE.get(z, ""):
            ton(punkt * (3 if m == "-" else 1))
            aus.extend([0] * punkt)
        aus.extend([0] * punkt * 2)
    return aus.tobytes()


def pruefton(sekunden=3.0, hz=1000, laut=12000):
    n = int(RATE * sekunden)
    return array.array("h", [int(laut * math.sin(2 * math.pi * hz * i / RATE)) for i in range(n)]).tobytes()


# ---------------------------------------------------------------- Gateway
class Gateway(threading.Thread):
    def __init__(self, e, melde, toene, client=lambda: None, sendet_pc=lambda: False):
        """e: Einstellungen; toene: toene.Toene (für die Tondateien); client(): FrnClient oder None;
        sendet_pc(): True, solange am PC jemand spricht."""
        super().__init__(daemon=True, name="gateway")
        self.e = dict(STANDARD, **e)
        self.melde, self.toene = melde, toene
        self.hole_client, self.sendet_pc = client, sendet_pc
        self.status = 0                                # 0 QRV, 1 QRL (nur hören), 2 QRT (völlig still)
        self.halt = threading.Event()
        self.sperre = threading.RLock()
        e = self.e
        self.vorlauf = zahl(e, "gw_vorlauf") / 1000
        self.haltezeit = zahl(e, "gw_haltezeit") / 1000
        self.abfall = zahl(e, "gw_abfall") / 1000
        self.max_senden = max(10, zahl(e, "gw_max_senden"))
        self.zeit_auf = zahl(e, "gw_oeffnen") / 1000
        self.zeit_zu = zahl(e, "gw_schliessen") / 1000
        self.cos_art = e.get("gw_cos") or "vox"
        self.vox_schwelle = zahl(e, "gw_vox_schwelle")
        self.vox_nachlauf = zahl(e, "gw_vox_nachlauf") / 1000
        # Geräte
        self.ptt = self.cos = self.aus = self.ein = None
        self._naechster_versuch = 0.0
        self._geprueft = 0.0
        self._fehler_gemeldet = ""
        # Netz -> Funk
        self.dekoder = None
        self.netz = bytearray()                        # wartet auf PTT und Vorlauf
        self.letztes_netz = 0.0
        self.durchgang = False                         # Durchgang aus dem Netz läuft
        self.schlange = collections.deque()            # Töne/Ansagen (PCM 8000 Hz)
        self.ton_rest = b""
        self.ptt_an = False
        self.ptt_seit = 0.0
        self.sende_seit = 0.0
        self.sprecher_nr = 0
        self.ptt_ende = 0.0                            # Zeitpunkt des letzten Abschaltens
        self.leer_seit = None
        self.zeitsperre = False                        # Sendezeit überschritten: erst Pause abwarten
        # Funk -> Netz
        self.vorrat = collections.deque(maxlen=25)     # letzter Ton vor dem Öffnen (damit nichts fehlt)
        self.funk = bytearray()
        self.zustand = "ruhe"                          # ruhe, frage, senden, warten_zu
        self.nach_zu = None                            # Ton, der nach dem Schließen kommt
        self.t0 = 0.0
        self.enk = None
        self.cos_offen = False
        self.cos_roh = False
        self.cos_wechsel = 0.0
        self.letzter_laut = 0.0
        self.letzter_block = 0.0
        self.pegel = -90.0
        self.kennung_zuletzt = time.monotonic()
        self.kennung_faellig = False
        self._alt = None
        self._pegel_gemeldet = 0.0
        self.hp_ein = Hochpass() if an(e, "gw_hochpass") else None
        self.hp_aus = Hochpass() if an(e, "gw_hochpass") else None
        self.agc_ein = Agc() if an(e, "gw_agc_ein") else None
        self.agc_aus = Agc() if an(e, "gw_agc_aus") else None
        self.v_ein = zahl(e, "gw_ein_pegel")
        self.pause = zahl(e, "gw_pause") / 1000
        self.empfang_ende = 0.0                        # Rauschsperre zuletzt geschlossen
        self.empfang_ab = 0.0                          # nach dem Start erst ab dann auf den Empfänger hören
        self.beginn_offen = False
        self.ordner_nr = 0
        self.befehle = dtmf_befehle(e.get("gw_dtmf_befehle")) if an(e, "gw_dtmf") else {}
        self.dtmf = Dtmf() if self.befehle else None
        self.dtmf_text, self.dtmf_seit, self.dtmf_ziel = "", 0.0, None

    # ------------------------------------------------ von außen
    def netz_paket(self, gsm, nr=0):
        """Tonpaket aus dem Raum (läuft im Netz-Faden). nr: Nummer des Sprechers."""
        if self.status == 2:
            return None
        jetzt = time.monotonic()
        with self.sperre:
            if self.dekoder is None or jetzt - self.letztes_netz > NETZ_ENDE:
                self.dekoder = Dekoder()
                self.sende_seit = jetzt                # Sendezeit zählt je Durchgang
            elif nr != self.sprecher_nr:
                self.sende_seit = jetzt
            self.sprecher_nr = nr
            pcm = self.dekoder.paket(gsm)
        self.netz_ton(pcm)
        return pcm

    def netz_ton(self, pcm):
        """Ton Richtung Funk: aus dem Raum oder vom Mikrofon am PC."""
        if self.status == 2:
            return
        a = array.array("h", pcm)
        with self.sperre:
            if self.hp_aus:
                a = self.hp_aus(a)
            if self.agc_aus:
                a = self.agc_aus(a)
            self.letztes_netz = time.monotonic()
            self.netz += a.tobytes()
            del self.netz[:-5 * 2 * RATE]              # höchstens 5 s aufheben

    def spiele(self, art, immer=False):
        """Signalton aus dem Reiter „Töne“ auf Funk ausgeben."""
        if self.status == 2 or not (immer or an(self.e, "gw_ton_" + art)):
            return
        try:
            pcm, rate, kan = self.toene._daten(art)
        except Exception:
            return
        self.spiele_pcm(auf_8000(self._leiser(pcm), rate, kan))

    def spiele_datei(self, pfad):
        if self.status == 2:
            return False
        try:
            pcm, rate, kan = self.toene._daten(("datei", pfad))
            self.spiele_pcm(auf_8000(pcm, rate, kan))
            return True
        except Exception as f:
            self.melde("gw_info", f"Tondatei nicht lesbar: {f}")
            return False

    def spiele_pcm(self, pcm):
        self.schlange.append(pcm)

    def _leiser(self, pcm):
        try:
            v = float(self.e.get("ton_lautstaerke", "0.6") or 0.6)
        except ValueError:
            v = 0.6
        return array.array("h", [max(-32768, min(32767, int(w * v))) for w in array.array("h", pcm)]).tobytes()

    def setze_status(self, status):
        self.status = status
        if status == 2:                                # QRT: sofort still, PTT weg
            self._still()

    def _still(self):
        self.schlange.clear()
        with self.sperre:
            self.netz.clear()
            self.ton_rest = b""
            self.durchgang = False
            if self.aus:
                with self.aus.sperre:
                    self.aus.puffer.clear()

    def stopp(self, warten=3):
        self.halt.set()
        if self.is_alive() and threading.current_thread() is not self:
            self.join(warten)

    # ------------------------------------------------ Geräte
    def _oeffnen(self):
        e = self.e
        try:
            self.ptt = ptt_ausgang.ptt_oeffnen(e)
            self.cos = ptt_ausgang.cos_oeffnen(e)
            pilot = e.get("gw_ptt") == "pilotton"
            self.aus = _ton().TonAusgabe(e.get("gw_ausgabe") or None, zahl(e, "gw_aus_pegel"), pilot,
                                           an(e, "gw_pilot_links"))
            if pilot:
                self.ptt.aus = self.aus
            self.letzter_block = time.monotonic()
            self.empfang_ab = self.letzter_block + zahl(e, "gw_start_sperre") / 1000
            if self.cos_art != "aus":
                self.ein = _ton().eingabe_oeffnen(e.get("gw_eingabe") or None, 400, self._vom_funk)
        except Exception as f:
            self._schliessen()
            self._naechster_versuch = time.monotonic() + 5
            if str(f) != self._fehler_gemeldet:        # denselben Fehler nicht alle 5 s melden
                self._fehler_gemeldet = str(f)
                self.melde("gw_fehler", f"Gateway: {f}. Neuer Versuch alle 5 Sekunden.")
            return False
        self._fehler_gemeldet = ""
        self.melde("gw_info", "Gateway bereit")
        return True

    def _schliessen(self):
        if self.ptt:
            try:
                self.ptt.setze(False)
            except Exception:
                pass
        if self.ptt_an:
            self.ptt_ende = time.monotonic()
        self.ptt_an = False
        for g in (self.ptt, self.cos):
            if g:
                try:
                    g.zu()
                except Exception:
                    pass
        self.ptt = self.cos = None
        if self.ein:
            _ton().schliessen(self.ein)
        if self.aus:
            self.aus.schliessen()
        self.ein = self.aus = None

    def _vom_funk(self, pcm):
        """Rückruf der Soundkarte: Ton vom Funkgerät, 8000 Hz."""
        jetzt = time.monotonic()
        self.letzter_block = jetzt
        a = array.array("h", pcm)
        if not a:
            return
        if self.hp_ein:
            a = self.hp_ein(a)
        if self.v_ein != 1.0:
            a = array.array("h", _ton().verstaerken(a.tobytes(), self.v_ein)[0])
        spitze = max(1, max(a), -min(a))
        self.pegel = 20 * math.log10(spitze / 32768)
        if self.pegel >= self.vox_schwelle:
            self.letzter_laut = jetzt
        if self.dtmf and self.status != 2 and not self.ptt_an and (self.cos_roh or self.cos_offen):
            self._dtmf_auswerten(self.dtmf(a), jetzt)
        if self.agc_ein:
            a = self.agc_ein(a)
        with self.sperre:
            if self.zustand in ("frage", "senden"):
                self.funk += a.tobytes()
            else:
                self.vorrat.append((jetzt, a.tobytes()))

    def _dtmf_auswerten(self, neu, jetzt):
        for z in neu:
            if jetzt - self.dtmf_seit > DTMF_ZEIT:
                self.dtmf_text = ""
            if not self.dtmf_text:
                self.dtmf_seit = jetzt
            self.dtmf_text = (self.dtmf_text + z)[-32:]
            for code in sorted(self.befehle, key=len, reverse=True):
                if self.dtmf_text.endswith(code):
                    self.dtmf_ziel, self.dtmf_text = (code,) + self.befehle[code], ""
                    break

    # ------------------------------------------------ Hauptschleife
    def run(self):
        try:
            while not self.halt.wait(TAKT):
                jetzt = time.monotonic()
                if self.aus is None:
                    if jetzt >= self._naechster_versuch:
                        self._oeffnen()
                    self._zustand_melden()
                    continue
                try:
                    self._geraete_pruefen(jetzt)
                    self._cos_auswerten(jetzt)
                    self._funk_ins_netz(jetzt)
                    self._netz_auf_funk(jetzt)
                    if hasattr(self.ptt, "anzeige"):
                        c = self.hole_client()
                        self.ptt.anzeige(self.zustand == "senden", bool(c and c.lauf))
                    if self.dtmf_ziel and self.zustand == "ruhe" and not self.cos_offen:
                        ziel, self.dtmf_ziel = self.dtmf_ziel, None
                        self.melde("gw_dtmf", ziel)    # wechselt erst, wenn der Durchgang zu Ende ist
                except Exception as f:                 # Adapter abgezogen, Soundkarte weg …
                    self._senden_beenden()
                    self._schliessen()
                    self._naechster_versuch = jetzt + 5
                    self._fehler_gemeldet = str(f)
                    self.melde("gw_fehler", f"Gateway: {f}. Neuer Versuch alle 5 Sekunden.")
                self._zustand_melden()
        finally:
            self._senden_beenden()
            self._schliessen()

    def _geraete_pruefen(self, jetzt):
        if jetzt - self._geprueft < 1:
            return
        self._geprueft = jetzt
        for g in (self.ptt, self.cos):
            p = getattr(g, "p", None)
            if p is not None:
                p.pruefen()
        if self.ein is not None and jetzt - self.letzter_block > 4:
            raise RuntimeError("Die Soundkarte liefert keinen Ton mehr")

    def _zustand_melden(self):
        z = (self.cos_offen, self.ptt_an, self.aus is not None)
        if z != self._alt:
            self._alt = z
            self.melde("gw_zustand", z)
        jetzt = time.monotonic()
        if self.aus is not None and jetzt - self._pegel_gemeldet > 0.1:
            self._pegel_gemeldet = jetzt
            self.melde("gw_pegel", self.pegel)

    def _cos_auswerten(self, jetzt):
        if self.cos_art == "aus":
            return
        if self.cos is not None:
            roh = self.cos.lesen()
        else:
            roh = jetzt - self.letzter_laut < self.vox_nachlauf and self.letzter_laut > 0
        # Während wir selbst senden und kurz danach zählt der Empfänger nicht (Rauschfahne, Rückkopplung)
        if self.ptt_an or jetzt - self.ptt_ende < self.abfall or jetzt < self.empfang_ab:
            roh = False
            self.letzter_laut = 0.0
        if roh != self.cos_roh:
            self.cos_roh, self.cos_wechsel = roh, jetzt
        zu = self.zeit_zu if self.cos is not None else 0   # VOX hat schon ihren eigenen Nachlauf
        if self.cos_roh != self.cos_offen and \
                jetzt - self.cos_wechsel >= (self.zeit_auf if self.cos_roh else zu):
            self.cos_offen = self.cos_roh
            if not self.cos_offen:
                self.empfang_ende = jetzt

    # ------------------------------------------------ Funk -> Netz
    def _funk_ins_netz(self, jetzt):
        c = self.hole_client()
        verbunden = bool(c and c.lauf)
        if self.zustand == "ruhe":
            if not self.cos_offen or self.ptt_an:
                return
            if self.status != 0:                       # QRL/QRT: nichts ins Netz
                self.zustand, self.nach_zu = "warten_zu", None
            elif not verbunden:
                self.zustand, self.nach_zu = "warten_zu", "keine_verbindung"
            elif self.sendet_pc() or jetzt - self.letztes_netz < NETZ_ENDE:
                self.zustand, self.nach_zu = "warten_zu", "abgelehnt"
            else:
                self.client = c
                with self.sperre:                      # Ton seit dem Öffnen (und etwas davor) mitnehmen
                    ab = self.cos_wechsel - 0.15
                    self.funk = bytearray(b"".join(p for t, p in self.vorrat if t >= ab))
                    if an(self.e, "gw_netz_beginn"):
                        self.funk[:0] = self._piep(NETZ_BEGINN)
                    self.vorrat.clear()
                    self.zustand = "frage"
                self.t0 = jetzt
                self.enk = Enkoder()
                try:
                    c.senden_start()
                except OSError:
                    self.zustand, self.nach_zu = "warten_zu", "keine_verbindung"
        elif self.zustand == "frage":
            if self.client.sendeerlaubnis.is_set():
                self.zustand, self.t0 = "senden", jetzt
                self.melde("gw_tx", True)
            elif not self.client.lauf:
                self.zustand, self.nach_zu = "warten_zu", "keine_verbindung"
            elif jetzt - self.t0 > 3:
                self._rx0()
                self.zustand, self.nach_zu = "warten_zu", "abgelehnt"
        elif self.zustand == "senden":
            schluss = None
            if not self.client.lauf:
                schluss = "keine_verbindung"
            elif self.status != 0:
                schluss = ""
            elif jetzt - self.t0 > SENDEZEIT_MAX:
                schluss = "abgelehnt"
                self.melde("gw_info", "Sendezeit von 3 Minuten erreicht, Durchgang vom Funk beendet.")
            elif not self.cos_offen:
                schluss = "leerer_raum" if len(self.client.teilnehmer) <= 1 else "quittung"
            with self.sperre:
                if schluss in ("quittung", "leerer_raum") and an(self.e, "gw_netz_ende"):
                    self.funk += self._piep(NETZ_SCHLUSS)
                if schluss is not None and self.funk:
                    self.funk += bytes(-len(self.funk) % PAKET)    # letztes Paket mit Stille auffüllen
                pakete = [bytes(self.funk[i:i + PAKET]) for i in range(0, len(self.funk) - PAKET + 1, PAKET)]
                del self.funk[:len(pakete) * PAKET]
            try:
                if self.client.lauf:
                    for p in pakete:
                        self.client.sende_ton(self.enk.paket(p))
            except OSError:
                schluss = "keine_verbindung"
            if schluss is not None:
                self._senden_beenden()
                self.zustand, self.nach_zu = "warten_zu", schluss or None
        elif self.zustand == "warten_zu" and not self.cos_offen:
            self.zustand = "ruhe"
            with self.sperre:
                self.funk.clear()
                self.vorrat.clear()
            if self.nach_zu:
                self.spiele(self.nach_zu)
            self.nach_zu = None

    def _rx0(self):
        try:
            if self.client.lauf:
                self.client.senden_ende()
        except OSError:
            pass

    def _senden_beenden(self):
        if self.zustand in ("frage", "senden"):
            war = self.zustand
            self._rx0()
            self.zustand = "ruhe"
            if war == "senden":
                self.melde("gw_tx", False)

    # ------------------------------------------------ Netz -> Funk
    def _netz_auf_funk(self, jetzt):
        aus = self.aus
        netz_da = jetzt - self.letztes_netz < NETZ_ENDE
        self._kennung(jetzt, netz_da)
        with self.sperre:
            arbeit = bool(self.netz or self.schlange or self.ton_rest)
        if self.status == 2:                           # QRT: PTT sofort aus
            if self.ptt_an:
                self._still()
                self._ptt_aus(jetzt)
            return
        if self.zeitsperre:                            # nach Zeitüberschreitung erst eine Pause abwarten
            self._still()
            if not netz_da:
                self.zeitsperre = False
            return
        if not self.ptt_an:
            if not arbeit:
                return
            if self.zustand in ("frage", "senden") or (an(self.e, "gw_kanal_frei") and self.cos_roh):
                with self.sperre:                      # Kanal belegt: nur die letzten 0,6 s aufheben
                    del self.netz[:-int(NETZ_PUFFER * RATE) * 2]
                return
            if jetzt - self.empfang_ende < self.pause:
                return
            self.beginn_offen = netz_da and an(self.e, "gw_ton_beginn")
            self.ptt.setze(True)
            self.ptt_an, self.ptt_seit, self.leer_seit = True, jetzt, None
            aus.neuer_durchgang()
            if self.vorrat:
                self.vorrat.clear()
        if jetzt - max(self.ptt_seit, self.sende_seit) > self.max_senden:
            self.melde("gw_fehler", f"Gateway: Funkgerät nach {int(self.max_senden)} Sekunden Dauersenden abgeschaltet.")
            self._still()
            self._ptt_aus(jetzt)
            self.zeitsperre = True
            return
        # Ton aus dem Netz: die Tonausgabe sammelt selbst 0,6 s, deshalb nur den Rest des Vorlaufs abwarten
        if self.netz and jetzt - self.ptt_seit >= self.vorlauf - NETZ_PUFFER:
            with self.sperre:
                pcm = bytes(self.netz)
                self.netz.clear()
            self.durchgang = True
            if self.beginn_offen:
                self.beginn_offen = False
                pcm = self._piep(BEGINN) + pcm
            aus.spiele(pcm)
        with aus.sperre:
            offen = len(aus.puffer)
        if not netz_da and not self.netz:
            if offen and not aus.laeuft_ton:           # kurzer Rest: nicht im Puffer liegen lassen
                self._anstossen(aus)
            if self.durchgang and not offen:
                self.durchgang = False
                self.spiele("roger")
            if not self.durchgang and jetzt - self.ptt_seit >= self.vorlauf and offen < RATE:
                if not self.ton_rest and self.schlange:
                    self.ton_rest = self.schlange.popleft()
                if self.ton_rest:                      # Ansagen in Stücken nachlegen (je 0,5 s)
                    aus.spiele(self.ton_rest[:RATE])
                    self.ton_rest = self.ton_rest[RATE:]
                    self._anstossen(aus)
                    offen = 1
        if offen or self.netz or netz_da or self.schlange or self.ton_rest:
            self.leer_seit = None
            return
        if self.leer_seit is None:
            self.leer_seit = jetzt
        # Puffer leer: warten, bis die Soundkarte fertig gespielt hat, dann Haltezeit
        if jetzt - self.leer_seit >= self._verzug() + self.haltezeit:
            self._ptt_aus(jetzt)

    def _piep(self, muster):
        pcm, rate, kan = toene_modul.eingebaut(muster)
        return auf_8000(self._leiser(pcm), rate, kan)

    def _verzug(self):
        try:
            return min(1.0, float(self.aus.stream.latency)) + 0.08
        except Exception:
            return 0.3

    @staticmethod
    def _anstossen(aus):
        with aus.sperre:
            aus._schwelle = min(aus._schwelle, len(aus.puffer))

    def _ptt_aus(self, jetzt):
        self.ptt_an, self.ptt_ende = False, jetzt
        self.ptt.setze(False)

    def _kennung(self, jetzt, netz_da):
        art = self.e.get("gw_kennung") or "aus"
        if art == "aus" or self.status == 2:
            return
        if jetzt - self.kennung_zuletzt >= max(1, zahl(self.e, "gw_kennung_min")) * 60:
            self.kennung_zuletzt, self.kennung_faellig = jetzt, True
        if not self.kennung_faellig or netz_da or self.cos_roh or self.zustand != "ruhe" or \
                (self.ptt_an and self.leer_seit is None):
            return
        self.kennung_faellig = False
        if art == "morse":
            ruf = (self.e.get("rufzeichen") or "").partition(",")[0].strip()
            if ruf:
                self.spiele_pcm(morse(ruf))
        elif art == "ordner":
            dateien = toene_modul.wav_dateien(self.e.get("gw_kennung_ordner") or "")
            if dateien:
                name = dateien[self.ordner_nr % len(dateien)]
                self.ordner_nr += 1
                self.spiele_datei(os.path.join(self.e["gw_kennung_ordner"], name))
        elif self.e.get("gw_kennung_datei"):
            self.spiele_datei(self.e["gw_kennung_datei"])
