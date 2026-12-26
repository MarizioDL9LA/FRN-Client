"""
Signaltoene fuer den FRN-Client.

Je Ereignis: an/aus und eine WAV-Datei (16 Bit PCM). Ohne Datei spielt ein
eingebauter Piepton. Abgespielt wird in einem eigenen Faden, ohne numpy.
"""

import array
import math
import os
import queue
import struct
import threading
import wave

# Schluessel, Anzeigename, eingebauter Ton [(Hz, ms), ...] (Hz 0 = Pause)
EREIGNISSE = [
    ("quittung", "Quittungston (Sendeerlaubnis)", [(1200, 60)]),
    ("roger", "Roger-Piep (Ende Empfang)", [(1000, 70), (0, 40), (1400, 70)]),
    ("verbunden", "Verbunden", [(800, 80), (1200, 120)]),
    ("getrennt", "Getrennt", [(1200, 80), (800, 120)]),
    ("keine_verbindung", "Keine Verbindung", [(500, 250), (0, 80), (500, 250)]),
    ("abgelehnt", "Sendeerlaubnis abgelehnt", [(400, 120), (0, 60), (400, 120)]),
    ("fehler", "Fehler / Anmeldung abgelehnt", [(300, 400)]),
    ("leerer_raum", "Leerer Raum", [(700, 100), (0, 100), (700, 100)]),
    ("chat", "Neue Chatnachricht", [(1500, 40), (0, 40), (1500, 40)]),
    ("sendezeit", "Sendezeit fast vorbei (noch 10 s)", [(1000, 90), (0, 90), (1000, 90), (0, 90), (1000, 90)]),
]
NAMEN = {k: n for k, n, _ in EREIGNISSE}
RATE = 16000


def eingebaut(muster):
    a = array.array("h")
    for hz, ms in muster:
        n = int(RATE * ms / 1000)
        for i in range(n):
            if hz == 0:
                a.append(0)
                continue
            huelle = min(1.0, i / 80, (n - i) / 80)    # weich ein/aus
            a.append(int(9000 * huelle * math.sin(2 * math.pi * hz * i / RATE)))
    return a.tobytes(), RATE, 1


def lade_wav(pfad):
    with wave.open(pfad, "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError("nur 16-Bit-WAV wird unterstuetzt")
        return w.readframes(w.getnframes()), w.getframerate(), w.getnchannels()


def wav_dateien(ordner):
    try:
        return sorted(f for f in os.listdir(ordner) if f.lower().endswith(".wav"))
    except OSError:
        return []


class Toene:
    def __init__(self, einstellungen):
        self.e = einstellungen
        self.stumm = lambda: False        # vom Hauptfenster gesetzt: True bei QRT = voellige Stille
        self.q = queue.Queue()
        threading.Thread(target=self._lauf, daemon=True).start()

    def spiele(self, art, erzwingen=False):
        if self.stumm() or (not erzwingen and self.e.get(f"ton_{art}_an", "1") != "1"):
            return
        self.q.put((art, erzwingen))

    def spiele_datei(self, pfad):
        """Beliebige WAV abspielen (z.B. Stundenansage), gleiche Lautstaerke wie die Toene."""
        if self.stumm():
            return
        self.q.put((("datei", pfad), False))

    def _daten(self, art):
        if isinstance(art, tuple):
            return lade_wav(art[1])
        datei = self.e.get(f"ton_{art}_datei", "")
        if datei:
            pfad = datei if os.path.isabs(datei) else os.path.join(self.e.get("ton_ordner", ""), datei)
            try:
                return lade_wav(pfad)
            except Exception:
                pass                                # Datei kaputt -> eingebauter Ton
        muster = next((m for k, _, m in EREIGNISSE if k == art), [(1000, 100)])
        return eingebaut(muster)

    def _lauf(self):
        while True:
            art, erzwingen = self.q.get()
            if self.stumm():
                continue
            try:
                import sounddevice as sd
                pcm, rate, kanaele = self._daten(art)
                v = float(self.e.get("ton_lautstaerke", "0.6") or 0.6)
                if v != 1.0:
                    a = array.array("h", pcm)
                    for i, w in enumerate(a):
                        w = int(w * v)
                        a[i] = 32767 if w > 32767 else (-32768 if w < -32768 else w)
                    pcm = a.tobytes()
                geraet = self.e.get("ausgabe_geraet") or None
                import ton_ausgabe


                def oeffnen(art, pcm=pcm, rate=rate):
                    Aus, _, grate = art
                    if grate == 48000 and rate < 48000 and 48000 % rate == 0 and kanaele == 1:
                        from ton_ausgabe import Hochrechner       # Linux: Geraet mit 48000 Hz betreiben
                        pcm = Hochrechner(48000 // rate)(array.array("h", pcm)).tobytes()
                        rate = 48000
                    s = Aus(samplerate=rate, channels=kanaele, dtype="int16", device=geraet)
                    return s, pcm, rate
                with ton_ausgabe.GERAETE_SPERRE:
                    s, pcm, rate = ton_ausgabe._mit_ersatz(oeffnen, geraet)
                    pcm += struct.pack("<h", 0) * kanaele * int(rate * 0.05)
                    block = 2 * kanaele * (rate // 20)           # 50 ms, damit QRT sofort abbricht
                    with s:                                    # startet den Strom
                        for i in range(0, len(pcm), block):
                            if self.stumm():
                                break
                            s.write(pcm[i:i + block])
            except Exception:
                pass
