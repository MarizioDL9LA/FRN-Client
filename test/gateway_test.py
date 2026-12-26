"""Gateway-Test ohne Funkgerät (Linux): echter FRN-Server auf 127.0.0.1:10024, PulseAudio mit zwei
Null-Senken als Soundkarte (funk_rx = Empfänger, funk_tx = Mikrofoneingang des Funkgeräts), PTT über eine
nachgebildete Relaiskarte (Pseudo-Terminal). Aufruf über test/gateway.sh."""
import array
import math
import os
import pty
import random
import subprocess
import sys
import threading
import time
import tty

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
import gateway                                          # noqa: E402
import toene                                            # noqa: E402
from frn_protokoll import FrnClient                     # noqa: E402
from gsm_codec import Dekoder, Enkoder                  # noqa: E402

T0 = time.monotonic()
FEHLER = []


def log(t):
    print(f"[{time.monotonic() - T0:6.2f}] {t}", flush=True)


def pruefe(text, ok, wert=""):
    log(("OK     " if ok else "FEHLER ") + text + (f"  ({wert})" if wert != "" else ""))
    if not ok:
        FEHLER.append(text)


def sinus(hz, sek, laut=12000):
    return array.array("h", [int(laut * math.sin(2 * math.pi * hz * i / 8000)) for i in range(int(8000 * sek))])


def frequenz(a):
    nd = sum(1 for i in range(1, len(a)) if (a[i - 1] < 0) != (a[i] < 0))
    return nd / 2 / (len(a) / 8000) if len(a) else 0


# --- Relaiskarte: merkt sich, wann geschaltet wurde
PTT = []                                                # (Zeit, an)
meister, sklave = pty.openpty()
tty.setraw(sklave)


def relais():
    while True:
        d = os.read(meister, 4)
        if len(d) == 4 and d[0] == 0xA0 and d[3] == (sum(d[:3]) & 0xFF):
            if not PTT or PTT[-1][1] != bool(d[2]):
                PTT.append((time.monotonic(), bool(d[2])))


threading.Thread(target=relais, daemon=True).start()

# --- Aufnahme dessen, was das Funkgerät senden würde
AUF = []                                                # (Zeit, Block 20 ms)
rec = subprocess.Popen(["parec", "--device=funk_tx.monitor", "--format=s16le", "--rate=8000", "--channels=1",
                        "--latency-msec=20"], stdout=subprocess.PIPE)


def aufnehmen():
    while True:
        d = rec.stdout.read(320)
        if not d:
            return
        AUF.append((time.monotonic(), array.array("h", d)))


threading.Thread(target=aufnehmen, daemon=True).start()


def auf_rx(a):
    p = subprocess.Popen(["pacat", "--device=funk_rx", "--format=s16le", "--rate=8000", "--channels=1",
                          "--latency-msec=50"], stdin=subprocess.PIPE)
    threading.Thread(target=lambda: (p.stdin.write(a.tobytes()), p.stdin.close()), daemon=True).start()


# --- Teilnehmer am Server
class Gegen:
    def __init__(self):
        self.gsm = []
        self.dek = None
        self.c = FrnClient(self.melde, logdatei=os.devnull)

    def melde(self, art, d):
        if art == "spricht":
            self.gsm.append((time.monotonic(), d["gsm"], (d["wer"] or {})))

    def spricht(self, hz, sek):
        self.c.senden_start()
        ok = self.c.sendeerlaubnis.wait(3)
        enk, a = Enkoder(), sinus(hz, sek)
        t = time.monotonic()
        for i in range(0, len(a), 1600):
            self.c.sende_ton(enk.paket(a[i:i + 1600].tobytes()))
            t += 0.2
            time.sleep(max(0, t - time.monotonic()))
        self.c.senden_ende()
        return ok


def daten(mail, ruf, **mehr):
    return dict(email=mail, rufzeichen=ruf, raum="Room", land="Germany", stadt="Test", beschreibung="x", **mehr)


MELD = []


def laut(von, bis):
    """Zeiten der Blöcke mit hörbarem Ton auf dem Weg zum Funkgerät."""
    return [(t, b) for t, b in AUF if von <= t <= bis and max(abs(x) for x in b) > 1200]


def neu(client, **mehr):
    e = {"gateway": "1", "gw_ptt": "relais", "gw_ptt_port": os.ttyname(sklave), "gw_cos": "vox",
         "ton_lautstaerke": "0.6", "rufzeichen": "TE5T, Gate", **mehr}
    g = gateway.Gateway(e, lambda a, d: (MELD.append((time.monotonic(), a, d)),
                                         a in ("gw_info", "gw_fehler", "gw_tx") and log(f"{a}: {d}")),
                        toene.Toene(e), lambda: client)
    g.start()
    return g


def ptt_seit(t):
    return [(round(z - t, 2), an) for z, an in PTT if z >= t]


gw_client = [None]
G = []


def vom_netz(art, d):
    if art == "spricht" and G:
        G[0].netz_paket(d["gsm"], d["nr"])


gc = FrnClient(vom_netz, logdatei=os.devnull)
gc.verbinden("127.0.0.1", 10024, daten("gate@example.org", "TE5T, Gate", band="446.03125FM", client_typ="1"), "X")
geg = Gegen()
geg.c.verbinden("127.0.0.1", 10024, daten("pc@example.org", "TE1T, PC"), "X")
time.sleep(1)
g = neu(gc)
G.append(g)
time.sleep(2)
ich = [t for t in geg.c.teilnehmer if t.get("ON", "").startswith("TE5T")]
pruefe("Server zeigt das Gateway mit Frequenz", bool(ich) and ich[0].get("BC") == "446.03125FM", ich)

log("--- 1. Netz -> Funk (700 Hz, 3 s)")
t = time.monotonic()
pruefe("Gegenstelle bekommt Sendeerlaubnis", geg.spricht(700, 3))
time.sleep(3.5)
p = ptt_seit(t)
ton = laut(t, time.monotonic())
pruefe("PTT genau einmal ein und aus", [x[1] for x in p] == [True, False], p)
if ton and len(p) == 2:
    a0, a1 = ton[0][0] - t, ton[-1][0] - t
    pruefe("PTT ein vor dem Ton", p[0][0] < a0, f"PTT {p[0][0]}, Ton ab {a0:.2f}")
    pruefe("PTT aus nach dem Ton (Haltezeit)", 0.3 < p[1][0] - a1 < 1.6, f"Ton bis {a1:.2f}, PTT aus {p[1][0]}")
    mitte = array.array("h")
    for z, b in AUF:
        if ton[0][0] + 0.5 < z < ton[0][0] + 2.5:
            mitte += b
    pruefe("Ton stimmt (700 Hz)", abs(frequenz(mitte) - 700) < 15, round(frequenz(mitte)))
    pruefe("Tonlänge 3 s plus Roger-Piep", 2.9 < len(ton) * 0.02 < 3.4, round(len(ton) * 0.02, 2))
pruefe("kein Echo zurück ins Netz", not geg.gsm, len(geg.gsm))

log("--- 2. Funk -> Netz (600 Hz, 3 s, VOX)")
time.sleep(0.5)
t = time.monotonic()
auf_rx(sinus(600, 3))
time.sleep(6.5)
dek, pcm = Dekoder(), array.array("h")
for _z, gsm, wer in geg.gsm:
    pcm.frombytes(dek.paket(gsm))
da = [i for i in range(0, len(pcm), 160) if max(abs(x) for x in pcm[i:i + 160]) > 2000]
pruefe("Ton kommt im Raum an, nichts abgeschnitten", 2.85 < len(da) * 0.02 < 3.2, round(len(da) * 0.02, 2))
pruefe("Frequenz 600 Hz", bool(da) and abs(frequenz(pcm[da[0] + 1600:da[-1] - 1600]) - 600) < 15)
p = ptt_seit(t)
pruefe("danach Quittungston auf Funk mit PTT", [x[1] for x in p] == [True, False] and len(laut(t, time.monotonic())) >= 2, p)

log("--- 3. Raum spricht, während der Funkkanal belegt ist: warten")
g.setze_status(1)
g.vox_schwelle = -200                                   # VOX dauerhaft offen = Kanal belegt
time.sleep(0.5)
t = time.monotonic()
threading.Thread(target=geg.spricht, args=(700, 3), daemon=True).start()
time.sleep(1.5)
pruefe("PTT bleibt aus, solange der Kanal belegt ist", not ptt_seit(t), ptt_seit(t))
g.vox_schwelle = -35
time.sleep(4.5)
p = ptt_seit(t)
pruefe("sendet, sobald er frei ist", [x[1] for x in p] == [True, False] and p[0][0] < 2.8, p)
g.setze_status(0)

log("--- 4. QRT: völlig still")
g.setze_status(2)
t = time.monotonic()
geg.spricht(700, 1.4)
auf_rx(sinus(600, 1))
n = len(geg.gsm)
time.sleep(2.5)
pruefe("QRT: keine PTT, kein Ton, nichts ins Netz", not ptt_seit(t) and not laut(t, time.monotonic()) and len(geg.gsm) == n,
       ptt_seit(t))
g.setze_status(1)
t = time.monotonic()
auf_rx(sinus(600, 1))
time.sleep(3)
pruefe("QRL: vom Funk geht nichts ins Netz", len(geg.gsm) == n)
g.setze_status(0)
g.stopp()

log("--- 5. Sendezeitbegrenzung und Kennung in Morse")
g = G[0] = neu(gc, gw_kennung="morse")
g.max_senden = 2
time.sleep(1.5)
t = time.monotonic()
geg.spricht(700, 4)
time.sleep(2.5)
p = ptt_seit(t)
pruefe("nach 2 s abgeschaltet, bleibt bis zur Pause aus", [x[1] for x in p] == [True, False] and p[1][0] < 3, p)
g.max_senden = 60
t = time.monotonic()
g.kennung_zuletzt = -1e9
time.sleep(6.5)
p = ptt_seit(t)
pruefe("Morse-Kennung mit PTT", [x[1] for x in p] == [True, False] and len(laut(t, time.monotonic())) > 30, p)

log("--- 6. Ohne Verbindung: Hinweiston; Ende schaltet PTT aus")
gc.trennen()
time.sleep(1)
t = time.monotonic()
auf_rx(sinus(600, 1))
time.sleep(4)
pruefe("Keine-Verbindung-Ton auf Funk", [x[1] for x in ptt_seit(t)] == [True, False], ptt_seit(t))
g.spiele_pcm(gateway.pruefton(5))
time.sleep(1)
an = PTT[-1][1]
g.stopp()
time.sleep(0.2)
pruefe("Beenden mitten im Senden: PTT aus", an and not PTT[-1][1])

log("--- 7. Pilotton: rechts 2000 Hz solange PTT an, links der Ton")
st = subprocess.Popen(["parec", "--device=funk_tx.monitor", "--format=s16le", "--rate=8000", "--channels=2",
                       "--latency-msec=20"], stdout=subprocess.PIPE)
STEREO = bytearray()
threading.Thread(target=lambda: [STEREO.extend(d) for d in iter(lambda: st.stdout.read(640), b"")], daemon=True).start()
g = neu(gc, gw_ptt="pilotton")
time.sleep(1.5)
g.spiele_pcm(sinus(700, 2).tobytes())
time.sleep(5)
st.kill()
g.stopp()
roh = array.array("h", bytes(STEREO[:len(STEREO) // 4 * 4]))
li, re = roh[::2], roh[1::2]
an_l = [i for i in range(0, len(li), 160) if max(abs(x) for x in li[i:i + 160]) > 1200]
an_r = [i for i in range(0, len(re), 160) if max(abs(x) for x in re[i:i + 160]) > 1200]
pruefe("Pilotton und Ton vorhanden", bool(an_l) and bool(an_r))
if an_l and an_r:
    pruefe("Pilotton beginnt vor und endet nach dem Ton", an_r[0] < an_l[0] and an_r[-1] > an_l[-1],
           [round(x / 8000, 2) for x in (an_r[0], an_l[0], an_l[-1], an_r[-1])])
    pruefe("Pilotton ohne Lücke", len(an_r) == (an_r[-1] - an_r[0]) // 160 + 1)
    pruefe("rechts 2000 Hz, links 700 Hz", abs(frequenz(re[an_r[0] + 800:an_r[-1] - 800]) - 2000) < 30
           and abs(frequenz(li[an_l[0] + 1600:an_l[-1] - 1600]) - 700) < 15)

log("--- 8. DTMF, Töne in den Raum, Ton am Anfang, Pause")


def dtmf(text, ton=0.1, pause=0.08, laut=6000, rauschen=0):
    zuf = random.Random(1)
    a = array.array("h", bytes(2 * 1600))
    for z in text:
        i = next(i for i, t in enumerate(gateway.Dtmf.TASTEN) if z in t)
        f1, f2 = gateway.Dtmf.ZEILEN[i], gateway.Dtmf.SPALTEN[gateway.Dtmf.TASTEN[i].index(z)]
        a.extend(int(laut * (math.sin(2 * math.pi * f1 * n / 8000) + math.sin(2 * math.pi * f2 * n / 8000)))
                 for n in range(int(8000 * ton)))
        a.extend([0] * int(8000 * pause))
    return array.array("h", [max(-32768, min(32767, x + int(zuf.gauss(0, rauschen)))) for x in a])


def erkannt(a):
    d = gateway.Dtmf()
    return "".join(d(a[i:i + 400]) for i in range(0, len(a), 400))


alle = "0123456789ABCD*#"
pruefe("alle 16 Tasten", erkannt(dtmf(alle)) == alle, erkannt(dtmf(alle)))
pruefe("mit Rauschen, doppelte Tasten, kurz", erkannt(dtmf("*1155#", 0.07, 0.07, rauschen=900)) == "*1155#",
       erkannt(dtmf("*1155#", 0.07, 0.07, rauschen=900)))
sprache = array.array("h")
for h in range(24):
    p = os.path.join(os.path.dirname(HIER), "ansagen", f"stunde_{h:02d}.wav")
    if os.path.exists(p):
        sprache.frombytes(gateway.auf_8000(*toene.lade_wav(p)))
pruefe("Sprache löst nichts aus", len(sprache) > 8000 and erkannt(sprache) == "", f"{len(sprache) / 8000:.0f} s {erkannt(sprache)}")
pruefe("Codes lesen", gateway.dtmf_befehle("*01#=World;#02=a.b:10024/Test;x=y;*3=") ==
       {"*01#": ("", "World"), "#02": ("a.b:10024", "Test")})
gc.verbinden("127.0.0.1", 10024, daten("gate@example.org", "TE5T, Gate", band="446.03125FM", client_typ="1"), "X")
time.sleep(1)
g = G[0] = neu(gc, gw_dtmf="1", gw_dtmf_befehle="*01#=World", gw_netz_beginn="1", gw_netz_ende="1",
               gw_ton_beginn="1", gw_pause="1500")
time.sleep(1.5)
n, t = len(geg.gsm), time.monotonic()
auf_rx(dtmf("*01#", 0.15, 0.1))
time.sleep(4.5)
da = [d for z, a, d in MELD if a == "gw_dtmf" and z >= t]
pruefe("DTMF vom Funk meldet den Raumwechsel einmal", da == [("*01#", "", "World")], da)
pcm = array.array("h")
dek = Dekoder()
for _z, gsm, _w in geg.gsm[n:]:
    pcm.frombytes(dek.paket(gsm))
hoer = [i for i in range(0, len(pcm), 160) if max(abs(x) for x in pcm[i:i + 160]) > 1200]
pruefe("Anfangston im Raum (1200 Hz)", bool(hoer) and abs(frequenz(pcm[hoer[0] + 80:hoer[0] + 560]) - 1200) < 60,
       hoer and round(frequenz(pcm[hoer[0] + 80:hoer[0] + 560])))
pruefe("Schlusston im Raum (1000 Hz)", bool(hoer) and abs(frequenz(pcm[hoer[-1] - 320:hoer[-1]]) - 1000) < 80,
       hoer and round(frequenz(pcm[hoer[-1] - 320:hoer[-1]])))
p = ptt_seit(t)
ende = next((z for z, a, d in MELD if a == "gw_tx" and d is False and z > t), 0) - t
pruefe("Pause vor der Quittung", bool(p) and p[0][0] - ende >= 1.4, (p, round(ende, 2)))
time.sleep(1)
t = time.monotonic()
geg.spricht(700, 1.4)
time.sleep(3)
ton = laut(t, time.monotonic())
b = array.array("h", [x for _z, b in ton[1:3] for x in b])
pruefe("Anfangston auf Funk vor der Sprache (1000 Hz)", bool(ton) and abs(frequenz(b) - 1000) < 80, round(frequenz(b)))
g.stopp()
geg.c.trennen()
rec.kill()
print("ERGEBNIS:", "ALLES OK" if not FEHLER else f"{len(FEHLER)} FEHLER: {FEHLER}", flush=True)
os._exit(1 if FEHLER else 0)
