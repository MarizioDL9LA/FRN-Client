"""Startprogramm fuer die Windows-Version (wird von der Verknuepfung mit pythonw.exe gestartet)."""
import os
import runpy
import sys
import traceback

sys.frozen = True            # fertiges Programm: Einstellungen in %APPDATA%\FRN-Client
APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app")
sys.path.insert(0, APP)
try:
    runpy.run_path(os.path.join(APP, "frn_client.py"), run_name="__main__")
except SystemExit:
    pass
except Exception:
    ordner = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "FRN-Client")
    os.makedirs(ordner, exist_ok=True)
    text = traceback.format_exc()
    with open(os.path.join(ordner, "start_fehler.log"), "w", encoding="utf-8") as f:
        f.write(text)
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, "FRN-Client konnte nicht starten:\n\n" + text[-1500:],
                                         "FRN-Client", 0x10)
    except Exception:
        pass
finally:
    # Hart beenden: Haengt beim Aufraeumen noch ein Ton- oder Netzfaden, bliebe pythonw.exe
    # unsichtbar laufen und sperrte die Programmdateien (dann scheitert das naechste Setup).
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(0)
