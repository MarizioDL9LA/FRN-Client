"""Gateway im kompletten Programm: Anmeldung, Funk -> Netz, Netz -> Funk, Serverausfall mit Neuverbindung,
Einstellungen mit Test, Beenden. Startet den FRN-Server aus SERVERDIR selbst (Port 10024 muss frei sein)."""
import array
import math
import os
import pty
import subprocess
import sys
import threading
import time
import tty

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frn_client as fc                                 # noqa: E402
fc.DATEN = os.environ["HOME"]
fc.EINSTELLUNGEN = os.path.join(fc.DATEN, "gui_einstellungen.txt")
if os.path.exists(fc.EINSTELLUNGEN):
    os.remove(fc.EINSTELLUNGEN)
from frn_protokoll import FrnClient                     # noqa: E402
from gsm_codec import Enkoder                           # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

SRV = os.environ["SERVERDIR"]
FEHLER, PTT, FENSTER = [], [], []
T0 = time.monotonic()


def pruefe(text, ok, wert=""):
    print(f"[{time.monotonic() - T0:6.2f}] {'OK     ' if ok else 'FEHLER '}{text}  ({wert})", flush=True)
    if not ok:
        FEHLER.append(text)


def server():
    return subprocess.Popen(["./FRNServerConsole.Linux-amd64.r7348", "debug", "server.ini"], cwd=SRV,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


meister, sklave = pty.openpty()
tty.setraw(sklave)


def relais():
    while True:
        d = os.read(meister, 4)
        if len(d) == 4 and (not PTT or PTT[-1][1] != d[2]):
            PTT.append((time.monotonic(), d[2]))


threading.Thread(target=relais, daemon=True).start()


def sinus(hz, sek):
    return array.array("h", [int(12000 * math.sin(2 * math.pi * hz * i / 8000)) for i in range(int(8000 * sek))])


def auf_rx(a):
    p = subprocess.Popen(["pacat", "--device=funk_rx", "--format=s16le", "--rate=8000", "--channels=1",
                          "--latency-msec=50"], stdin=subprocess.PIPE)
    threading.Thread(target=lambda: (p.stdin.write(a.tobytes()), p.stdin.close()), daemon=True).start()


def lauf(sek, bis=None):
    ende = time.monotonic() + sek
    while time.monotonic() < ende:
        app.processEvents()
        if bis and bis():
            return True
        time.sleep(0.01)
    return False


for n in ("warning", "information", "question", "critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: FENSTER.append(a[1:])))
sp = server()
time.sleep(1)
fc.sprachen.installieren("de")
app = QApplication([])
e = fc.lade_einstellungen()
e.update(email="gate@example.org", passwort="X", rufzeichen="TE5T, Gate", stadt="Test", server="127.0.0.1",
         port="10024", raum="Room", letzte_server="127.0.0.1:10024", sysman="127.0.0.1:1", update_pruefen="0",
         auto_verbinden="1", gateway="1", gw_band="446.03125FM", gw_antwort="Hier ist ein Gateway", gw_ptt="relais", gw_ptt_port=os.ttyname(sklave),
         ptt_seriell=os.ttyname(sklave))
fc.speichere_einstellungen(e)
w = fc.Hauptfenster()
w.show()
pruefe("automatisch verbunden", lauf(5, lambda: w.client and w.client.lauf and w.teilnehmer.topLevelItemCount()))
pruefe("Anzeige bereit", w.gw_anzeige.isVisible() and "bereit" in w.gw_anzeige.text(), w.gw_anzeige.text())
pruefe("Sprechtaster an derselben Schnittstelle abgeschaltet", w._taste_seriell is None)

gehoert = []
geg = FrnClient(lambda a, d: gehoert.append(1) if a == "spricht" else None, logdatei=os.devnull)
KONTO = dict(email="pc@example.org", rufzeichen="TE1T, PC", raum="Room", land="Germany", stadt="T", beschreibung="x")
geg.verbinden("127.0.0.1", 10024, KONTO, "X")
lauf(1)
auf_rx(sinus(600, 1.5))
pruefe("Funk -> Netz: Anzeige TX", lauf(3, lambda: w._rxtx_modus == "tx"), w.rxtx.text())
w.grab().save(os.path.join(fc.DATEN, "gui_tx.png"))
pruefe("Quittung auf Funk", lauf(5, lambda: PTT and PTT[-1][1] == 1), len(gehoert))
pruefe("danach Ruhe", lauf(4, lambda: PTT[-1][1] == 0 and w._rxtx_modus == "ruhe"))
pruefe("Raum hat den Ton gehört", len(gehoert) >= 7, len(gehoert))


def sprich():
    geg.senden_start()
    geg.sendeerlaubnis.wait(3)
    enk, a = Enkoder(), sinus(700, 2)
    for i in range(0, len(a), 1600):
        geg.sende_ton(enk.paket(a[i:i + 1600].tobytes()))
        time.sleep(0.2)
    geg.senden_ende()


chat = []
geg.melde = lambda a, d: chat.append(d["text"]) if a == "chat" else gehoert.append(1) if a == "spricht" else None
for _ in range(2):
    geg.chat("Hallo", an_id=w.client.eigene_id)
    lauf(1)
pruefe("Privatnachricht einmal beantwortet", chat == ["Hier ist ein Gateway"], chat)
w._ereignis("gw_dtmf", ("*01#", "", "Test"))
pruefe("DTMF: wechselt in den Raum Test", lauf(12, lambda: w.client and w.client.lauf and w.client.raum == "Test"))
lauf(1)
w._ereignis("gw_dtmf", ("*02#", "127.0.0.1:10024", "Room"))
pruefe("DTMF: mit Server zurück nach Room", lauf(12, lambda: w.client and w.client.lauf and w.client.raum == "Room"))
pruefe("dabei kein Meldungsfenster", not FENSTER, FENSTER)
lauf(1)

threading.Thread(target=sprich, daemon=True).start()
pruefe("Netz -> Funk: PTT ein, Anzeige RX", lauf(3, lambda: PTT[-1][1] == 1 and w._rxtx_modus == "rx"), w.gw_anzeige.text())
lauf(1)
w.grab().save(os.path.join(fc.DATEN, "gui_rx.png"))
pruefe("PTT wieder aus", lauf(6, lambda: PTT[-1][1] == 0))
lauf(2)

sp.kill()                                               # Server fällt aus
sp.wait()
geg.lauf = False
pruefe("Ausfall bemerkt", lauf(6, lambda: not w.client.lauf))
lauf(8)
pruefe("kein Meldungsfenster, das alles anhält", not FENSTER, FENSTER)
sp = server()
pruefe("verbindet sich von selbst neu", lauf(32, lambda: w.client and w.client.lauf))
w.trennen()

d = {}


def im_dialog():
    dlg = app.activeModalWidget()
    g = dlg.gateway_seite
    g.t_start.setChecked(True)
    lauf(2, lambda: "Bereit" in g.t_text.text())
    d["bereit"] = g.t_text.text()
    n = len(PTT)
    g.t_ptt.click()
    lauf(4, lambda: len(PTT) >= n + 2)
    d["dauer"] = round(PTT[-1][0] - PTT[n][0], 1) if len(PTT) >= n + 2 else None
    dlg.accept()


fc.QTimer.singleShot(500, im_dialog)
w.einstellungen()
pruefe("Test im Dialog", "Bereit" in d.get("bereit", "") and d["dauer"] and 2 < d["dauer"] < 4.5, d)
lauf(1.5)
pruefe("Gateway läuft nach dem Dialog wieder", w.gateway.aus is not None)
w.gateway.spiele_pcm(bytes(80000))
lauf(1)
an = PTT[-1][1]
w.close()
time.sleep(0.2)
pruefe("Programm beenden schaltet PTT aus", an == 1 and PTT[-1][1] == 0)
sp.kill()
print("ERGEBNIS:", "ALLES OK" if not FEHLER else f"{len(FEHLER)} FEHLER: {FEHLER}", flush=True)
os._exit(1 if FEHLER else 0)
