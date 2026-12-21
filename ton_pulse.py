"""
Ton unter Linux direkt ueber PulseAudio (laeuft auch mit PipeWire, ueber pipewire-pulse).

Viele Linux-Rechner (besonders virtuelle Maschinen) kommen mit ALSA/PortAudio bei 8000 Hz
nicht zurecht. PulseAudio rechnet selbst um und nimmt das Geraet, das in den
Linux-Toneinstellungen gewaehlt ist. Die Klassen verhalten sich wie
sounddevice.RawOutputStream / RawInputStream (nur das, was der FRN-Client braucht).
Benutzt nur libpulse-simple.so.0 (ctypes), keine weiteren Pakete.
"""

import ctypes
import threading

PA_SAMPLE_S16LE = 3
PA_STREAM_PLAYBACK = 1
PA_STREAM_RECORD = 2
_ALLES = 0xFFFFFFFF          # (uint32)-1 = PulseAudio waehlt selbst


class _Spec(ctypes.Structure):
    _fields_ = [("format", ctypes.c_int), ("rate", ctypes.c_uint32), ("channels", ctypes.c_uint8)]


class _Attr(ctypes.Structure):
    _fields_ = [("maxlength", ctypes.c_uint32), ("tlength", ctypes.c_uint32), ("prebuf", ctypes.c_uint32),
                ("minreq", ctypes.c_uint32), ("fragsize", ctypes.c_uint32)]


_lib = None


def _laden():
    global _lib
    if _lib is None:
        lib = ctypes.CDLL("libpulse-simple.so.0")
        lib.pa_simple_new.restype = ctypes.c_void_p
        lib.pa_simple_new.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p,
                                      ctypes.c_char_p, ctypes.POINTER(_Spec), ctypes.c_void_p,
                                      ctypes.POINTER(_Attr), ctypes.POINTER(ctypes.c_int)]
        for name in ("pa_simple_write", "pa_simple_read"):
            f = getattr(lib, name)
            f.restype = ctypes.c_int
            f.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_int)]
        lib.pa_simple_drain.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
        lib.pa_simple_free.argtypes = [ctypes.c_void_p]
        lib.pa_simple_free.restype = None
        pulse = ctypes.CDLL("libpulse.so.0")
        pulse.pa_strerror.restype = ctypes.c_char_p
        pulse.pa_strerror.argtypes = [ctypes.c_int]
        lib.text = lambda n: (pulse.pa_strerror(n) or b"?").decode("utf-8", "replace")
        _lib = lib
    return _lib


def verfuegbar():
    """True, wenn libpulse-simple da ist und ein PulseAudio-/PipeWire-Dienst antwortet."""
    try:
        s = _Strom(PA_STREAM_PLAYBACK, 8000)
        s.close()
        return True
    except Exception:
        return False


class _Strom:
    def __init__(self, richtung, samplerate, channels=1, dtype="int16", blocksize=0, device=None,
                 latency=None, callback=None, **_):
        lib = _laden()
        self._lib = lib
        self.richtung = richtung
        self.cb = callback
        self.kanaele = channels
        self.n = blocksize or samplerate // 10
        bps = samplerate * channels * 2
        spec = _Spec(PA_SAMPLE_S16LE, samplerate, channels)
        attr = _Attr(_ALLES, _ALLES, _ALLES, _ALLES, _ALLES)
        if richtung == PA_STREAM_PLAYBACK:
            attr.tlength = int(bps * (0.3 if latency == "high" else 0.15))
        else:
            attr.fragsize = self.n * channels * 2
        fehler = ctypes.c_int(0)
        name = b"FRN-Ton" if richtung == PA_STREAM_PLAYBACK else b"FRN-Mikrofon"
        self.s = lib.pa_simple_new(None, b"FRN-Client", richtung, None, name, ctypes.byref(spec), None,
                                   ctypes.byref(attr), ctypes.byref(fehler))
        if not self.s:
            raise OSError(f"PulseAudio: {lib.text(fehler.value)}")
        self._lauf = False
        self._faden = None

    # --- wie sounddevice
    def start(self):
        if self.cb and not self._lauf:
            self._lauf = True
            self._faden = threading.Thread(target=self._schleife, daemon=True)
            self._faden.start()

    def _schleife(self):
        groesse = self.n * self.kanaele * 2
        fehler = ctypes.c_int(0)
        if self.richtung == PA_STREAM_PLAYBACK:
            buf = bytearray(groesse)
            while self._lauf:
                try:
                    self.cb(buf, self.n, None, None)
                except Exception:
                    buf[:] = bytes(groesse)
                daten = bytes(buf)
                if self._lib.pa_simple_write(self.s, daten, groesse, ctypes.byref(fehler)) < 0:
                    break
        else:
            buf = ctypes.create_string_buffer(groesse)
            while self._lauf:
                if self._lib.pa_simple_read(self.s, buf, groesse, ctypes.byref(fehler)) < 0:
                    break
                try:
                    self.cb(buf.raw, self.n, None, None)
                except Exception:
                    pass

    def write(self, daten):
        daten = bytes(daten)
        fehler = ctypes.c_int(0)
        if self._lib.pa_simple_write(self.s, daten, len(daten), ctypes.byref(fehler)) < 0:
            raise OSError(f"PulseAudio: {self._lib.text(fehler.value)}")

    def stop(self):
        self._lauf = False
        if self._faden:
            self._faden.join(3)

    abort = stop

    def close(self):
        self.stop()
        if self.s and not (self._faden and self._faden.is_alive()):
            self._lib.pa_simple_free(self.s)
        self.s = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.s and self.richtung == PA_STREAM_PLAYBACK:
            fehler = ctypes.c_int(0)
            self._lib.pa_simple_drain(self.s, ctypes.byref(fehler))
        self.close()


class RawOutputStream(_Strom):
    def __init__(self, **k):
        super().__init__(PA_STREAM_PLAYBACK, **k)


class RawInputStream(_Strom):
    def __init__(self, **k):
        super().__init__(PA_STREAM_RECORD, **k)
