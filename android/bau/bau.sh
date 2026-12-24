#!/bin/bash
# Baut die APK nur mit freien Werkzeugen aus Ubuntu (aapt, dalvik-exchange, zipalign, apksigner).
set -e
unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
H=$(cd "$(dirname "$0")/.." && pwd); B=${BAU:-/tmp/frn-bau}; ANDROID=${ANDROID_JAR:?Pfad zur android.jar (API 31) setzen}
V=$(sed -n 's/.*VERSION = "\(.*\)".*/\1/p' $H/src/de/dl9la/frn/Kern.java)
IFS=. read a b c <<<"$V"; CODE=$((a*10000+b*100+c))
rm -rf $B; mkdir -p $B/{gen,cls,assets}
cp -r $H/assets/. $B/assets/
[ -d $B/assets/ansagen ] || cp -r $H/../ansagen $B/assets/   # dieselben Ansagen wie im PC-Client
aapt package -f -m -J $B/gen -M $H/AndroidManifest.xml -S $H/res -A $B/assets -I $ANDROID -F $B/roh.apk \
  --min-sdk-version 24 --target-sdk-version 31 --version-code $CODE --version-name $V
javac -nowarn -Xlint:-options -encoding UTF-8 --release 8 -cp $ANDROID -d $B/cls $B/gen/de/dl9la/frn/R.java $H/src/de/dl9la/frn/*.java
dalvik-exchange --dex --min-sdk-version=24 --output=$B/classes.dex $B/cls
(cd $B && aapt add roh.apk classes.dex >/dev/null)
zipalign -f 4 $B/roh.apk $B/aus.apk
# Unterschreiben. Der Schluessel muss immer derselbe bleiben, sonst nimmt Android keine Updates an.
S=${SIGNATUR:-$H/signatur}
if [ -f "$S/frn.p12" ]; then
  apksigner sign --ks "$S/frn.p12" --ks-type PKCS12 --ks-pass "file:$S/passwort.txt" --ks-key-alias frn \
    --out "$B/FRN-Client-$V-Android.apk" $B/aus.apk
  apksigner verify --min-sdk-version 24 "$B/FRN-Client-$V-Android.apk" && echo "unterschrieben: $B/FRN-Client-$V-Android.apk"
fi
echo "$V $B/aus.apk"
