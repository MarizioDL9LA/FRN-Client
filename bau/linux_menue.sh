#!/bin/sh
# Traegt den FRN-Client ins Anwendungsmenue ein (nur fuer den eigenen Benutzer, ohne root).
# Aufruf:  ./Ins-Menue-eintragen.sh          Entfernen:  ./Ins-Menue-eintragen.sh --entfernen
HIER="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
ZIEL="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
DATEI="$ZIEL/frn-client-dl9la.desktop"
if [ "$1" = "--entfernen" ]; then
  rm -f "$DATEI"; echo "Menueeintrag entfernt."; exit 0
fi
mkdir -p "$ZIEL"
cat > "$DATEI" <<EOT
[Desktop Entry]
Type=Application
Name=FRN-Client
Comment=Client fuer das Free Radio Network
Exec="$HIER/FRN-Client"
Icon=$HIER/app/frn256.png
Terminal=false
Categories=Network;AudioVideo;HamRadio;
EOT
chmod +x "$DATEI"
command -v update-desktop-database >/dev/null && update-desktop-database "$ZIEL" >/dev/null 2>&1
echo "Fertig: Der FRN-Client steht jetzt im Anwendungsmenue."
