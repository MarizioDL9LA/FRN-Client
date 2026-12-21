"""Startprogramm fuer die Linux-Version (wird vom Skript ./FRN-Client aufgerufen)."""
import ctypes.util
import os
import runpy
import sys
import traceback

sys.frozen = True            # fertiges Programm: Einstellungen in ~/.config/frn-client
HIER = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HIER, "app")
PYLIB = os.path.join(HIER, "python", "lib")
sys.path.insert(0, APP)
os.environ.setdefault("FRN_LIBGSM", os.path.join(APP, "libgsm.so"))

# sounddevice sucht PortAudio mit find_library: die mitgelieferte nehmen
_orig = ctypes.util.find_library


def _finde(name):
    if name == "portaudio":
        for f in ("libportaudio.so.2", "libportaudio.so"):
            p = os.path.join(PYLIB, f)
            if os.path.exists(p):
                return p
    return _orig(name)


ctypes.util.find_library = _finde
try:
    runpy.run_path(os.path.join(APP, "frn_client.py"), run_name="__main__")
except SystemExit:
    pass
except Exception:
    ordner = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "frn-client")
    os.makedirs(ordner, exist_ok=True)
    text = traceback.format_exc()
    with open(os.path.join(ordner, "start_fehler.log"), "w", encoding="utf-8") as f:
        f.write(text)
    sys.stderr.write("FRN-Client konnte nicht starten:\n" + text)
    sys.exit(1)
