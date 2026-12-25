# FRN-Client für Android

Eine Datei für alles: `FRN-Client-x.y.z-Android.apk` läuft auf Handys, Tablets und auf Funkgeräten mit Android und Tasten, getestet auf dem Hytera P50 (ab Android 7). Die App erkennt den Bildschirm selbst. Bedienung und Funktionen entsprechen dem PC-Client, Oberfläche auf Deutsch, Englisch und Spanisch.

Dies ist ein inoffizielles, privates Projekt. Es hat nichts mit Hytera oder Google zu tun.

## Auf das Handy oder Tablet

1. Die APK-Datei auf dem Gerät herunterladen und antippen.
2. Android fragt, ob diese App installieren darf. Einschalten, zurück, **Installieren**.
3. Warnt Google Play Protect: „Weitere Details“ und dann „Trotzdem installieren“. Das kommt, weil die App nicht aus dem Play Store ist.
4. Öffnen, Mikrofon erlauben, Zugangsdaten eintragen, **Verbinden**.

## Auf ein Funkgerät mit Tasten

Die APK-Datei auf das Gerät kopieren und dort in der Dateiverwaltung öffnen, oder vom Rechner mit `adb install FRN-Client-x.y.z-Android.apk` aufspielen. Manche Geräte sind vom Händler gesperrt, dann muss er das Installieren freigeben. Beim ersten Start fragt die App nach Mikrofon und Dauerbetrieb.

## Erster Start auf dem P50

1. Zugangsdaten ausfüllen. Mit den Pfeiltasten wählst du, **OK** tippt. Die Taste unten links ist „Fertig“, die unten rechts „Löschen“.
2. Mit Zurück auf die Hauptseite. Die App fragt nach der Sprechtaste: **Anlernen**, dann die PTT einmal drücken und loslassen.
3. Die Taste unten links (oder **OK**) öffnet das Menü, dort **Verbinden**.
4. Drehknopf: Menü › Einstellungen › Sprechtaste und Tasten › **Nächster Raum**, Knopf eine Raste drehen. Ebenso **Voriger Raum**.

## Bedienung

| | P50 | Handy, Tablet |
|---|---|---|
| Sprechen | PTT halten | grünen Knopf halten |
| Raum wechseln | links/rechts oder Drehknopf | oben auf den Raum tippen |
| Platz speichern | Menü › Speicherplätze | Speicherknopf 10 Sekunden halten |
| Menü | Taste unten links oder OK | drei Striche oben links |
| App in den Hintergrund | Taste unten rechts › Im Hintergrund weiter | Zurück |
| App beenden | Taste unten rechts › App beenden | Menü › App beenden |

Beim Wechseln meldet sich die App erst sauber ab und wartet mindestens 3 Sekunden, wie am PC. So lange ist alles gesperrt.

Die App darf nicht gleichzeitig mit dem PC-Client unter demselben Konto laufen, sonst stehst du doppelt im Raum.

## PTT bei dunklem Display (P50)

Nach 20 Sekunden ohne Bedienung dunkelt die App ab: Das ganze Display wird schwarz, auch Uhr und Akku verschwinden, die Helligkeit geht auf das Minimum. Die PTT sendet dann sofort und macht das Display hell. Jede andere Taste weckt es nur.

Umstellen: Menü › Einstellungen › **Bildschirm**. Auf Handy und Tablet geht der Bildschirm ab Werk normal aus.

Abgedunkelt wird nur, solange die App vorne und verbunden ist. Auch wenn du das Display mit der roten Taste ausschaltest, sendet die PTT auf dem P50 weiter.

Wahlweise geht mit **Bildschirm an bei Empfang** das Display an, wenn jemand spricht.

Laufen zwei Funk-Apps gleichzeitig, senden bei der PTT möglicherweise beide. Beende die andere vorher.

## Verbunden bleiben bei ausgeschaltetem Bildschirm

Beim ersten Start fragt die App nach dem Dauerbetrieb: **Einrichten**, dann die Frage von Android zulassen. Später steht alles unter Menü › Einstellungen › **Dauerbetrieb im Hintergrund**, am besten von oben nach unten durchgehen.

Manche günstigen Tablets beenden bei ausgeschaltetem Bildschirm trotzdem jede App. Dort hilft Punkt 4, **Bildschirm**: Mit **nur schwarz** wird er nach 20 Sekunden schwarz und so dunkel wie möglich, mit **immer an** bleibt er hell. Beides wirkt, solange die App vorne ist. Nicht mit der Ein-/Aus-Taste ausschalten, und am besten ans Ladegerät hängen.

Wurde die App doch beendet, zeigt sie beim nächsten Öffnen den Grund an.

## Erste Anmeldung

Passwörter schreibt die App immer in Großbuchstaben, anders nimmt der Server sie nicht an.

## Status

- **QRV (grün):** hören und sprechen.
- **QRL (gelb):** nur hören.
- **QRT (grau):** völlige Stille, kein Empfang, keine Signaltöne, keine Stundenansage.

## App beenden

Menü › **App beenden**, oder in der Meldung oben in der Statusleiste **App beenden**, oder in der App-Übersicht wegwischen. Danach bleibt sie aus, auch Drehknopf und PTT wecken sie nicht mehr. Beim nächsten Öffnen verbindet sie sich wieder von selbst (abschaltbar: Einstellungen › **Beim Start verbinden**).

Geht sie direkt nach dem Beenden von allein wieder auf, schließt sie sich sofort wieder. Unter Menü › **Ereignisse** › **Wodurch geöffnet?** steht, welches Programm die App die letzten zehn Male geöffnet hat.

## Sprache / Language / Idioma

Menü › **Language** (mit der Weltkugel, zweiter Eintrag): Deutsch, English, Español. Der Eintrag heißt in jeder Sprache gleich. Beim ersten Start gilt die Sprache des Geräts.

## Neue Versionen

Bei jedem Start fragt die App bei GitHub nach, ob es eine neue Version gibt, und bietet sie zum Laden und Installieren an. Übertragen werden dabei weder Rufzeichen noch Passwort oder Einstellungen. Android fragt vor dem Installieren immer noch einmal nach. Die Einstellungen bleiben erhalten. Klappt das Installieren nicht, bringt dich der Knopf **Download-Seite** zur Datei, dort herunterladen und antippen. Das gilt auch für Xiaomi, Redmi und POCO mit App-Version 0.1.26 oder älter: dort die neue Version einmal von Hand laden.

## Datenschutz

Die Einstellungen mit dem FRN-Passwort liegen im Klartext im geschützten Bereich der App, andere Apps kommen dort nicht heran. Verbindungen gehen nur zum eingestellten FRN-Server, zum Systemmanager und zu GitHub (Update-Suche). Der Dienst „FRN-PTT“ in den Bedienungshilfen ist freiwillig, er leitet nur die angelernten Tasten weiter und liest keine Bildschirminhalte.

## Bewusst anders als am PC

- **Keine Mini-Ansicht:** Die App ist schon kompakt und läuft im Hintergrund weiter.
- **Keine Auswahl von Mikrofon und Lautsprecher, kein Empfangsregler:** Das macht Android selbst, die Lautstärke stellst du mit den Tasten am Gerät.
- **Eigene Töne** liegen in einem festen Ordner statt in einem frei gewählten. Den Weg zeigt Menü › Einstellungen › Ton und Mikrofon.

## Wenn etwas nicht geht

- **Sprechtaste wird nicht erkannt:** Menü › Einstellungen › Sprechtaste und Tasten › „Auch außerhalb der App“ einschalten, dann neu anlernen.
- **PTT öffnet weiter eine andere Funk-App:** Diese beenden oder in den Android-Einstellungen deaktivieren.
- **Seitentaste am Handy ab Android 13:** Vorher Einstellungen › Apps › FRN-Client › drei Punkte › „Eingeschränkte Einstellungen zulassen“.
- **Zu leise oder zu laut beim Senden:** Menü › Einstellungen › Ton und Mikrofon › Mikrofon-Verstärkung.

## Selbst bauen

Unter Ubuntu mit den Paketen `aapt dalvik-exchange zipalign apksigner` und einem JDK. `ANDROID_JAR` zeigt auf eine `android.jar` mit API 31:

```
ANDROID_JAR=/pfad/android.jar bash android/bau/bau.sh
```

Ohne eigenen Schlüssel entsteht nur ein nicht unterschriebenes Paket. Zum Installieren muss man es mit einem eigenen Schlüssel unterschreiben (`apksigner`).

## Lizenz

GNU GPL Version 3 oder neuer, siehe `LICENSE`. Bausteine anderer Autoren: `android/assets/LIZENZEN.txt`.
