#!/bin/bash
# Baut FRN-Client.app und ein DMG zum Installieren (macOS).
# Aufruf im Projektordner:  bash bau/build_mac.sh
set -e
cd "$(dirname "$0")/.."
VERSION=$(python3 -c "import re;print(re.search(r'VERSION = \"(.+?)\"', open('frn_client.py',encoding='utf-8').read()).group(1))")
echo "Version $VERSION"
python3 -m pip install --user --upgrade pyinstaller >/dev/null
test -f frn256.png || python3 bau/symbol_erzeugen.py .
test -f frn.icns || sips -s format icns frn256.png --out frn.icns >/dev/null
bash bau/ansagen_erzeugen.sh
test -f libgsm.dylib || { echo "libgsm.dylib fehlt"; exit 1; }
rm -rf build dist
python3 -m PyInstaller --noconfirm --clean --windowed \
  --name "FRN-Client" \
  --osx-bundle-identifier de.dl9la.frnclient \
  --add-binary "libgsm.dylib:." \
  --icon frn.icns \
  --add-data "ansagen:ansagen" \
  $( [ -d LIZENZEN ] && echo --add-data LIZENZEN:LIZENZEN --add-data LICENSE:. --add-data DRITTANBIETER.md:. ) \
  --collect-all sounddevice \
  --hidden-import _sounddevice_data \
  --exclude-module tkinter --exclude-module sqlite3 --exclude-module numpy --exclude-module PySide6.QtNetwork \
  frn_client.py
# Version in Info.plist eintragen
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VERSION" dist/FRN-Client.app/Contents/Info.plist || true
/usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string 'Der FRN-Client braucht das Mikrofon zum Sprechen.'" dist/FRN-Client.app/Contents/Info.plist || true
# Qt-Uebersetzungen: nur die fuer Deutsch und Spanisch (Englisch ist eingebaut)
find dist/FRN-Client.app -path '*translations/*.qm' ! -name 'qtbase_de.qm' ! -name 'qtbase_es.qm' -delete
# ohne Apple-Zertifikat: wenigstens ad-hoc signieren (sonst verweigert macOS den Start)
codesign --force --deep --sign - dist/FRN-Client.app
# DMG mit Verknuepfung zum Programme-Ordner
rm -rf dmg && mkdir dmg && cp -R dist/FRN-Client.app dmg/ && ln -s /Applications dmg/Programme
if [ -d LIZENZEN ]; then cp -R LIZENZEN LICENSE DRITTANBIETER.md dmg/; fi
hdiutil create -volname "FRN-Client $VERSION" -srcfolder dmg -ov -format ULMO "FRN-Client-$VERSION-macOS.dmg"
rm -rf dmg
echo "FERTIG: $(pwd)/FRN-Client-$VERSION-macOS.dmg"
