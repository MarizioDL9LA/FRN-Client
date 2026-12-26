"""Sprechtaste außerhalb des Fensters: Taste im Hintergrund und Taster an einer seriellen Schnittstelle.

Beides läuft in eigenen Fäden und fragt den Zustand alle 20 ms ab. Bei einer Änderung wird
melde(True) (gedrückt) bzw. melde(False) (losgelassen) aufgerufen; das Hauptfenster leitet das
in den Qt-Faden weiter.

Taste im Hintergrund:
  Windows  GetAsyncKeyState (keine Rechte nötig)
  macOS    CGEventSourceKeyState (braucht die Freigabe „Eingabeüberwachung“)
  Linux    XQueryKeymap über X11/XWayland (unter reinem Wayland nur, solange ein X-Fenster vorne ist)
Die Taste wird nicht abgefangen, andere Programme bekommen sie weiter.

Serielle Schnittstelle (RS232 intern, USB-Seriell z. B. FTDI, Prolific, CH340):
  DTR und RTS werden eingeschaltet und dienen als Versorgung für den Taster. Der Taster verbindet
  sie mit einer Eingangsleitung: CTS (Pin 8 am 9-poligen Stecker), DSR (Pin 6), DCD (Pin 1) oder RI (Pin 9).
"""
import ctypes
import ctypes.util
import sys
import threading
import time

TAKT = 0.02

# ---------------------------------------------------------------- Qt-Tastencode -> Systemcode
# Qt-Werte (stabil): Key_F1 = 0x01000030, Key_Pause = 0x01000008, ...
_QT_F1 = 0x01000030
_QT = {
    "pause": 0x01000008, "druck": 0x01000009, "pos1": 0x01000010, "ende": 0x01000011,
    "links": 0x01000012, "hoch": 0x01000013, "rechts": 0x01000014, "runter": 0x01000015,
    "bildauf": 0x01000016, "bildab": 0x01000017, "umschalt": 0x01000020, "strg": 0x01000021,
    "meta": 0x01000022, "alt": 0x01000023, "feststell": 0x01000024, "num": 0x01000025,
    "rollen": 0x01000026, "menue": 0x01000055, "einfg": 0x01000006, "entf": 0x01000007,
}
_WIN = {"pause": 0x13, "druck": 0x2C, "pos1": 0x24, "ende": 0x23, "links": 0x25, "hoch": 0x26,
        "rechts": 0x27, "runter": 0x28, "bildauf": 0x21, "bildab": 0x22, "umschalt": 0x10,
        "strg": 0x11, "meta": 0x5B, "alt": 0x12, "feststell": 0x14, "num": 0x90, "rollen": 0x91,
        "menue": 0x5D, "einfg": 0x2D, "entf": 0x2E}
# macOS: Qt::Key_Control = Befehlstaste (cmd), Qt::Key_Meta = ctrl
_MAC = {"pos1": 0x73, "ende": 0x77, "links": 0x7B, "hoch": 0x7E, "rechts": 0x7C, "runter": 0x7D,
        "bildauf": 0x74, "bildab": 0x79, "umschalt": 0x38, "strg": 0x37, "meta": 0x3B, "alt": 0x3A,
        "feststell": 0x39, "einfg": 0x72, "entf": 0x75}
_MAC_F = [0x7A, 0x78, 0x63, 0x76, 0x60, 0x61, 0x62, 0x64, 0x65, 0x6D, 0x67, 0x6F,
          0x69, 0x6B, 0x71, 0x6A, 0x40, 0x4F, 0x50, 0x5A]
_X11 = {"pause": 0xFF13, "druck": 0xFF61, "pos1": 0xFF50, "ende": 0xFF57, "links": 0xFF51,
        "hoch": 0xFF52, "rechts": 0xFF53, "runter": 0xFF54, "bildauf": 0xFF55, "bildab": 0xFF56,
        "umschalt": 0xFFE1, "strg": 0xFFE3, "meta": 0xFFEB, "alt": 0xFFE9, "feststell": 0xFFE5,
        "num": 0xFF7F, "rollen": 0xFF14, "menue": 0xFF67, "einfg": 0xFF63, "entf": 0xFFFF}
# Bei Umschalt/Strg/Alt auch die rechte Taste (X11: eigene Codes)
_X11_RECHTS = {0xFFE1: 0xFFE2, 0xFFE3: 0xFFE4, 0xFFE9: 0xFFEA, 0xFFEB: 0xFFEC}


def schreibtaste(qt_code):
    """True für Tasten, die man beim Schreiben braucht (Leertaste, Buchstaben, Ziffern, Zeichen,
    Enter, Tab, Rücktaste). Die wirken nur, wenn der FRN-Client vorne ist, sonst würde Tippen
    in anderen Programmen senden."""
    if 0x20 <= qt_code <= 0xFF:
        return True
    return qt_code in (0x01000001, 0x01000003, 0x01000004, 0x01000005)   # Tab, Rück, Enter, Enter(Ziffernblock)


def systemcode(qt_code, nativ=0):
    """Code der Taste für das laufende System, oder 0, wenn unbekannt."""
    if nativ:
        return nativ
    name = next((n for n, c in _QT.items() if c == qt_code), None)
    f = qt_code - _QT_F1 if _QT_F1 <= qt_code < _QT_F1 + 24 else -1
    if sys.platform == "win32":
        return 0x70 + f if f >= 0 else _WIN.get(name, 0)
    if sys.platform == "darwin":
        if 0 <= f < len(_MAC_F):
            return _MAC_F[f]
        return _MAC.get(name, 0)
    return 0xFFBE + f if f >= 0 else _X11.get(name, 0)


# ---------------------------------------------------------------- Abfrage je System
def _abfrage_windows(code):
    user32 = ctypes.windll.user32
    user32.GetAsyncKeyState.restype = ctypes.c_short
    return lambda: bool(user32.GetAsyncKeyState(code) & 0x8000)


def _abfrage_mac(code):
    try:
        cg = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    except OSError:
        cg = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
    cg.CGEventSourceKeyState.restype = ctypes.c_bool
    cg.CGEventSourceKeyState.argtypes = [ctypes.c_int32, ctypes.c_uint16]
    try:                                          # Freigabe „Eingabeüberwachung“ (ab macOS 10.15)
        cg.CGPreflightListenEventAccess.restype = ctypes.c_bool
        if not cg.CGPreflightListenEventAccess():
            cg.CGRequestListenEventAccess.restype = ctypes.c_bool
            cg.CGRequestListenEventAccess()      # macOS fragt; wirkt nach dem nächsten Start
            raise RuntimeError("Freigabe Eingabeüberwachung fehlt")
    except AttributeError:
        pass
    return lambda: bool(cg.CGEventSourceKeyState(1, code))     # 1 = Zustand der Tastatur selbst


def _abfrage_x11(code):
    name = ctypes.util.find_library("X11") or "libX11.so.6"
    x = ctypes.cdll.LoadLibrary(name)
    x.XOpenDisplay.restype = ctypes.c_void_p
    x.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    x.XKeysymToKeycode.restype = ctypes.c_ubyte
    x.XQueryKeymap.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    anzeige = x.XOpenDisplay(None)
    if not anzeige:
        raise RuntimeError("keine X11-Anzeige")
    codes = [x.XKeysymToKeycode(anzeige, s) for s in (code, _X11_RECHTS.get(code, 0)) if s]
    codes = [c for c in codes if c]
    if not codes:
        raise RuntimeError("Taste auf dieser Tastatur unbekannt")
    feld = ctypes.create_string_buffer(32)

    def gedrueckt():
        x.XQueryKeymap(anzeige, feld)
        return any(feld.raw[c // 8] & (1 << (c % 8)) for c in codes)
    return gedrueckt


class _Abfrage(threading.Thread):
    def __init__(self, lesen, melde):
        super().__init__(daemon=True)
        self.lesen, self.melde = lesen, melde
        self.halt = threading.Event()
        self.fehler = None

    def run(self):
        alt = False
        while not self.halt.wait(TAKT):
            try:
                jetzt = bool(self.lesen())
            except Exception as f:          # z. B. Adapter abgezogen
                self.fehler = f
                jetzt = False
                if alt:
                    self.melde(False)
                return
            if jetzt != alt:
                alt = jetzt
                self.melde(jetzt)

    def stopp(self):
        self.halt.set()


def taste_starten(qt_code, nativ, melde):
    """Taste im Hintergrund abfragen. Gibt den Faden zurück oder wirft eine Ausnahme mit dem Grund."""
    if schreibtaste(qt_code):
        raise RuntimeError("Schreibtaste")
    code = systemcode(qt_code, nativ)
    if not code:
        raise RuntimeError("Taste unbekannt")
    if sys.platform == "win32":
        lesen = _abfrage_windows(code)
    elif sys.platform == "darwin":
        lesen = _abfrage_mac(code)
    else:
        lesen = _abfrage_x11(code)
    t = _Abfrage(lesen, melde)
    t.start()
    return t


# ---------------------------------------------------------------- serielle Schnittstelle
LEITUNGEN = ("CTS", "DSR", "DCD", "RI")


def serielle_ports():
    """Liste (Gerätename, Beschreibung) der vorhandenen seriellen Schnittstellen."""
    try:
        from serial.tools import list_ports
        return [(p.device, f"{p.device} – {p.description}" if p.description and p.description != "n/a"
                 else p.device) for p in sorted(list_ports.comports(), key=lambda p: p.device)]
    except Exception:
        return []


def seriell_starten(port, leitung, umgekehrt, melde):
    import serial
    s = serial.Serial()
    s.port = port
    s.baudrate = 9600
    s.dtr = True                 # Versorgung für den Taster
    s.rts = True
    s.open()
    feld = {"CTS": "cts", "DSR": "dsr", "DCD": "cd", "RI": "ri"}[leitung]

    def lesen():
        return getattr(s, feld) != bool(umgekehrt)
    t = _Abfrage(lesen, melde)
    t.schnittstelle = s
    alt_stopp = t.stopp

    def stopp():
        alt_stopp()
        try:
            s.close()
        except Exception:
            pass
    t.stopp = stopp
    t.start()
    return t
