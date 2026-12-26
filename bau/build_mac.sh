#!/bin/bash
# Baut FRN-Client.app und ein DMG zum Installieren (macOS).
# Aufruf im Projektordner:  bash bau/build_mac.sh
set -e
cd "$(dirname "$0")/.."
# Python von python.org (offizielles Installationspaket, PSF-Lizenz), NICHT das Python der Apple-Entwicklerwerkzeuge
PYORG=$(ls -d /Library/Frameworks/Python.framework/Versions/3.1[0-9]/bin/python3 2>/dev/null | sort -V | tail -1)
test -n "$PYORG" || { echo "Python von python.org fehlt (https://www.python.org/downloads/macos/)"; exit 1; }
test -x bau-venv/bin/python || "$PYORG" -m venv bau-venv
bau-venv/bin/python -m pip install -q --upgrade pip pyinstaller "pyside6-essentials==${PYSIDE:-6.12.1}" "sounddevice==0.5.6" "cffi==2.1.1" "pyserial==3.5" "hidapi==0.15.0"
python3() { "$(pwd)/bau-venv/bin/python" "$@"; }
VERSION=$(python3 -c "import re;print(re.search(r'VERSION = \"(.+?)\"', open('frn_client.py',encoding='utf-8').read()).group(1))")
echo "Version $VERSION"
test -f frn256.png || python3 bau/symbol_erzeugen.py .
test -f frn.icns || sips -s format icns frn256.png --out frn.icns >/dev/null
bash bau/ansagen_erzeugen.sh
if [ ! -f libgsm.dylib ] && [ -n "$GSM_QUELLE" ]; then   # libgsm aus der Quelle bauen (TU Berlin, freie Lizenz)
  G=$(mktemp -d); tar -C "$G" -xzf "$GSM_QUELLE"; GD=$(ls -d "$G"/gsm-*)
  cc -O2 -dynamiclib -DWAV49 -DSASR -DNeedFunctionPrototypes=1 -I"$GD/inc" \
    "$GD"/src/{add,code,debug,decode,long_term,lpc,preprocess,rpe,gsm_destroy,gsm_decode,gsm_encode,gsm_explode,gsm_implode,gsm_create,gsm_print,gsm_option,short_term,table}.c \
    -install_name @rpath/libgsm.dylib -o libgsm.dylib
  rm -rf "$G"
fi
test -f libgsm.dylib || { echo "libgsm.dylib fehlt"; exit 1; }
rm -rf build dist
python3 -m PyInstaller --noconfirm --clean --windowed $PYI_EXTRA \
  --name "FRN-Client" \
  --osx-bundle-identifier de.dl9la.frnclient \
  --add-binary "libgsm.dylib:." \
  --icon frn.icns \
  --add-data "ansagen:ansagen" \
  $( [ -d LIZENZEN ] && echo --add-data LIZENZEN:LIZENZEN --add-data LICENSE:. --add-data DRITTANBIETER.md:. ) \
  --collect-all sounddevice \
  --hidden-import _sounddevice_data --hidden-import hid \
  --hidden-import serial.tools.list_ports_osx \
  --exclude-module tkinter --exclude-module sqlite3 --exclude-module numpy --exclude-module PySide6.QtNetwork \
  frn_client.py
# Windows-Bibliotheken von sounddevice (u. a. mit ASIO) werden auf dem Mac nicht gebraucht
find dist/FRN-Client.app -name "*.dll" -delete
# Version in Info.plist eintragen
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VERSION" dist/FRN-Client.app/Contents/Info.plist || true
/usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string 'Der FRN-Client braucht das Mikrofon zum Sprechen.'" dist/FRN-Client.app/Contents/Info.plist || true
# Qt-Uebersetzungen: nur die fuer Deutsch und Spanisch (Englisch ist eingebaut)
find dist/FRN-Client.app -path '*translations/*.qm' ! -name 'qtbase_de.qm' ! -name 'qtbase_es.qm' -delete
# ohne Apple-Zertifikat: wenigstens ad-hoc signieren (sonst verweigert macOS den Start)
# X11 braucht der Mac nicht (nur Linux-Sprechtaste); falls doch etwas hineingeraten ist: entfernen
find dist/FRN-Client.app \( -name 'libX11*' -o -name 'libxcb*' -o -name 'libXau*' -o -name 'libXdmcp*' \) -exec rm -f {} +
codesign --force --deep --sign - dist/FRN-Client.app
# DMG mit Verknuepfung zum Programme-Ordner
rm -rf dmg && mkdir dmg && cp -R dist/FRN-Client.app dmg/ && ln -s /Applications dmg/Programme
if [ -d LIZENZEN ]; then cp -R LIZENZEN LICENSE DRITTANBIETER.md dmg/; fi
hdiutil create -volname "FRN-Client $VERSION" -srcfolder dmg -ov -format ULMO "FRN-Client-$VERSION-macOS$DMG_ZUSATZ.dmg"
rm -rf dmg
echo "FERTIG: $(pwd)/FRN-Client-$VERSION-macOS$DMG_ZUSATZ.dmg"
