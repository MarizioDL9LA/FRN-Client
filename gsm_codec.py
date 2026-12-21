"""
GSM 06.10 (Variante WAV49) ueber die freie Bibliothek libgsm.

FRN schickt pro Tonpaket 325 Byte = 5 Bloecke zu je 65 Byte.
Jeder 65-Byte-Block enthaelt zwei GSM-Rahmen (33 + 32 Byte) und
ergibt 320 Abtastwerte (40 ms bei 8000 Hz). Ein Paket = 200 ms Ton.

Die Bibliothek wird so gesucht:
  1. Umgebungsvariable FRN_LIBGSM (voller Pfad)
  2. libgsm.dylib / libgsm.so / gsm.dll im Programmordner
  3. Homebrew (/opt/homebrew/lib, /usr/local/lib)
  4. Systembibliothek (Linux: libgsm.so.1)
"""

import ctypes
import ctypes.util
import os
import sys

GSM_OPT_WAV49 = 4
BLOCK_BYTES = 65
BLOCK_SAMPLES = 320
PAKET_BYTES = 5 * BLOCK_BYTES

HIER = os.path.dirname(os.path.abspath(__file__))


def _kandidaten():
    if os.environ.get("FRN_LIBGSM"):
        yield os.environ["FRN_LIBGSM"]
    ordner = [HIER]
    if getattr(sys, "_MEIPASS", None):            # fertiges Programm (PyInstaller)
        ordner.insert(0, sys._MEIPASS)
    for o in ordner:
        for name in ("libgsm.dylib", "libgsm.so", "libgsm.so.1", "gsm.dll", "libgsm.dll"):
            yield os.path.join(o, name)
    if sys.platform == "darwin":
        yield "/opt/homebrew/lib/libgsm.dylib"
        yield "/usr/local/lib/libgsm.dylib"
    gefunden = ctypes.util.find_library("gsm")
    if gefunden:
        yield gefunden
    yield "libgsm.so.1"


def _lade():
    fehler = []
    for pfad in _kandidaten():
        if os.path.isabs(pfad) and not os.path.exists(pfad):
            continue
        try:
            lib = ctypes.CDLL(pfad)
        except OSError as e:
            fehler.append(f"{pfad}: {e}")
            continue
        lib.gsm_create.restype = ctypes.c_void_p
        lib.gsm_destroy.argtypes = [ctypes.c_void_p]
        lib.gsm_option.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
        lib.gsm_decode.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_short)]
        lib.gsm_encode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_short), ctypes.c_char_p]
        return lib, pfad
    raise OSError("libgsm nicht gefunden. " + "; ".join(fehler))


_lib = None
_pfad = None


def bibliothek():
    global _lib, _pfad
    if _lib is None:
        _lib, _pfad = _lade()
    return _lib, _pfad


class _Basis:
    def __init__(self):
        self.lib, _ = bibliothek()
        self.h = self.lib.gsm_create()
        if not self.h:
            raise OSError("gsm_create fehlgeschlagen")
        eins = ctypes.c_int(1)
        if self.lib.gsm_option(self.h, GSM_OPT_WAV49, ctypes.byref(eins)) == -1:
            raise OSError("Diese libgsm kann kein WAV49 (mit -DWAV49 neu bauen).")

    def __del__(self):
        if getattr(self, "h", None):
            self.lib.gsm_destroy(self.h)
            self.h = None


class Dekoder(_Basis):
    def paket(self, daten):
        """325 Byte GSM -> 1600 Abtastwerte (16 Bit, mono) als bytes."""
        puffer = (ctypes.c_short * (5 * BLOCK_SAMPLES))()
        for b in range(5):
            block = daten[b * BLOCK_BYTES:(b + 1) * BLOCK_BYTES]
            ziel = ctypes.cast(ctypes.byref(puffer, b * BLOCK_SAMPLES * 2),
                               ctypes.POINTER(ctypes.c_short))
            ziel2 = ctypes.cast(ctypes.byref(puffer, (b * BLOCK_SAMPLES + 160) * 2),
                                ctypes.POINTER(ctypes.c_short))
            self.lib.gsm_decode(self.h, block[:33], ziel)
            self.lib.gsm_decode(self.h, block[33:], ziel2)
        return bytes(puffer)


class Enkoder(_Basis):
    def paket(self, pcm):
        """1600 Abtastwerte (3200 Byte, 16 Bit mono) -> 325 Byte GSM."""
        ein = (ctypes.c_short * (5 * BLOCK_SAMPLES)).from_buffer_copy(pcm)
        aus = ctypes.create_string_buffer(PAKET_BYTES)
        for b in range(5):
            quelle = ctypes.cast(ctypes.byref(ein, b * BLOCK_SAMPLES * 2),
                                 ctypes.POINTER(ctypes.c_short))
            quelle2 = ctypes.cast(ctypes.byref(ein, (b * BLOCK_SAMPLES + 160) * 2),
                                  ctypes.POINTER(ctypes.c_short))
            ziel = ctypes.cast(ctypes.byref(aus, b * BLOCK_BYTES), ctypes.c_char_p)
            ziel2 = ctypes.cast(ctypes.byref(aus, b * BLOCK_BYTES + 32), ctypes.c_char_p)
            self.lib.gsm_encode(self.h, quelle, ziel)
            self.lib.gsm_encode(self.h, quelle2, ziel2)
        return aus.raw
