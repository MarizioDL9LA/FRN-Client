"""Nachgebauter FRN-Server und Systemmanager, nur zum Testen. Aufruf: server.py PORT SYSMANPORT
Konten: Passwort "gut" geht, "chef" ist Besitzer, alles andere WRONG. Steuerung ueber stdin: kick | stumm | stille"""
import re, socket, sys, threading, time
P, SP = int(sys.argv[1]), int(sys.argv[2])
RAEUME = ["Test", "DB0RM", "World", "Berghütte"]
sperre = threading.RLock(); da = []; start = time.time(); stille = False
def log(*a): print(f"{time.time()-start:7.2f}", *a, flush=True)
class C:
    def __init__(s, c): s.c = c; s.p = b""; s.sl = threading.Lock()
    def zeile(s):
        while b"\r\n" not in s.p:
            d = s.c.recv(65536)
            if not d: raise ConnectionError
            s.p += d
        z, s.p = s.p.split(b"\r\n", 1); return z
    def roh(s, n):
        while len(s.p) < n:
            d = s.c.recv(65536)
            if not d: raise ConnectionError
            s.p += d
        r, s.p = s.p[:n], s.p[n:]; return r
    def send(s, b):
        with s.sl:
            try: s.c.sendall(b)
            except OSError: pass
def liste(k, z): return bytes([k]) + f"{len(z)}\r\n".encode() + b"".join(x.encode("cp1252") + b"\r\n" for x in z)
def teilnehmer(nt):
    z = [f"<S>{x.s}</S><M>{x.m}</M><NN>Germany</NN><CT>{x.ct}</CT><BC>PC Only</BC><CL>0</CL><ON>{x.on}</ON><ID>{x.id}</ID><DS>{x.ds}</DS>" for x in da if x.nt == nt]
    if nt == "Test": z += ["<S>0</S><M>0</M><NN>Germany</NN><CT>Frankfurt - Höchst</CT><BC>Parrot</BC><ON>PARROT, Echo</ON><ID>PA1</ID><DS>Sprich, ich wiederhole</DS>",
        "<S>1</S><M>0</M><NN>Austria</NN><CT>Graz - Mitte</CT><BC>27.11500FM CTC67.0</BC><ON>OE6ABC, Gerhard</ON><ID>GW1</ID><DS>Gateway 11 m</DS>",
        "<S>0</S><M>1</M><NN>Germany</NN><CT>Köln - Deutz</CT><BC>PC Only</BC><ON>WALDFEE, Petra</ON><ID>PC7</ID><DS>FRN-Client</DS>",
        "<S>2</S><M>0</M><NN>Germany</NN><CT>Monheim - Baumberg</CT><BC>Crosslink</BC><ON>LINK-NRW, Relais</ON><ID>XL1</ID><DS>Crosslink World</DS>"]
    return z
def melde(nt):
    with sperre:
        l = teilnehmer(nt); b = bytearray(liste(3, l)); b[1:1] = b"\0\0"
        for x in da:
            if x.nt == nt: x.send(bytes(b))
zugriff = {"alt@example.org": ["1", "ALTFUNKER, Karl"]}; schalter = ["0", "0"]; info = {"World": "Willkommen im Raum World"}
def zliste(): return liste(7, [f"<AI>{a}</AI><NN></NN><CT></CT><BC></BC><ON>{n}</ON><ID>{m}</ID>" for m, (a, n) in zugriff.items()])
def bed(c):
    x = C(c); drin = False; auf = None
    try:
        l = x.zeile().decode("cp1252"); f = dict(re.findall(r"<(\w+)>(.*?)</\1>", l)); log("LOGIN", l.replace(f["PW"], "***"))
        ok = {"gut": "OK", "chef": "OWNER", "sperre": "BLOCK"}.get(f["PW"].lower() if f["PW"].isupper() else "", "WRONG")
        if ok == "WRONG" and f["NT"] == "Zelle" and f["PW"] == "ZELLE": ok = "OK"
        x.on, x.nt, x.ct, x.ds, x.s, x.m = f["ON"], f["NT"], f["CT"], f["DS"], 0, 0
        with sperre:
            if any(y.on == x.on for y in da): log("DOPPELT!", x.on)
        x.id = "ID%d" % (int(time.time() * 1000) % 100000)
        x.send(f"2014003\r\n<AL>{ok}</AL><ID>{x.id}</ID><NT>{x.nt}</NT>\r\n".encode("cp1252"))
        if ok in ("WRONG", "BLOCK"): return
        with sperre: da.append(x)
        drin = True; x.send(liste(5, RAEUME)); melde(x.nt)
        if ok == "OWNER":
            x.send(liste(8, ["<AI>DL9LA</AI><NN>Germany</NN><CT>Bonn</CT><BC>PC Only</BC><CM>0</CM><ON>STOERER, Max</ON><ID>ST1</ID>"]) + liste(9, []) + liste(6, []) + liste(10, schalter) + zliste())
        x.send(liste(11, [info.get(x.nt, "")]))
        while True:
            z = x.zeile()
            if z == b"P":
                if not stille and auf is None: x.send(b"\0")       # beim Sprechen schweigt er
            elif z == b"TX0":
                if x.nt == "DB0RM": log("TX0 abgelehnt"); continue
                auf = []; log("TX0"); x.send(b"\x01\0\0")
            elif z == b"TX1": auf.append(x.roh(325))
            elif z == b"RX0":
                if auf is not None:
                    log("RX0 Pakete", len(auf)); open(sys.argv[3], "wb").write(b"".join(auf))
                    if x.nt == "Test" and auf:
                        nr = next(i for i, t in enumerate(teilnehmer("Test"), 1) if "PARROT" in t)
                        def echo(p=auf, nr=nr):
                            time.sleep(.6)
                            for g in p: x.send(b"\x02" + nr.to_bytes(2, "big") + g); time.sleep(.2)
                            log("Echo fertig")
                        threading.Thread(target=echo, daemon=True).start()
                    auf = None
            else:
                t = z.decode("cp1252"); log("<<", t)
                if t.startswith("ST:"): x.s = int(t[3:]); melde(x.nt)
                if ok == "OWNER":
                    f = dict(re.findall(r"<(\w+)>(.*?)</\1>", t))
                    if t[:3] in ("AT:", "DT:") or t[:4] in ("ETX:", "RTX:"):
                        if t[:3] == "AT:": zugriff[f["EA"]] = ["1", ""]
                        elif t[:3] == "DT:": zugriff.pop(f["EA"])
                        else: zugriff[f["EA"]][0] = "0" if t[0] == "E" else "1"
                        x.send(zliste())
                    if t[:4] in ("ENA:", "TXR:"): schalter[t[0] == "T"] = t[4]; x.send(liste(10, schalter))
                    if t[:3] == "AI:": info[x.nt] = f["SMS"]; x.send(liste(11, [f["SMS"]]))
                    if t[:3] == "BC:": x.send(liste(8, [f"<AI>ANDERER</AI><ON>FREMD, Udo</ON><ID>F1</ID>"]))
                if t.startswith("TM:"):
                    f = dict(re.findall(r"<(\w+)>(.*?)</\1>", t))
                    if not f["ID"]: x.send(liste(4, [x.id, f["MS"], "A"]))
                    x.send(liste(4, ["PC7", "Hallo aus Köln, schöne Grüße!", "P" if f["ID"] else "A"]))
    except (ConnectionError, OSError): pass
    finally:
        if drin:
            time.sleep(.5)                          # echter Server raeumt auch erst verzoegert auf
            with sperre: da.remove(x)
            log("LOGOUT", x.on, x.nt); melde(x.nt)
        c.close()
def sysman(c):
    z = c.makefile("rb").readline().decode("cp1252").strip(); log("SYSMAN", z)
    if z == "SM":
        aus = ["3"]
        for h, rr in (("frn.db0rm.de", [("Test", 4), ("DB0RM", 1), ("World", 12), ("Berghütte", 0)]), ("frn.example.org", [("Hobbyfunk", 7)]), ("frn.beispiel.at", [("Österreich", 3), ("Alpen", 2)])):
            aus += [f"{h} - Port: 10024", str(len(rr))]
            for n, a in rr: aus += [n, str(a)] + ["<ON>X</ON>"] * a
        c.sendall("".join(a + "\r\n" for a in aus).encode("cp1252"))
    elif z.startswith("IG:"): c.sendall(b"OK\r\n")
    c.close()
def lausche(p, f):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", p)); s.listen(5)
    while True: threading.Thread(target=f, args=(s.accept()[0],), daemon=True).start()
threading.Thread(target=lausche, args=(P, bed), daemon=True).start(); threading.Thread(target=lausche, args=(SP, sysman), daemon=True).start()
log("bereit")
for z in sys.stdin:
    z = z.strip(); log("BEFEHL", z)
    if z == "kick":
        with sperre:
            for x in list(da): x.c.shutdown(2)
    if z == "stille": stille = True
