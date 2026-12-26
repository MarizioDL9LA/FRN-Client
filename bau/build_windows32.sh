#!/bin/bash
# Baut das zusaetzliche 32-Bit-Windows-Paket (Windows 7, 8, 10 und 11, jeweils 32 und 64 Bit) unter Linux.
# Bausteine: Python 3.8.10 (letzte Version fuer Windows 7) von NuGet, PySide2 5.15 (Qt 5.15), cffi 1.17,
# sounddevice mit PortAudio (32 Bit, ohne ASIO), libgsm mit mingw, Installer mit NSIS.
# Aufruf im Projektordner:  ARBEIT=/tmp/win32 bash bau/build_windows32.sh
# Ergebnis: $ARBEIT/out/FRN-Client-<Version>-Windows-32bit.zip (enthaelt das Setup)
set -e
cd "$(dirname "$0")/.."
ARBEIT=${ARBEIT:-/tmp/win32}
VERSION=$(python3 -c "import re;print(re.search(r'VERSION = \"(.+?)\"', open('frn_client.py',encoding='utf-8').read()).group(1))")
S="$ARBEIT/stage"; W="$ARBEIT/whl"; mkdir -p "$W" "$ARBEIT/out"
rm -rf "$S"; mkdir -p "$S/app"
# 1) Python 3.8.10 (32 Bit) von NuGet
test -f "$ARBEIT/pythonx86.nupkg" || curl -sSfL -o "$ARBEIT/pythonx86.nupkg" \
  https://api.nuget.org/v3-flatcontainer/pythonx86/3.8.10/pythonx86.3.8.10.nupkg
rm -rf "$ARBEIT/nupkg"; mkdir "$ARBEIT/nupkg"; unzip -q "$ARBEIT/pythonx86.nupkg" -d "$ARBEIT/nupkg"
cp -r "$ARBEIT/nupkg/tools" "$S/python"
P="$S/python"
rm -rf "$P"/Lib/{test,idlelib,tkinter,turtledemo,ensurepip,lib2to3,unittest/test,pydoc_data,venv,sqlite3,distutils/tests}
rm -rf "$P"/Lib/site-packages/* "$P"/tcl "$P"/include "$P"/libs "$P"/Scripts
rm -f "$P"/DLLs/_tkinter.pyd "$P"/DLLs/tcl*.dll "$P"/DLLs/tk*.dll "$P"/DLLs/_sqlite3.pyd "$P"/DLLs/sqlite3.dll
rm -f "$P"/DLLs/*_test*.pyd "$P"/DLLs/_testcapi.pyd
find "$P" -name __pycache__ -type d -prune -exec rm -rf {} +
# 2) Wheels (32 Bit, Python 3.8)
python3 -m pip download -q --no-deps --only-binary=:all: --platform win32 --python-version 3.8 --implementation cp \
  -d "$W" "PySide2==5.15.2.1" "shiboken2==5.15.2.1" "cffi==1.17.1" "pycparser==2.22" "sounddevice==0.5.6" "pyserial==3.5" "hidapi==0.15.0"
SP="$P/Lib/site-packages"
for w in "$W"/*.whl; do unzip -q -o "$w" -d "$SP"; done
rm -rf "$SP"/*.dist-info/RECORD
# PySide2 ausduennen: nur QtCore, QtGui, QtWidgets, QtSvg (+ Qt5Qml/Qt5Network, die libpyside2 fest laedt) und die noetigen Plugins
Q="$SP/PySide2"
find "$Q" -maxdepth 1 -type f \( -name 'Qt5*.dll' -o -name 'Qt*.pyd' -o -name '*.exe' \) | while read -r f; do
  case "$(basename "$f")" in
    Qt5Core.dll|Qt5Gui.dll|Qt5Widgets.dll|Qt5Svg.dll|Qt5Qml.dll|Qt5Network.dll|QtCore.pyd|QtGui.pyd|QtWidgets.pyd|QtSvg.pyd) ;;
    *) rm -f "$f" ;;
  esac
done
rm -rf "$Q"/qml "$Q"/resources "$Q"/include "$Q"/examples "$Q"/glue "$Q"/typesystems "$Q"/scripts "$Q"/*.pyi
rm -f "$Q"/QtWebEngineProcess.exe "$Q"/d3dcompiler_47.dll "$Q"/opengl32sw.dll "$Q"/libEGL.dll "$Q"/libGLESv2.dll
find "$Q/plugins" -mindepth 1 -maxdepth 1 -type d ! -name platforms ! -name imageformats ! -name styles ! -name iconengines \
  -exec rm -rf {} +
find "$Q/plugins/platforms" -type f ! -name qwindows.dll -delete
find "$Q/plugins/imageformats" -type f ! -name qsvg.dll ! -name qico.dll ! -name qjpeg.dll ! -name qgif.dll -delete
find "$Q/translations" -type f ! -name 'qtbase_de.qm' ! -name 'qtbase_es.qm' -delete
# C++-AMP-, WinRT- und OpenMP-Laufzeit braucht nichts im Paket
rm -f "$Q"/vcamp140.dll "$Q"/vccorlib140.dll "$Q"/vcomp140.dll "$SP"/shiboken2/vcamp140.dll "$SP"/shiboken2/vccorlib140.dll "$SP"/shiboken2/vcomp140.dll
# nur die 32-Bit-PortAudio ohne ASIO
find "$SP/_sounddevice_data/portaudio-binaries" -type f ! -name libportaudio32bit.dll -delete
# 3) libgsm (32 Bit), ohne Abhaengigkeit von libgcc-DLLs
G="$ARBEIT/gsm"; rm -rf "$G"; mkdir -p "$G"
tar -C "$G" -xzf "${GSM_QUELLE:-/tmp/gsmsrc/libgsm_1.0.22.orig.tar.gz}"
GD=$(ls -d "$G"/gsm-*)
i686-w64-mingw32-gcc -O2 -shared -static-libgcc -DWAV49 -DSASR -DNeedFunctionPrototypes=1 -I"$GD/inc" \
  "$GD"/src/{add,code,debug,decode,long_term,lpc,preprocess,rpe,gsm_destroy,gsm_decode,gsm_encode,gsm_explode,gsm_implode,gsm_create,gsm_print,gsm_option,short_term,table}.c \
  -o "$S/app/libgsm.dll"
# 4) Programm
cp *.py frn.ico "$S/app/"; cp -r ansagen "$S/app/"
cp bau/FRN-Client.pyw frn.ico LICENSE DRITTANBIETER.md ANLEITUNG.md "$S/"; cp -r LIZENZEN "$S/"
find "$S" -name __pycache__ -type d -prune -exec rm -rf {} +
# 5) Installer (32 Bit: Programme (x86))
makensis -V2 -DVERSION="$VERSION" -DBITS=32 -DQUELLE="$S" -DAUSGABE="$ARBEIT/out/FRN-Client-$VERSION-Windows-32bit-Setup.exe" bau/installer.nsi
(cd "$ARBEIT/out" && rm -f "FRN-Client-$VERSION-Windows-32bit.zip" && zip -q -9 "FRN-Client-$VERSION-Windows-32bit.zip" "FRN-Client-$VERSION-Windows-32bit-Setup.exe")
echo "FERTIG: $ARBEIT/out/FRN-Client-$VERSION-Windows-32bit.zip"
