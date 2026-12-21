import os, sys, time, threading
exec(open('/opt/frn-client/start.py').read().split('try:')[0].replace('__file__', repr('/opt/frn-client/start.py')))
import frn_client as fc
GERAET = os.environ.get("GERAET", "")
fc.sprachen.installieren(os.environ.get("SPRACHE", "de"))
e = fc.lade_einstellungen()
e.update(email="test@example.org", passwort="x", rufzeichen="TEST, Linux", stadt="Testort",
         eingabe_geraet=GERAET, ausgabe_geraet=GERAET, server="127.0.0.1", port="10024",
         letzte_server="127.0.0.1:10024", sysman="127.0.0.1:1")
fc.speichere_einstellungen(e)
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
fc.QMessageBox.warning = staticmethod(lambda *a: print("WARNUNG", a[1:], flush=True))
app = QApplication([]); w = fc.Hauptfenster(); w.show()
w._passwort_holen = lambda: "x"
schritte = []
def log(t): print(f"[{time.strftime('%H:%M:%S')}] {t}", flush=True)
def s1():
    w.server.setCurrentText("127.0.0.1:10024"); w.verbinden(); log(f"verbunden: {bool(w.client and w.client.lauf)}, Ton: {w.ton is not None}")
def s2(): log("PTT drücken"); w._taste_gedrueckt()
def s3(): log(f"senden aktiv: {w.ton.senden_aktiv}, Anzeige: {w._rxtx_modus}"); log("PTT loslassen"); w._taste_losgelassen()
def s4(): log(f"nach Loslassen: senden_aktiv={w.ton.senden_aktiv}, Anzeige={w._rxtx_modus}")
def s5():
    a = w.ton.ausgabe; log(f"Echo vorbei: Lücken={a.aussetzer}, Geräte-Aussetzer={a.geraet_aussetzer}")
    chat = w.chat.toPlainText().strip().splitlines(); log("Chat: " + " | ".join(chat[-3:]))
    w.trennen(); log("getrennt"); app.quit()
for t, f in ((1500, s1), (4000, s2), (7500, s3), (8500, s4), (14000, s5)):
    QTimer.singleShot(t, f)
QTimer.singleShot(20000, app.quit)
app.exec()
os._exit(0)
