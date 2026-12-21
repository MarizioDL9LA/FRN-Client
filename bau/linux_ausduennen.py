"""Duennt PySide6 fuer die Linux-Pakete aus: nur QtCore/Gui/Widgets/Svg und
die dafuer noetigen Qt-Bibliotheken und Plugins bleiben (Abhaengigkeiten per ELF-NEEDED)."""
import os
import shutil
import subprocess
import sys

ziel = sys.argv[1]                      # .../site-packages/PySide6
MODULE = ("QtCore", "QtGui", "QtWidgets", "QtSvg")
PLUGINS = ("platforms", "platformthemes", "platforminputcontexts", "imageformats", "iconengines",
           "xcbglintegrations", "wayland-decoration-client", "wayland-graphics-integration-client",
           "wayland-shell-integration", "generic")


def needed(pfad):
    aus = subprocess.run(["readelf", "-d", pfad], capture_output=True, text=True).stdout
    return [z.split("[")[1].split("]")[0] for z in aus.splitlines() if "(NEEDED)" in z]


qt = os.path.join(ziel, "Qt")
# Python-Module von PySide6, die wir nicht brauchen
for name in os.listdir(ziel):
    if name.endswith(".abi3.so") and name.split(".")[0] not in MODULE:
        os.remove(os.path.join(ziel, name))
    elif name.endswith(".pyi") or name.startswith("libpyside6qml"):   # Typ-Hinweise, QML: nicht gebraucht
        os.remove(os.path.join(ziel, name))
for name in ("qml", "metatypes", "libexec", "resources", "typesystems", "include", "glue", "scripts",
             "examples", "doc"):
    shutil.rmtree(os.path.join(qt, name), ignore_errors=True)
    shutil.rmtree(os.path.join(ziel, name), ignore_errors=True)
for name in os.listdir(os.path.join(ziel)):
    if name.startswith(("designer", "lupdate", "lrelease", "qmlformat", "qmllint", "qmlls", "rcc", "uic",
                        "assistant", "linguist", "balsam", "svgtoqml")):
        p = os.path.join(ziel, name)
        os.remove(p) if os.path.isfile(p) else shutil.rmtree(p, ignore_errors=True)
tr = os.path.join(qt, "translations")
if os.path.isdir(tr):
    for name in os.listdir(tr):
        if name not in ("qtbase_de.qm", "qtbase_es.qm"):
            p = os.path.join(tr, name)
            os.remove(p) if os.path.isfile(p) else shutil.rmtree(p)
pl = os.path.join(qt, "plugins")
for name in os.listdir(pl):
    if name not in PLUGINS:
        shutil.rmtree(os.path.join(pl, name))

for wurzel, _, dateien in os.walk(pl):      # nicht fuer den Desktop: Bildschirmtastatur (Qml), EGLFS
    for f in dateien:
        if "virtualkeyboard" in f or "qeglfs" in f or "minimalegl" in f:
            os.remove(os.path.join(wurzel, f))

# Welche Qt-Bibliotheken werden gebraucht?
lib = os.path.join(qt, "lib")
start = [os.path.join(ziel, f) for f in os.listdir(ziel) if f.endswith(".so") or ".so." in f]
for wurzel, _, dateien in os.walk(pl):
    start += [os.path.join(wurzel, f) for f in dateien if f.endswith(".so")]
vorhanden = set(os.listdir(lib))
brauche, offen = set(), list(start)
while offen:
    for n in needed(offen.pop()):
        if n in vorhanden and n not in brauche:
            brauche.add(n)
            offen.append(os.path.join(lib, n))
# Plugins, deren Abhaengigkeiten fehlen wuerden, gibt es nicht: alles Gebrauchte bleibt
for name in vorhanden - brauche:
    p = os.path.join(lib, name)
    if os.path.isfile(p) and not os.path.islink(p):
        os.remove(p)
    elif os.path.islink(p):
        os.remove(p)
print("Qt-Bibliotheken behalten:", len(brauche))
