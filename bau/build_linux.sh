#!/bin/bash
# Baut die Linux-Pakete (x86_64 und aarch64) unter Linux, ohne root auf dem Zielrechner:
#   FRN-Client-<Version>-Linux-<arch>.tar.xz  mit Startskript ./FRN-Client (ausfuehrbar).
# Braucht: curl, unzip, readelf, gcc, aarch64-linux-gnu-gcc, libgsm-Quelle (QUELLE_GSM).
# Python 3.12 + PortAudio kommen von conda-forge (micromamba), Qt als PySide6-Wheels von PyPI
# (x86_64: 6.9.3 manylinux_2_28, aarch64: 6.8.0.2 manylinux_2_31 -> laeuft ab glibc 2.28/2.31).
set -e
cd "$(dirname "$0")/.."
VERSION=$(python3 -c "import re;print(re.search(r'VERSION = \"(.+?)\"', open('frn_client.py',encoding='utf-8').read()).group(1))")
ARBEIT=${ARBEIT:-/tmp/lin}
AUSGABE=${AUSGABE:-$(pwd)}
QUELLE_GSM=${QUELLE_GSM:-/tmp/gsmsrc/gsm-1.0-pl22}
mkdir -p "$ARBEIT"
MM="$ARBEIT/mm/bin/micromamba"
if [ ! -x "$MM" ]; then
  mkdir -p "$ARBEIT/mm" && curl -sL -o "$ARBEIT/mm/mm.tar.bz2" https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.0.5-0.tar.bz2
  tar -C "$ARBEIT/mm" -xjf "$ARBEIT/mm/mm.tar.bz2" bin/micromamba
fi
export MAMBA_ROOT_PREFIX="$ARBEIT/mmroot"

for ARCH in x86_64 aarch64; do
  case $ARCH in
    x86_64)  CONDA=linux-64;      CC=gcc; STRIP=strip;                   QT="PySide6-Essentials==6.9.3 shiboken6==6.9.3"; GLIBC="2_17 2_27 2_28" ;;
    aarch64) CONDA=linux-aarch64; CC=aarch64-linux-gnu-gcc; STRIP=aarch64-linux-gnu-strip; QT="PySide6-Essentials==6.8.0.2 shiboken6==6.8.0.2"; GLIBC="2_17 2_27 2_28 2_31" ;;
  esac
  echo "== $ARCH"
  NAME="FRN-Client-$VERSION-Linux-$ARCH"
  S="$ARBEIT/stage/$NAME"; rm -rf "$S"; mkdir -p "$S/app"
  # 1) Python + PortAudio
  "$MM" create -y -q --always-copy -p "$S/python" --platform $CONDA -c conda-forge --override-channels "python=3.12" portaudio --no-pyc >/dev/null
  P="$S/python"
  # Lizenztexte der conda-forge-Pakete sichern, bevor conda-meta geloescht wird
  python3 - "$P" "$S/LIZENZEN-Linux" <<'PY'
import json, glob, os, shutil, sys
p, ziel = sys.argv[1], sys.argv[2]
for j in glob.glob(os.path.join(p, "conda-meta", "*.json")):
    d = json.load(open(j))
    q = os.path.join(d.get("extracted_package_dir", ""), "info", "licenses")
    if os.path.isdir(q):
        shutil.copytree(q, os.path.join(ziel, d["name"]), dirs_exist_ok=True)
    q2 = os.path.join(d.get("extracted_package_dir", ""), "share", "licenses")   # z. B. libgcc, libstdcxx
    if os.path.isdir(q2):
        shutil.copytree(q2, os.path.join(ziel, d["name"]), dirs_exist_ok=True)
PY
  rm -rf "$S/LIZENZEN-Linux/alsa-lib" "$S/LIZENZEN-Linux/tk"
  rm -rf "$P/conda-meta" "$P/include" "$P/man" "$P/share" "$P/ssl/man" "$P/lib/pkgconfig" "$P/lib/cmake" "$P/compiler_compat"
  rm -rf "$P"/lib/python3.12/{test,idlelib,tkinter,turtledemo,ensurepip,lib2to3,unittest/test} "$P"/lib/python3.12/config-3.12-*
  rm -rf "$P"/lib/python3.12/{pydoc_data,venv,sqlite3} "$P"/lib/python3.12/lib-dynload/_sqlite3* "$P"/lib/libsqlite3* "$P"/lib/sqlite3.*
  rm -f "$P"/lib/*.a "$P"/lib/libtk* "$P"/lib/libtcl* "$P"/lib/python3.12/lib-dynload/_tkinter*
  rm -rf "$P"/lib/tk8* "$P"/lib/tcl8* "$P"/lib/itcl* "$P"/lib/thread2*
  rm -f "$P"/lib/libasound* "$P"/lib/libatopology*   # ALSA (alsa-lib) immer vom System nehmen (Pulse/PipeWire-Plugins)
  # von nichts im Paket gebraucht (geprueft per readelf NEEDED): weglassen
  rm -f "$P"/lib/libgomp* "$P"/lib/libquadmath* "$P"/lib/libitm* "$P"/lib/libatomic*
  rm -rf "$S/LIZENZEN-Linux/_openmp_mutex" "$S/LIZENZEN-Linux/libgomp"
  # Reste von Tcl/Tk und vom Linker (binutils) gehoeren nicht ins Programm
  rm -rf "$P"/etc/conda/test-files "$P"/lib/tdbc* "$P"/lib/tcl*Config.sh "$P"/lib/tkConfig.sh "$P"/*-conda-linux-gnu
  # nur Lizenzen von Paketen, deren Dateien wirklich im Paket liegen
  rm -rf "$S/LIZENZEN-Linux"/{pip,setuptools,wheel,tzdata,ld_impl_linux-64,ld_impl_linux-aarch64}
  find "$P/bin" -mindepth 1 ! -name 'python3*' ! -name python -delete
  find "$P" -name __pycache__ -type d -prune -exec rm -rf {} +
  # 2) Wheels
  W="$ARBEIT/whl/$ARCH"; mkdir -p "$W"
  PLAT=""; for g in $GLIBC; do PLAT="$PLAT --platform manylinux_${g}_$ARCH"; done
  python3 -m pip download -q --no-deps --only-binary=:all: $PLAT --platform manylinux2014_$ARCH \
    --python-version 3.12 --implementation cp -d "$W" $QT "cffi==2.1.1" pycparser "sounddevice==0.5.6" "pyserial==3.5"
  SP="$P/lib/python3.12/site-packages"
  for w in "$W"/*.whl; do unzip -q -o "$w" -d "$SP"; done
  rm -rf "$SP"/pip* "$SP"/setuptools* "$SP"/wheel* "$SP"/_distutils_hack "$SP"/distutils-precedence.pth
  python3 bau/linux_ausduennen.py "$SP/PySide6"
  # Debug-Symbole entfernen (macht das Paket viel kleiner)
  find "$S/python" -type f \( -name '*.so' -o -name '*.so.*' \) -exec $STRIP --strip-unneeded {} + 2>/dev/null || true
  # X11-Zusatzbibliotheken (Ubuntu 22.04), je Bibliothek ein Ordner; ./FRN-Client nimmt nur die,
  # die auf dem System fehlen
  DEBARCH=amd64; DEBHOST=http://archive.ubuntu.com/ubuntu; [ $ARCH = aarch64 ] && DEBARCH=arm64 DEBHOST=http://ports.ubuntu.com/ubuntu-ports
  D="$ARBEIT/deb-$DEBARCH"; mkdir -p "$D/x"; Z="$P/lib/xcb-zusatz"; rm -rf "$Z"; mkdir -p "$Z"
  for u in universe/x/xcb-util-cursor/libxcb-cursor0_0.1.1-4ubuntu1 main/x/xcb-util-image/libxcb-image0_0.4.0-2 \
           main/x/xcb-util-renderutil/libxcb-render-util0_0.3.9-1build3 main/x/xcb-util/libxcb-util1_0.4.0-1build2 \
           main/x/xcb-util-wm/libxcb-icccm4_0.4.1-1.1build2 main/x/xcb-util-keysyms/libxcb-keysyms1_0.4.0-1build3 \
           main/libx/libxcb/libxcb-xkb1_1.14-3ubuntu3 main/libx/libxkbcommon/libxkbcommon-x11-0_1.4.0-1; do
    f="$D/$(basename $u)_$DEBARCH.deb"
    [ -f "$f" ] || curl -sf -o "$f" "$DEBHOST/pool/${u}_$DEBARCH.deb"
    dpkg-deb -x "$f" "$D/x"
  done
  L=$(echo "$D"/x/usr/lib/*-linux-gnu)
  mkdir -p "$Z/libxcb-cursor.so.0" "$Z/libxcb-icccm.so.4" "$Z/libxcb-keysyms.so.1" "$Z/libxcb-xkb.so.1" "$Z/libxkbcommon-x11.so.0"
  cp -L "$L"/libxcb-{cursor,image,render-util}.so.0 "$L"/libxcb-util.so.1 "$Z/libxcb-cursor.so.0/"
  cp -L "$L/libxcb-icccm.so.4" "$Z/libxcb-icccm.so.4/"; cp -L "$L/libxcb-keysyms.so.1" "$Z/libxcb-keysyms.so.1/"
  cp -L "$L/libxcb-xkb.so.1" "$Z/libxcb-xkb.so.1/"; cp -L "$L/libxkbcommon-x11.so.0" "$Z/libxkbcommon-x11.so.0/"
  mkdir -p "$S/LIZENZEN-Linux/xcb-util" "$S/LIZENZEN-Linux/libxkbcommon"
  cp "$D/x/usr/share/doc/libxcb-cursor0/copyright" "$S/LIZENZEN-Linux/xcb-util/copyright"
  cp "$D/x/usr/share/doc/libxkbcommon-x11-0/copyright" "$S/LIZENZEN-Linux/libxkbcommon/copyright"
  # 3) libgsm
  $CC -O2 -fPIC -shared -DWAV49 -DNeedFunctionPrototypes=1 -DSASR -I"$QUELLE_GSM/inc" \
    -Wl,-soname,libgsm.so -o "$S/app/libgsm.so" "$QUELLE_GSM"/src/{add,code,debug,decode,long_term,lpc,preprocess,rpe,gsm_destroy,gsm_decode,gsm_encode,gsm_explode,gsm_implode,gsm_create,gsm_print,gsm_option,short_term,table}.c
  # 4) Programm
  cp frn_client.py farbmodi.py frn_protokoll.py gsm_codec.py passwort_speicher.py sysman.py toene.py ton_ausgabe.py ton_pulse.py sprachen.py qt_kompat.py sprechtaste_extern.py \
     gateway.py gateway_seite.py ptt_ausgang.py \
     frn.ico frn256.png "$S/app/"
  cp -r ansagen "$S/app/"
  cp bau/linux_start.py "$S/start.py"
  cp bau/linux_FRN-Client "$S/FRN-Client"
  cp bau/linux_menue.sh "$S/Ins-Menue-eintragen.sh"
  cp -r LICENSE DRITTANBIETER.md LIZENZEN ANLEITUNG.md "$S/"
  chmod 755 "$S/FRN-Client" "$S/Ins-Menue-eintragen.sh"
  # 5) Paket (tar behaelt die Ausfuehrungsrechte; xz packt deutlich kleiner als gzip)
  tar -C "$ARBEIT/stage" --owner=0 --group=0 -cf - "$NAME" | xz -9e -T0 > "$AUSGABE/$NAME.tar.xz"
  ls -la "$AUSGABE/$NAME.tar.xz"
  # 6) .deb fuer Debian/Ubuntu/Mint/Raspberry Pi OS: Doppelklick installiert, Eintrag im Menue
  DEBA=amd64; [ $ARCH = aarch64 ] && DEBA=arm64
  DEBV=${VERSION}
  R="$ARBEIT/deb-root-$DEBA"; rm -rf "$R"; mkdir -p "$R/DEBIAN" "$R/opt" "$R/usr/bin" "$R/usr/share/applications" \
    "$R/usr/share/icons/hicolor/256x256/apps" "$R/usr/share/doc/frn-client"
  cp -a "$S" "$R/opt/frn-client"
  rm -f "$R/opt/frn-client/Ins-Menue-eintragen.sh"
  ln -s /opt/frn-client/FRN-Client "$R/usr/bin/frn-client"
  cp frn256.png "$R/usr/share/icons/hicolor/256x256/apps/frn-client.png"
  cp bau/linux_desktop "$R/usr/share/applications/frn-client.desktop"
  cp bau/linux_deinstallieren_desktop "$R/usr/share/applications/frn-client-deinstallieren.desktop"
  # maschinenlesbare copyright-Datei (DEP-5), damit Paketverwaltung/App Center die Lizenz erkennen
  { printf 'Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\nUpstream-Name: FRN-Client\nSource: https://github.com/MarizioDL9LA/frn-client\n\nFiles: *\nCopyright: 2026 Marizio, DL9LA\nLicense: GPL-3.0-or-later\n Mitgelieferte Bausteine anderer Autoren: /opt/frn-client/DRITTANBIETER.md und /opt/frn-client/LIZENZEN\n\nLicense: GPL-3.0-or-later\n'; sed 's/^$/./; s/^/ /' LICENSE; } > "$R/usr/share/doc/frn-client/copyright"
  GROESSE=$(du -sk "$R" | cut -f1)
  cat > "$R/DEBIAN/control" <<CTRL
Package: frn-client
Version: $DEBV
Architecture: $DEBA
Maintainer: DL9LA <noreply@github.com>
Installed-Size: $GROESSE
Section: hamradio
Priority: optional
Homepage: https://github.com/MarizioDL9LA/frn-client
Depends: libc6 (>= 2.31), libasound2 | libasound2t64, libzstd1, libpulse0 | libpulse0t64, libxcb1, libx11-6, libx11-xcb1, libxkbcommon0, libfontconfig1, libfreetype6, libdbus-1-3, libglib2.0-0 | libglib2.0-0t64, libegl1, libgl1, libxrender1, libxext6, libxcb-shm0, libxcb-randr0, libxcb-render0, libxcb-shape0, libxcb-sync1, libxcb-xfixes0
Recommends: pkexec | policykit-1
Description: Inoffizieller Client für das Free Radio Network (FRN)
 Hören, Sprechen, Chat, Serverliste und Admin-Funktionen für FRN-Server.
 PC- und Gateway-Betrieb. Freie Software (GPL-3.0-or-later).
CTRL
  # Gateway-Betrieb: angemeldeter Benutzer darf USB-Seriell, CM108-Interfaces und USB-Relais benutzen
  mkdir -p "$R/usr/lib/udev/rules.d"
  cp bau/linux_udev.rules "$R/usr/lib/udev/rules.d/70-frn-client.rules"
  cat > "$R/DEBIAN/postinst" <<'POST'
#!/bin/sh
set -e
command -v udevadm >/dev/null 2>&1 && { udevadm control --reload; udevadm trigger --subsystem-match=hidraw --subsystem-match=tty --subsystem-match=gpio; } >/dev/null 2>&1 || true
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t /usr/share/icons/hicolor || true
exit 0
POST
  cp "$R/DEBIAN/postinst" "$R/DEBIAN/postrm"
  chmod 755 "$R/DEBIAN/postinst" "$R/DEBIAN/postrm"
  dpkg-deb --root-owner-group -Zxz -z9 -Sextreme --build "$R" "$AUSGABE/frn-client_${DEBV}_$DEBA.deb" >/dev/null
  ls -la "$AUSGABE/frn-client_${DEBV}_$DEBA.deb"
done
