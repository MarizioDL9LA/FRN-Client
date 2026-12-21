"""
Passwort sicher im Schluesselbund des Systems ablegen.

Mac:      macOS-Schluesselbund (Programm "Schluesselbundverwaltung"),
          Eintrag "FRN-Client".
Andere:   Python-Paket "keyring", falls installiert (Windows-Anmeldeinformationen,
          Linux-Schluesselring). Sonst wird nichts gespeichert.
"""

import subprocess
import sys

DIENST = "FRN-Client"


def _keyring():
    try:
        import keyring  # noqa: F401
        return keyring
    except ImportError:
        return None


def laden(konto):
    if sys.platform == "darwin":
        r = subprocess.run(["security", "find-generic-password", "-s", DIENST,
                            "-a", konto, "-w"], capture_output=True, text=True)
        return r.stdout.rstrip("\n") if r.returncode == 0 else None
    kr = _keyring()
    return kr.get_password(DIENST, konto) if kr else None


def speichern(konto, passwort):
    if sys.platform == "darwin":
        r = subprocess.run(["security", "add-generic-password", "-U", "-s", DIENST,
                            "-a", konto, "-l", f"{DIENST} ({konto})", "-w", passwort],
                           capture_output=True, text=True)
        return r.returncode == 0
    kr = _keyring()
    if kr:
        kr.set_password(DIENST, konto, passwort)
        return True
    return False


def loeschen(konto):
    if sys.platform == "darwin":
        r = subprocess.run(["security", "delete-generic-password", "-s", DIENST,
                            "-a", konto], capture_output=True, text=True)
        return r.returncode == 0
    kr = _keyring()
    if kr:
        try:
            kr.delete_password(DIENST, konto)
            return True
        except Exception:
            return False
    return False
