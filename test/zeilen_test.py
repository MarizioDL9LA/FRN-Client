"""Datenstrom an jeder Stelle geteilt, Zeilenende \r\n oder \n, auch mit einem \r mitten im Text:
nichts darf sich verschieben."""
import os
import socket
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import frn_protokoll  # noqa: E402


class Sock:
    def __init__(self, stuecke):
        self.stuecke = list(stuecke)

    def recv(self, n):
        if not self.stuecke:
            raise socket.timeout()
        return self.stuecke.pop(0)


def strom(nl):
    t = (b"\x03\x00\x002" + nl + b"<S>0</S><ON>A, Eins</ON><ID>1</ID>" + nl + b"<S>0</S><ON>B, Zwei</ON><DS>mit\rUmbruch</DS><ID>2</ID>" + nl
         + b"\x053" + nl + b"World" + nl + b"Test" + nl + b"Berghuette" + nl
         + b"\x043" + nl + b"1" + nl + b"<b>Hallo</b>" + nl + b"A" + nl
         + b"\x0b2" + nl + b"<html>Info" + nl + b"</html>" + nl
         + b"\x01\x00\x00")
    return t


def lauf(stuecke):
    c = frn_protokoll.FrnClient(lambda art, d: ereignisse.append((art, d)),
                                os.path.join(tempfile.mkdtemp(), "m.log"))
    c.sock = Sock(stuecke)
    ereignisse = []
    while c.sock.stuecke or c.puffer:
        if not c.puffer and not c._nachladen():
            continue
        c._verarbeite(c._bytes(1)[0])
    return [(a, d if a != "chat" else d["text"]) for a, d in ereignisse if a != "sendeerlaubnis"] + \
        [a for a, d in ereignisse if a == "sendeerlaubnis"]


fehler = 0
for nl in (b"\r\n", b"\n"):
    s = strom(nl)
    soll = lauf([s])
    for i in range(1, len(s)):
        ist = lauf([s[:i], s[i:]])
        if ist != soll:
            fehler += 1
            print("FEHLER", nl, i, ist)
    for i in range(1, len(s) - 1):           # dreigeteilt
        if lauf([s[:i], s[i:i + 1], s[i + 1:]]) != soll:
            fehler += 1
            print("FEHLER drei", nl, i)
print("Ergebnis bei ganzem Strom:", lauf([strom(b"\r\n")]))
print("FEHLER:", fehler)
sys.exit(1 if fehler else 0)
