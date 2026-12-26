# Mitgelieferte Bausteine und ihre Lizenzen

Der FRN-Client selbst steht unter der **GNU General Public License v3 oder neuer** (siehe `LICENSE`).
Die fertigen Installationspakete enthalten zusätzlich diese freien Bausteine. Ihre Lizenztexte liegen im Ordner `LIZENZEN/`.

## In allen Paketen für Windows, macOS und Linux

| Baustein | Wofür | Lizenz | Text |
|---|---|---|---|
| Python 3 (Laufzeit und Standardbibliothek) | Programmiersprache | PSF License | `LIZENZEN/Python.txt` |
| In Python enthaltene Bausteine (u. a. expat, libmpdec/mpdecimal, mimalloc (nur Mac), OpenSSL, libffi, zlib, SipHash, strtod/dtoa, Mersenne Twister, Unicode-Daten) | Teil der Python-Laufzeit | jeweils freie Lizenz (MIT, BSD, Apache 2.0 u. a.) | `LIZENZEN/Python-Bestandteile-3.12.txt` (Windows, Linux), `LIZENZEN/Python-Bestandteile-3.13.txt` (Mac) |
| Qt for Python (PySide6, shiboken6) mit Qt | Fenster und Bedienelemente | LGPL v3 | `LIZENZEN/Qt-PySide6-LGPL-3.txt`, `LIZENZEN/GPL-3.txt` |
| python-sounddevice | Tonein- und -ausgabe | MIT | `LIZENZEN/sounddevice.txt` |
| PortAudio | Tonein- und -ausgabe (Bibliothek) | MIT-artig | `LIZENZEN/PortAudio.txt` |
| cffi, pycparser | Hilfsbibliotheken für sounddevice | MIT / BSD-3-Clause | `LIZENZEN/cffi.txt`, `LIZENZEN/pycparser.txt` |
| pySerial 3.5 | Sprechtaster und Gateway-PTT an serieller Schnittstelle | BSD-3-Clause | `LIZENZEN/pyserial.txt` |
| hidapi (cython-hidapi 0.15.0, nur Windows und Mac) | Gateway-PTT über USB-Soundinterfaces und USB-Relais | wahlweise GPL v3, BSD-3-Clause oder ursprüngliche HIDAPI-Lizenz; hier BSD-3-Clause | `LIZENZEN/hidapi.txt` |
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

- Python 3.12 für Windows (offizielle Ausgabe von python.org) bringt OpenSSL, libffi, bzip2, xz, zlib, expat und mpdecimal
  mit; die Lizenzen stehen in `LIZENZEN/Python.txt` und `LIZENZEN/Python-Bestandteile-3.12.txt`.
- `vcruntime140*.dll`, `msvcp140*.dll`, `concrt140.dll`, `vcamp140.dll`, `vccorlib140.dll`, `vcomp140.dll`: Microsoft-Visual-C++-Laufzeit, von Microsoft
  zur Weitergabe mit Programmen freigegeben; sie kommt unverändert aus der offiziellen Python- bzw. PySide6-Ausgabe.
- PortAudio als `libportaudio64bit.dll` aus python-sounddevice (ohne ASIO).
- Der Installer wird mit NSIS gebaut (zlib-Lizenz); dessen Installer-Rahmen steckt im Setup-Programm.

## Nur im 32-Bit-Windows-Paket (Windows 7, 8, 10; läuft auch auf 64 Bit)

Dieses Paket nutzt ältere Ausgaben, weil die aktuellen Windows 7 und 8 nicht mehr unterstützen:

- Python 3.8.10 (32 Bit, offizielle Ausgabe von python.org über NuGet), PSF License; es bringt OpenSSL 1.1.1, libffi,
  bzip2, xz, zlib, expat und mpdecimal mit. Lizenzen: `LIZENZEN/Python.txt`, `LIZENZEN/Python-Bestandteile-3.8.txt`
  und `python/LICENSE.txt` im Programmordner.
- Qt for Python 5.15 (PySide2, shiboken2 5.15.2.1) mit Qt 5.15.2 (Core, Gui, Widgets, Svg, Qml, Network), LGPL v3,
  Texte `LIZENZEN/Qt-PySide6-LGPL-3.txt` und `LIZENZEN/GPL-3.txt` (gleiche Lizenz wie PySide6). Quelltext:
  https://code.qt.io/cgit/pyside/pyside-setup.git/ (Version 5.15.2.1). Die Fremdteile von Qt 5.15 stehen in
  `LIZENZEN/Qt5-Fremdteile/Qt5-Fremdteile.md`, die Texte in `LIZENZEN/Qt5-Fremdteile/Lizenztexte/`.
- cffi 1.17.1 (MIT) und pycparser 2.22 (BSD-3-Clause), Texte wie oben.
- PortAudio als `libportaudio32bit.dll` aus python-sounddevice (ohne ASIO).
- `vcruntime140.dll`, `msvcp140*.dll`, `concrt140.dll`, `ucrtbase.dll`: Microsoft-Visual-C++- und Universal-C-Laufzeit,
  von Microsoft zur Weitergabe mit Programmen freigegeben; unverändert aus der offiziellen Python- bzw. PySide2-Ausgabe.
- libgsm wie oben, hier als 32-Bit-Datei gebaut.

## Nur im Mac-Paket

- Python 3.13 aus dem offiziellen macOS-Installationspaket von python.org; es bringt u. a. OpenSSL, xz, expat, mpdecimal
  und mimalloc mit; die Lizenzen stehen in `LIZENZEN/Python.txt` und `LIZENZEN/Python-Bestandteile-3.13.txt`.
  libffi, zlib und bzip2 kommen auf dem Mac aus macOS selbst und sind nicht im Paket.
- Programmstart über den PyInstaller-Bootloader (GPL v2 mit Ausnahme, die die Weitergabe mit beliebigen Programmen
  erlaubt), Lizenztext in `LIZENZEN/PyInstaller.txt`.

## Nur im Linux-Paket

Die Python-Laufzeit von conda-forge (u. a. OpenSSL, libffi, zlib, xz, bzip2, zstd, ncurses, readline, libnsl, libxcrypt,
libuuid, expat, mpdecimal, ca-certificates, packaging, libstdc++/libgcc mit GCC-Laufzeitausnahme, PortAudio) und einige
X11-Hilfsbibliotheken aus Ubuntu 22.04 (xcb-util-cursor/-image/-renderutil/-wm/-keysyms, libxcb-xkb, libxkbcommon-x11,
alle MIT-artig). Deren Lizenztexte liegen im Paket im Ordner `LIZENZEN-Linux/`. ALSA wird nicht mitgeliefert, sondern
vom System genommen.

## Android-App

Die App enthält keine fremden Programmbibliotheken. Von anderen Autoren stammen nur:

- der GSM-06.10-Sprachcodec, nach Java übertragen aus libgsm (freie Lizenz der TU Berlin, `LIZENZEN/libgsm.txt`)
- die drei Stundenansagen, dieselben Dateien wie im PC-Client (Lizenzen siehe Tabelle oben)

Die Texte dazu stehen in `android/assets/LIZENZEN.txt` und sind in der App unter „Über diese App“ zu lesen. Schriften und
Bedienfunktionen kommen vom Android des Geräts und liegen der App nicht bei. Symbole und Töne erzeugt die App selbst.

## Nicht im Programm enthalten

Nur zum Bauen benutzt: PyInstaller (Mac, außer dem Bootloader, s. o.), NSIS (Windows-Installer), Piper TTS (Ansagen erzeugen),
aapt, dalvik-exchange, zipalign und apksigner (Android-Paket).
Signaltöne und Programmsymbol erzeugt der Client bzw. `bau/symbol_erzeugen.py` selbst.
