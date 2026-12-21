# Nachgebauter FRN-Server mit Parrot (nur zum Testen): Login, Teilnehmerliste, TX0/TX1/RX0, Echo.
import socket, threading, re, time, sys
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 10024
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", PORT)); s.listen(5)
LOG = open("/tmp/e2e/server_empfang.gsm", "wb")
def tn():
    return (b"\x03\x00\x002\r\n<S>0</S><M>0</M><ON>TEST, Linux</ON><ID>ME1</ID>\r\n"
            b"<S>0</S><M>0</M><ON>PARROT, Echo</ON><BC>Parrot</BC><ID>PA1</ID>\r\n")
def bed(c):
    puf = b""
    def zeile():
        nonlocal puf
        while b"\r\n" not in puf:
            d = c.recv(65536)
            if not d: raise ConnectionError
            puf += d
        z, puf = puf.split(b"\r\n", 1); return z
    def roh(n):
        nonlocal puf
        while len(puf) < n:
            d = c.recv(65536)
            if not d: raise ConnectionError
            puf += d
        r, puf = puf[:n], puf[n:]; return r
    l = zeile().decode("latin-1")
    nt = re.search(r"<NT>(.*?)</NT>", l).group(1)
    c.sendall(f"2014003\r\n<AL>OK</AL><ID>ME1</ID><NT>{nt}</NT>\r\n".encode("latin-1"))
    c.sendall(tn()); c.sendall(b"\x051\r\nTest\r\n")
    aufnahme = []
    try:
        while True:
            z = zeile()
            if z == b"TX0":
                print("TX0 -> Sendeerlaubnis", flush=True); aufnahme = []
                c.sendall(b"\x01\x00\x00")
            elif z == b"TX1":
                g = roh(325); aufnahme.append(g); LOG.write(g); LOG.flush()
            elif z == b"RX0":
                print(f"RX0: {len(aufnahme)} Tonpakete empfangen", flush=True)
                pak = aufnahme; aufnahme = []
                def echo(pak=pak):
                    time.sleep(0.8)
                    for g in pak:
                        c.sendall(b"\x02\x00\x02" + g); time.sleep(0.2)
                    print("Parrot fertig", flush=True)
                if pak: threading.Thread(target=echo, daemon=True).start()
            elif z in (b"P",) or z.startswith(b"ST:"):
                pass
            else:
                print("<<", z[:60], flush=True)
    except (ConnectionError, OSError):
        print("Verbindung zu", flush=True)
while True:
    c, _ = s.accept(); threading.Thread(target=bed, args=(c,), daemon=True).start()
