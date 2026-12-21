# Mitgelieferte Bausteine und ihre Lizenzen

Der FRN-Client selbst steht unter der **GNU General Public License v3 oder neuer** (siehe `LICENSE`).
Die fertigen Installationspakete enthalten zusätzlich diese freien Bausteine. Ihre Lizenztexte liegen im Ordner `LIZENZEN/`.

| Baustein | Wofür | Lizenz | Text |
|---|---|---|---|
| Python 3 | Programmiersprache (im Windows- und Mac-Paket enthalten) | PSF License | `LIZENZEN/Python.txt` |
| Qt for Python (PySide6, shiboken6) | Fenster und Bedienelemente | LGPL v3 | `LIZENZEN/Qt-PySide6-LGPL-3.txt`, `LIZENZEN/GPL-3.txt` |
| python-sounddevice | Tonein- und -ausgabe | MIT | `LIZENZEN/sounddevice.txt` |
| PortAudio | Tonein- und -ausgabe (Bibliothek) | MIT-artig | `LIZENZEN/PortAudio.txt` |
| cffi, pycparser | Hilfsbibliotheken für sounddevice | MIT / BSD | `LIZENZEN/cffi.txt`, `LIZENZEN/pycparser.txt` |
| libgsm 1.0 (TU Berlin) | GSM-06.10-Sprachcodec | freie Lizenz der TU Berlin | `LIZENZEN/libgsm.txt` |
| Stimme „Thorsten“ (Thorsten-Voice) | Stundenansage (`ansagen/`) | CC0 1.0 | `LIZENZEN/Thorsten-Stimme.txt`, `LIZENZEN/CC0-1.0.txt` |

Qt (PySide6) liegt in den Paketen als eigene, austauschbare Bibliotheksdateien bei, wie es die LGPL verlangt.
Der Quelltext von Qt for Python: https://code.qt.io/cgit/pyside/pyside-setup.git/

Nur zum Bauen benutzt (nicht im Programm enthalten): PyInstaller (Mac), NSIS (Windows-Installer), Piper TTS (Ansagen erzeugen).
Signaltöne und Programmsymbol erzeugt der Client bzw. `bau/symbol_erzeugen.py` selbst.
