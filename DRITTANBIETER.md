# Mitgelieferte Bausteine und ihre Lizenzen

Der FRN-Client selbst steht unter der **GNU General Public License v3 oder neuer** (siehe `LICENSE`).
Die fertigen Installationspakete enthalten zusätzlich diese freien Bausteine. Ihre Lizenztexte liegen im Ordner `LIZENZEN/`.

## In allen Paketen

| Baustein | Wofür | Lizenz | Text |
|---|---|---|---|
| Python 3 (Laufzeit und Standardbibliothek) | Programmiersprache | PSF License | `LIZENZEN/Python.txt` |
| Qt for Python (PySide6, shiboken6) mit Qt | Fenster und Bedienelemente | LGPL v3 | `LIZENZEN/Qt-PySide6-LGPL-3.txt`, `LIZENZEN/GPL-3.txt` |
| python-sounddevice | Tonein- und -ausgabe | MIT | `LIZENZEN/sounddevice.txt` |
| PortAudio | Tonein- und -ausgabe (Bibliothek) | MIT-artig | `LIZENZEN/PortAudio.txt` |
| cffi, pycparser | Hilfsbibliotheken für sounddevice | MIT / BSD-3-Clause | `LIZENZEN/cffi.txt`, `LIZENZEN/pycparser.txt` |
| libgsm 1.0 (TU Berlin) | GSM-06.10-Sprachcodec | freie Lizenz der TU Berlin | `LIZENZEN/libgsm.txt` |
| Deutsche Stimme (Piper „de_DE-thorsten-medium“) | Stundenansage (`ansagen/`) | CC0 1.0: Aufnahmen Thorsten-Voice CC0, Modell aus „nl_BE-rdh-medium“ (CC0, von Grund auf trainiert) | `LIZENZEN/Thorsten-Stimme.txt`, `LIZENZEN/CC0-1.0.txt` |
| Englische Stimme (Piper „en-us-libritts-high“, Sprecher 0) | Englische Stundenansage (`ansagen/en/`) | CC BY 4.0 (LibriTTS-Korpus, von Grund auf trainiert) | `LIZENZEN/LibriTTS-Stimme-en.txt` |
| Spanische Stimme (Piper „es-carlfm-x-low“) | Spanische Stundenansage (`ansagen/es/`) | gemeinfrei (Datensatz carlfm, von Grund auf trainiert) | `LIZENZEN/carlfm-Stimme-es.txt` |

Qt (PySide6) liegt in den Paketen als eigene, austauschbare Bibliotheksdateien bei, wie es die LGPL verlangt.
Quelltext von Qt for Python: https://code.qt.io/cgit/pyside/pyside-setup.git/

Qt enthält selbst Bausteine anderer Autoren (u. a. FreeType, HarfBuzz, libpng, libjpeg-turbo, libtiff, libwebp, zlib,
PCRE2, double-conversion, Unicode-Daten, Wayland-Protokolle; im Linux-Paket außerdem ICU). Alle sind freie Software
(MIT, BSD, Zlib, FTL, Apache 2.0, CC0, Unicode-Lizenz u. a.). Die vollständige Liste mit Lizenz, Copyright und Fundstelle
steht in `LIZENZEN/Qt-Fremdteile/Qt-Fremdteile.md`, die Lizenztexte in `LIZENZEN/Qt-Fremdteile/Lizenztexte/`.

## Nur im Windows-Paket

- Python für Windows (offizielle Ausgabe von python.org) bringt OpenSSL, libffi, bzip2, xz, zlib, expat und mpdecimal mit;
  deren Lizenzen stehen in `LIZENZEN/Python.txt` (gleich der `LICENSE.txt` von Python).
- `vcruntime140*.dll`, `msvcp140*.dll`, `concrt140.dll`, `vcamp140.dll`, `vccorlib140.dll`, `vcomp140.dll`: Microsoft-Visual-C++-Laufzeit, von Microsoft
  zur Weitergabe mit Programmen freigegeben; sie kommt unverändert aus der offiziellen Python- bzw. PySide6-Ausgabe.
- PortAudio als `libportaudio64bit.dll` aus python-sounddevice (ohne ASIO).
- Der Installer wird mit NSIS gebaut (zlib-Lizenz); dessen Installer-Rahmen steckt im Setup-Programm.

## Nur im Mac-Paket

- Python aus dem offiziellen macOS-Installationspaket von python.org; es bringt u. a. OpenSSL, libffi, xz, bzip2, zlib und
  expat mit, deren Lizenzen in `LIZENZEN/Python.txt` stehen.
- Programmstart über den PyInstaller-Bootloader (GPL v2 mit Ausnahme, die die Weitergabe mit beliebigen Programmen erlaubt).

## Nur im Linux-Paket

Die Python-Laufzeit von conda-forge (u. a. OpenSSL, libffi, zlib, xz, bzip2, zstd, ncurses, readline, libnsl, libxcrypt,
libuuid, expat, ca-certificates, packaging, libstdc++/libgcc mit GCC-Laufzeitausnahme, PortAudio) und einige
X11-Hilfsbibliotheken aus Ubuntu 22.04 (xcb-util-cursor/-image/-renderutil/-wm/-keysyms, libxcb-xkb, libxkbcommon-x11,
alle MIT-artig). Deren Lizenztexte liegen im Paket im Ordner `LIZENZEN-Linux/`. ALSA wird nicht mitgeliefert, sondern
vom System genommen.

## Nicht im Programm enthalten

Nur zum Bauen benutzt: PyInstaller (Mac), NSIS (Windows-Installer), Piper TTS (Ansagen erzeugen).
Signaltöne und Programmsymbol erzeugt der Client bzw. `bau/symbol_erzeugen.py` selbst.
