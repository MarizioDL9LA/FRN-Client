"""
Lautsprecher-Ausgabe fuer FRN-Ton (8000 Hz, mono, 16 Bit).

Tonpakete kommen ungleichmaessig ueber das Internet. Deshalb sammelt ein
kleiner Puffer zuerst etwas Ton (Vorlauf), bevor abgespielt wird.
Fehlt mitten im Durchgang Ton, wird weich aus- und wieder eingeblendet
(kein Knacken) und kurz neu gepuffert. Benutzt "sounddevice" (PortAudio).
"""

import array
import math
import os
import sys
import threading

import sounddevice as sd

RATE = 8000
BLOCK = 640                      # 80 ms je Rueckruf (weniger empfindlich, wenn Python kurz beschaeftigt ist)
VORLAUF_PAKETE = 3               # 0,6 s sammeln, bevor es losgeht
NACHLAUF_PAKETE = 1              # nach einer Luecke 0,2 s sammeln
PAKET_BYTES = 3200               # 1600 Abtastwerte * 2 Byte
BLENDE = 48                      # 6 ms weich aus-/einblenden
GRENZE = 26000                   # ab hier Spitzen weich begrenzen statt hart abschneiden


# Unter Linux (ALSA/PulseAudio/PipeWire, besonders in virtuellen Maschinen) laufen 8000 Hz oft
# abgehackt oder das Mikrofon laesst sich gar nicht oeffnen. Dort arbeitet das Tongeraet mit
# 48000 Hz und wir rechnen selbst um (Faktor 6).
# Unter Linux wird immer ALSA benutzt (mit Geraeteauswahl). Nur wenn sich das gewaehlte
# Standardgeraet ueber ALSA gar nicht oeffnen laesst, wird PulseAudio/PipeWire versucht.
PULSE = False
if sys.platform.startswith("linux") and not os.environ.get("FRN_KEIN_PULSE"):
    try:
        import ton_pulse
        PULSE = ton_pulse.verfuegbar()
    except Exception:
        PULSE = False
RawOutputStream, RawInputStream = sd.RawOutputStream, sd.RawInputStream
GERAETE_RATE = RATE
FAKTOR = GERAETE_RATE // RATE
TONWEG = ("ALSA (Ersatz: 48000 Hz" + (", PulseAudio/PipeWire)" if PULSE else ")")) \
    if sys.platform.startswith("linux") else "PortAudio"
LINUX = sys.platform.startswith("linux")


GERAETE_SPERRE = threading.Lock()        # Töne spielen nicht, während die Geräteliste neu gelesen wird


def neu_einlesen():
    """Geräteliste von PortAudio neu lesen. PortAudio merkt sich die Geräte beim Programmstart;
    war das Standardgerät da noch nicht bereit oder hat Windows es inzwischen gewechselt,
    lässt es sich sonst bis zum Neustart nicht mehr öffnen. Nur aufrufen, wenn kein Tonstrom offen ist."""
    with GERAETE_SPERRE:
        try:
            sd._terminate()
            sd._initialize()
        except Exception:
            pass


def _wege(geraet):
    """Moegliche Wege fuer ein Geraet, bester zuerst: (Ausgabeklasse, Eingabeklasse, Geraeterate).
    Unter Linux zuerst ALSA mit 8000 Hz (dann rechnet ALSA/PipeWire mit gutem Filter um, Klang wie
    Mac/Windows); geht das nicht, ALSA mit 48000 Hz und eigener Umrechnung; zuletzt PulseAudio."""
    wege = [(sd.RawOutputStream, sd.RawInputStream, RATE),
            (sd.RawOutputStream, sd.RawInputStream, 48000)]   # Ersatz, falls ein Gerät 8000 Hz ablehnt
    if LINUX:
        if PULSE and not geraet:
            wege.append((ton_pulse.RawOutputStream, ton_pulse.RawInputStream, RATE))
    return wege


def strom_art(geraet):
    return _wege(geraet)[0]


def _mit_ersatz(oeffnen, geraet):
    """Der Reihe nach versuchen, bis sich das Geraet oeffnen laesst."""
    fehler = None
    for art in _wege(geraet):
        try:
            return oeffnen(art)
        except Exception as e:
            fehler = fehler or e
    raise fehler


def schliessen(stream, warten=2):
    """Tonstrom schliessen, ohne dass das Programm haengen bleibt (abort statt stop)."""
    def zu():
        try:
            (getattr(stream, "abort", None) or stream.stop)()
        except Exception:
            pass
        try:
            stream.close()
        except Exception:
            pass
    t = threading.Thread(target=zu, daemon=True)
    t.start()
    t.join(warten)
    return not t.is_alive()


def eingabe_oeffnen(geraet, block8, callback):
    """Mikrofon oeffnen. callback bekommt fertige 8000-Hz-Bytes. -> Stream"""
    def oeffnen(art):
        _, Ein, rate = art
        f = rate // RATE
        runter = Runterrechner(f)

        def rueck(daten, frames, zeit, status):
            callback(runter(bytes(daten)))

        # Linux: Blockgroesse dem Treiber ueberlassen (feste grosse Bloecke blieben mit
        # PipeWire-ALSA in VMs stecken); der Aufrufer sammelt selbst zu Paketen.
        s = Ein(samplerate=rate, channels=1, dtype="int16", blocksize=0 if LINUX else block8 * f,
                device=geraet, latency=None, callback=rueck)
        s.start()
        return s
    return _mit_ersatz(oeffnen, geraet)


class Hochrechner:
    """8000 Hz -> Geraeterate (linear zwischen den Abtastwerten)."""

    def __init__(self, faktor=FAKTOR):
        self.f = faktor
        self.letzter = 0

    def __call__(self, a):
        f = self.f
        if f == 1:
            return a
        aus = array.array("h")
        vor = self.letzter
        schritte = range(1, f + 1)
        for x in a:
            d = x - vor
            aus.extend([vor + d * k // f for k in schritte])
            vor = x
        self.letzter = vor
        return aus


class Runterrechner:
    """Geraeterate -> 8000 Hz (Mittelwert je Gruppe, wirkt zugleich als Tiefpass)."""

    def __init__(self, faktor=FAKTOR):
        self.f = faktor
        self.rest = array.array("h")

    def __call__(self, pcm):
        f = self.f
        if f == 1:
            return pcm
        a = self.rest + array.array("h", pcm)
        n = len(a) // f * f
        self.rest = a[n:]
        return array.array("h", [sum(a[i:i + f]) // f for i in range(0, n, f)]).tobytes()


def pegel_db(pcm):
    """Spitzenpegel in dBFS (-90 bei Stille)."""
    a = array.array("h", pcm)
    if not a:
        return -90.0
    spitze = max(1, max(abs(x) for x in a))
    return 20 * math.log10(spitze / 32768)


def verstaerken(pcm, faktor):
    """Lautstaerke aendern; Spitzen weich begrenzen (hartes Abschneiden knackt).
    Gibt (pcm, Anzahl begrenzter Abtastwerte) zurueck."""
    a = array.array("h", pcm)
    rest = 32767 - GRENZE
    n = 0
    for i, w in enumerate(a):
        x = w * faktor
        b = x if x >= 0 else -x
        if b > GRENZE:
            n += 1
            b = GRENZE + rest * (1 - math.exp(-(b - GRENZE) / rest))
            x = b if x >= 0 else -b
        a[i] = int(x)
    return a.tobytes(), n


PILOT_HZ = 2000                          # Pilotton für Interfaces, die damit die PTT schalten
PILOT_PEGEL = 32000


class TonAusgabe:
    def __init__(self, geraet=None, lautstaerke=1.0, pilot=False, pilot_links=False):
        """pilot: Stereo öffnen, links der Ton, rechts ein Pilotton, solange pilot_an gesetzt ist.
        pilot_links: Kanäle vertauscht."""
        self._ton_kanal = 1 if pilot_links else 0
        self.pilot_an = False
        self._pilot_i = 0
        self.puffer = bytearray()
        self.sperre = threading.Lock()
        self.laeuft_ton = False
        self.lautstaerke = lautstaerke
        self.aussetzer = 0                       # Luecken im Ton (Internet)
        self.geraet_aussetzer = 0                # Tonausgabe kam nicht hinterher (Rechner)
        self._schwelle = VORLAUF_PAKETE * PAKET_BYTES
        self._einblenden = False
        self._luecke = False
        def oeffnen(art):
            Aus, _, rate = art
            self.faktor = rate // RATE
            self._hoch = Hochrechner(self.faktor)
            n = rate // PILOT_HZ
            self._pilot = [int(PILOT_PEGEL * math.sin(2 * math.pi * i / n)) for i in range(n)]
            s = Aus(samplerate=rate, channels=2 if pilot else 1, dtype="int16", blocksize=BLOCK * self.faktor,
                    device=geraet, latency="high", callback=self._rueckruf_pilot if pilot else self._rueckruf)
            s.start()
            return s
        self.stream = _mit_ersatz(oeffnen, geraet)

    def neuer_durchgang(self):
        """Zu Beginn eines Durchgangs: Vorlauf neu sammeln, Zaehler auf 0."""
        with self.sperre:
            self.laeuft_ton = False
            self._schwelle = VORLAUF_PAKETE * PAKET_BYTES
            self._einblenden = True
            self._luecke = False
            self.aussetzer = 0
            self.geraet_aussetzer = 0

    def _rueckruf_pilot(self, ausgabe, frames, zeit, status):
        links = bytearray(frames * 2)
        self._rueckruf(links, frames, zeit, status)
        stereo = array.array("h", bytes(frames * 4))
        stereo[self._ton_kanal::2] = array.array("h", bytes(links))
        if self.pilot_an:
            n = len(self._pilot)
            i = self._pilot_i
            ganz = self._pilot * (frames // n + 2)
            stereo[1 - self._ton_kanal::2] = array.array("h", ganz[i:i + frames])
            self._pilot_i = (i + frames) % n
        else:
            self._pilot_i = 0
        ausgabe[:] = stereo.tobytes()

    def _rueckruf(self, ausgabe, frames_geraet, zeit, status):
        frames = frames_geraet // self.faktor             # so viele 8000-Hz-Werte werden gebraucht
        noetig = frames * 2
        if status and status.output_underflow:
            self.geraet_aussetzer += 1
        with self.sperre:
            if not self.laeuft_ton:
                if len(self.puffer) >= self._schwelle:
                    self.laeuft_ton = True
                else:
                    self._hoch.letzter = 0
                    ausgabe[:] = b"\x00" * (frames_geraet * 2)
                    return
            stueck = bytes(self.puffer[:noetig])
            del self.puffer[:noetig]
            a = array.array("h", stueck)
            if self._einblenden and len(a):
                for i in range(min(BLENDE, len(a))):
                    a[i] = int(a[i] * i / BLENDE)
                self._einblenden = False
            if len(stueck) < noetig:              # Puffer leer gelaufen: weich ausblenden
                if len(a):
                    k = min(BLENDE, len(a))
                    for j in range(k):
                        a[len(a) - k + j] = int(a[len(a) - k + j] * (k - j) / k)
                a.extend([0] * (frames - len(a)))
                self.laeuft_ton = False           # kurz neu puffern, dann weich einblenden
                self._schwelle = NACHLAUF_PAKETE * PAKET_BYTES
                self._einblenden = True
                self._luecke = True
            aus = self._hoch(a)
            if len(aus) < frames_geraet:
                aus.extend([0] * (frames_geraet - len(aus)))
            ausgabe[:] = aus.tobytes()

    def spiele(self, pcm):
        if self.lautstaerke != 1.0:
            pcm, _ = verstaerken(pcm, self.lautstaerke)
        with self.sperre:
            if self._luecke:                      # Ton kam erst nach einer Luecke wieder
                self.aussetzer += 1
                self._luecke = False
            self.puffer += pcm
            if len(self.puffer) > 25 * PAKET_BYTES:     # mehr als 5 s Rueckstand: kuerzen
                del self.puffer[:-VORLAUF_PAKETE * PAKET_BYTES]

    def schliessen(self):
        schliessen(self.stream)


def geraete_liste():
    return [(i, d["name"]) for i, d in enumerate(sd.query_devices())
            if d["max_output_channels"] > 0]
