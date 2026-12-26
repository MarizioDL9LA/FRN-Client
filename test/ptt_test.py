"""Prüft alle PTT- und COS-Wege ohne Funkgerät: nachgebildete Schnittstellen, echtes rigctld (Hamlib, Attrappe)."""
import os
import pty
import subprocess
import sys
import time
import tty

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serial                                           # noqa: E402
import ptt_ausgang as pa                                # noqa: E402

schlecht = 0


def pruefe(name, ist, soll):
    global schlecht
    ok = ist == soll
    schlecht += not ok
    print("OK     " if ok else "FEHLER ", name, "" if ok else f"ist {ist}, soll {soll}")


class Port:                                             # wie serial.Serial, merkt sich die Leitungen
    alle = []

    def __init__(self):
        self.rts = self.dtr = True
        self.cts = self.dsr = self.cd = self.ri = False
        self.zu = False
        self.weg = False
        Port.alle.append(self)

    def open(self):
        self.beim_oeffnen = (self.rts, self.dtr)

    @property
    def in_waiting(self):
        if self.weg:
            raise serial.SerialException("abgezogen")
        return 0

    def close(self):
        self.zu = True


echt, serial.Serial = serial.Serial, Port
for leitung, um, aus, an in (
        ("RTS", 0, (False, False), (True, False)), ("DTR", 0, (False, False), (False, True)),
        ("RTS", 1, (True, False), (False, False)), ("DTR", 1, (False, True), (False, False)),
        ("RTS", 0, (False, True), (True, True))):
    e = {"gw_ptt": "seriell", "gw_ptt_port": "COM7", "gw_ptt_leitung": leitung, "gw_ptt_umgekehrt": str(um),
         "gw_cos": "seriell", "gw_cos_port": "COM7", "gw_cos_leitung": "DCD",
         "gw_frei": "an" if aus == (False, True) and leitung == "RTS" else "aus"}
    p, c = pa.ptt_oeffnen(e), pa.cos_oeffnen(e)
    s = Port.alle[-1]
    name = f"seriell {leitung} umgekehrt={um}"
    pruefe(name + ": beim Öffnen aus", s.beim_oeffnen, aus)
    p.setze(True)
    pruefe(name + ": ein", (s.rts, s.dtr), an)
    p.setze(False)
    pruefe(name + ": aus", (s.rts, s.dtr), aus)
    s.cd = True
    pruefe(name + ": COS an derselben Schnittstelle", (c.lesen(), len(Port.alle)), (True, len(Port.alle)))
    p.zu()
    pruefe("bleibt offen, solange COS sie braucht", s.zu, False)
    c.zu()
    pruefe("danach geschlossen", s.zu, True)
pruefe("nur ein Öffnen je Durchlauf", len(Port.alle), 5)
p = pa.ptt_oeffnen({"gw_ptt": "seriell", "gw_ptt_port": "COM9", "gw_frei": "funk"})
p.anzeige(True, True)
pruefe("andere Leitung zeigt Durchgang vom Funk", Port.alle[-1].rts, True)
p.anzeige(False, True)
pruefe("danach wieder aus", Port.alle[-1].rts, False)
p.zu()
p = pa.ptt_oeffnen({"gw_ptt": "seriell", "gw_ptt_port": "COM8"})
p.setze(True)
pruefe("Voreinstellung tastet DTR", (Port.alle[-1].rts, Port.alle[-1].dtr), (False, True))
p.setze(False)
Port.alle[-1].weg = True
try:
    p.setze(True)
    pruefe("abgezogener Adapter wird gemeldet", False, True)
except serial.SerialException:
    pruefe("abgezogener Adapter wird gemeldet", True, True)
p.zu()
serial.Serial = echt

m, s = pty.openpty()
tty.setraw(s)
tty.setraw(m)


def lies():
    time.sleep(0.05)
    return os.read(m, 200)


name = os.ttyname(s)
ICOM = bytes.fromhex("FEFEA4E01C0001FD"), bytes.fromhex("FEFEA4E01C0000FD")
for e, an, aus in (
        ({"gw_ptt": "relais", "gw_ptt_kanal": "2"}, bytes([0xA0, 2, 1, 0xA3]), bytes([0xA0, 2, 0, 0xA2])),
        ({"gw_ptt": "cat", "gw_cat": "icom", "gw_civ": "A4", "gw_cat_baud": "19200"}, *ICOM),
        ({"gw_ptt": "cat", "gw_cat": "kenwood"}, b"TX;", b"RX;"), ({"gw_ptt": "cat", "gw_cat": "yaesu"}, b"TX1;", b"TX0;"),
        ({"gw_ptt": "cat", "gw_cat": "eigen", "gw_cat_an": "hex:01 ff", "gw_cat_aus": "AUS\\r"}, b"\x01\xff", b"AUS\r")):
    p = pa.ptt_oeffnen(dict(e, gw_ptt_port=name))
    n = f"{e['gw_ptt']} {e.get('gw_cat', '')}"
    pruefe(n + ": beim Öffnen aus", lies(), aus)
    p.setze(True)
    pruefe(n + ": ein", lies(), an)
    p.setze(False)
    pruefe(n + ": aus", lies(), aus)
    p.zu()


class Hid:                                              # merkt sich die Befehle
    def __init__(self, pfad, art):
        self.b, self.r = [], None

    def schreiben(self, d):
        self.b.append(list(d))

    def merkmal(self, d):
        self.b.append(list(d))

    def lesen(self):
        r, self.r = self.r, None
        return r

    def zu(self):
        pass


pa._Hid = Hid
e = {"gw_ptt": "cm108", "gw_cos": "cm108"}
p, c = pa.ptt_oeffnen(e), pa.cos_oeffnen(e)
p.setze(True)
pruefe("CM108 GPIO 3", p.h.b, [[0, 0, 0, 4, 0], [0, 0, 4, 4, 0]])
pruefe("CM108 PTT und COS teilen sich das Gerät", c.h is p.h, True)
folge = []
for r in (None, bytes([2, 0, 0, 0]), None, bytes([0, 0, 0, 0])):
    c.h.r = r
    folge.append(c.lesen())
pruefe("CM108 COS über VOL-", folge, [False, True, True, False])
p = pa.ptt_oeffnen({"gw_ptt": "hidrelais", "gw_ptt_kanal": "1"})
p.setze(True)
pruefe("HID-Relais", [b[:3] for b in p.h.b], [[0, 0xFD, 1], [0, 0xFF, 1]])

rig = subprocess.Popen(["rigctld", "-m", "1", "-P", "RIG", "-t", "45320"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)


def rig_ptt():
    return subprocess.run(["rigctl", "-m", "2", "-r", "127.0.0.1:45320", "t"], capture_output=True, text=True).stdout.strip()


p = pa.ptt_oeffnen({"gw_ptt": "rigctld", "gw_rigctld": "127.0.0.1:45320"})
p.setze(True)
pruefe("rigctld ein", rig_ptt(), "1")
p.setze(False)
pruefe("rigctld aus", rig_ptt(), "0")
p.zu()
rig.kill()
print("ERGEBNIS:", "ALLES OK" if not schlecht else f"{schlecht} FEHLER")
sys.exit(1 if schlecht else 0)
