#!/bin/bash
# Baut den Windows-Installer unter Linux (Container): Python 3.12 von NuGet, Windows-Wheels,
# libgsm.dll mit mingw, Installer mit NSIS. Ergebnis: FRN-Client-<Version>-Windows-Setup.exe
# Schritte siehe Projektnotizen; Kurzfassung:
#  1) python.3.12.x.nupkg (api.nuget.org) entpacken -> stage/python  (tools/*)
#  2) pip download --platform win_amd64 --python-version 3.12 --only-binary=:all: PySide6-Essentials sounddevice pyserial==3.5 hidapi==0.15.0
#     -> Wheels nach stage/python/Lib/site-packages entpacken, Qt-Teile ausser Core/Gui/Widgets/Svg/Network entfernen
#  3) libgsm (Ubuntu-Quelle libgsm_1.0.22.orig.tar.gz) mit x86_64-w64-mingw32-gcc -shared -DWAV49 -DSASR -> stage/app/libgsm.dll
#  4) *.py + frn.ico + ansagen/ -> stage/app, FRN-Client.pyw + frn.ico + LICENSE + LIZENZEN/ -> stage
#  5) makensis -DVERSION=$V -DQUELLE=stage -DAUSGABE=FRN-Client-$V-Windows-Setup.exe bau/installer.nsi

# Nur libportaudio64bit.dll behalten: die übrigen PortAudio-Dateien von sounddevice (32 Bit, ARM, *-asio.dll, .dylib)
# im Ordner _sounddevice_data/portaudio-binaries löschen (ASIO wird nicht genutzt).
