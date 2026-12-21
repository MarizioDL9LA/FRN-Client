"""
Lautsprecher-Ausgabe fuer FRN-Ton (8000 Hz, mono, 16 Bit).

Tonpakete kommen ungleichmaessig ueber das Internet. Deshalb sammelt ein
kleiner Puffer zuerst etwas Ton (Vorlauf), bevor abgespielt wird.
Fehlt mitten im Durchgang Ton, wird weich aus- und wieder eingeblendet
(kein Knacken) und kurz neu gepuffert. Benutzt "sounddevice" (PortAudio).
"""

import array
import math
import threading

import sounddevice as sd

RATE = 8000
BLOCK = 640                      # 80 ms je Rueckruf (weniger empfindlich, wenn Python kurz beschaeftigt ist)
VORLAUF_PAKETE = 3               # 0,6 s sammeln, bevor es losgeht
NACHLAUF_PAKETE = 1              # nach einer Luecke 0,2 s sammeln
PAKET_BYTES = 3200               # 1600 Abtastwerte * 2 Byte
BLENDE = 48                      # 6 ms weich aus-/einblenden
GRENZE = 26000                   # ab hier Spitzen weich begrenzen statt hart abschneiden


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


class TonAusgabe:
    def __init__(self, geraet=None, lautstaerke=1.0):
        self.puffer = bytearray()
        self.sperre = threading.Lock()
        self.laeuft_ton = False
        self.lautstaerke = lautstaerke
        self.aussetzer = 0                       # Luecken im Ton (Internet)
        self.geraet_aussetzer = 0                # Tonausgabe kam nicht hinterher (Rechner)
        self._schwelle = VORLAUF_PAKETE * PAKET_BYTES
        self._einblenden = False
        self._luecke = False
        self.stream = sd.RawOutputStream(samplerate=RATE, channels=1, dtype="int16",
                                         blocksize=BLOCK, device=geraet, latency="high",
                                         callback=self._rueckruf)
        self.stream.start()

    def neuer_durchgang(self):
        """Zu Beginn eines Durchgangs: Vorlauf neu sammeln, Zaehler auf 0."""
        with self.sperre:
            self.laeuft_ton = False
            self._schwelle = VORLAUF_PAKETE * PAKET_BYTES
            self._einblenden = True
            self._luecke = False
            self.aussetzer = 0
            self.geraet_aussetzer = 0

    def _rueckruf(self, ausgabe, frames, zeit, status):
        noetig = frames * 2
        if status and status.output_underflow:
            self.geraet_aussetzer += 1
        with self.sperre:
            if not self.laeuft_ton:
                if len(self.puffer) >= self._schwelle:
                    self.laeuft_ton = True
                else:
                    ausgabe[:] = b"\x00" * noetig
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
            ausgabe[:] = a.tobytes()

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
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass


def geraete_liste():
    return [(i, d["name"]) for i, d in enumerate(sd.query_devices())
            if d["max_output_channels"] > 0]
