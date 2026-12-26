# Bedienungsanleitung FRN-Client DL9LA

Diese Anleitung beschreibt Version 0.1.30. Sie wurde nach bestem Wissen geschrieben.

> **Privates Projekt, kein Support:** Ich teile den Client gern zum Benutzen. Fehler dürfen gemeldet werden, aber ob und wann ich sie bearbeite, entscheide ich selbst. Es gibt keinen Support und keine Weiterentwicklung auf Zuruf. Bitte so benutzen, wie er ist, oder eben nicht.
> *Private project, no support: feel free to use it and to report bugs, but whether and when they get fixed is up to me. Use it as it is, or don't.*

## 1. Installieren

**Windows**
1. `FRN-Client-x.y.z-Windows.zip` aus den Releases herunterladen und entpacken.
2. `FRN-Client-x.y.z-Windows-Setup.exe` starten. Wenn Windows „Der Computer wurde durch Windows geschützt“ meldet: „Weitere Informationen“ › „Trotzdem ausführen“ (das Programm ist nicht bei Microsoft signiert).
3. Danach liegt „FRN-Client“ im Startmenü und auf dem Desktop. Deinstallieren geht über „Apps“ in den Windows-Einstellungen.
4. **Update:** Das neue Setup einfach über die vorhandene Version installieren, im selben Ordner. Läuft der FRN-Client noch, beendet das Setup ihn selbst; die Einstellungen bleiben erhalten. Bis Version 0.1.29 konnte ein unsichtbar weiterlaufender Client das Überschreiben verhindern. Dann einmal den Rechner neu starten oder im Task-Manager „pythonw.exe“ beenden und das Setup noch einmal starten.

**macOS (nur Apple-Chip, M1 und neuer)**
1. `FRN-Client-x.y.z-macOS.dmg` öffnen und „FRN-Client“ auf „Programme“ ziehen.
2. Beim **ersten Start** blockiert macOS das Programm, weil es nicht bei Apple signiert ist („FRN-Client“ kann nicht geöffnet werden). So gibt man es frei:
   - Die Meldung mit **„Fertig“** schließen (nicht „In den Papierkorb legen“).
   - **Systemeinstellungen › Datenschutz & Sicherheit** öffnen und ganz nach unten scrollen.
   - Bei „FRN-Client wurde blockiert …“ auf **„Dennoch öffnen“** klicken, mit Mac-Passwort oder Touch ID bestätigen und noch einmal **„Dennoch öffnen“** wählen.
   - Ab dann startet das Programm normal. Bei einer neuen Version oder nach einer Neuinstallation fragt macOS das noch einmal.
   - Bei älteren macOS-Versionen reicht auch **Rechtsklick › Öffnen** im Ordner Programme.
3. macOS fragt nach dem **Mikrofon**: erlauben, sonst kann man nicht sprechen. Wurde das abgelehnt: Systemeinstellungen › Datenschutz & Sicherheit › Mikrofon › „FRN-Client“ einschalten.

**Linux: Debian, Ubuntu, Linux Mint, Raspberry Pi OS (empfohlen)**
1. Das passende Paket herunterladen: `frn-client_x.y.z_amd64.deb` für normale PCs, `frn-client_x.y.z_arm64.deb` für ARM (z. B. Raspberry Pi mit 64-Bit-System oder eine Linux-VM auf einem Mac mit Apple-Chip).
2. **Doppelklick** auf die Datei. Es öffnet sich die Software-Verwaltung, dort auf **„Installieren“** klicken und das eigene Passwort eingeben. Falls der Doppelklick die Datei nur öffnet: Rechtsklick › „Mit Software installieren öffnen“.
3. Fertig: „FRN-Client“ steht im Anwendungsmenü. Deinstallieren: im Anwendungsmenü „FRN-Client deinstallieren“ anklicken.
Läuft ab Ubuntu 20.04 und Debian 11.

**Update auf eine neue Version:** Ab Version 0.1.18 im FRN-Client oben im Menü **Client › „Update installieren …“** wählen, die neue .deb-Datei aussuchen und das eigene Passwort eingeben. Danach das Programm neu starten. (Ein Doppelklick auf die neue .deb funktioniert unter Ubuntu 24.04 nicht, weil das App Center eine .deb nicht über eine vorhandene Version installieren kann; es zeigt dann nur grau „Installed“.) Ältere Versionen bis 0.1.17 einmalig im Terminal entfernen: `sudo apt remove frn-client`, danach die neue .deb doppelklicken. Zum Deinstallieren gibt es ab 0.1.18 im Anwendungsmenü den Eintrag **„FRN-Client deinstallieren“**. Die Einstellungen bleiben immer erhalten (Ordner `~/.config/frn-client`).

**Linux: andere Distributionen (Fedora, openSUSE, Arch …)**
1. `FRN-Client-x.y.z-Linux-x86_64.tar.xz` (bzw. `-aarch64`) herunterladen und entpacken (Rechtsklick › „Hier entpacken“).
2. Im entpackten Ordner `FRN-Client` starten. Optional `Ins-Menue-eintragen.sh` ausführen, dann steht er im Menü. Kein root nötig.

## 2. Erster Start: Zugangsdaten

Beim ersten Start öffnen sich die Einstellungen, Reiter **Zugangsdaten**:

- **E-Mail**, **Rufzeichen** (nur Großbuchstaben, Ziffern und `/`), **Vorname**, **Stadt**, **Stadtteil oder Locator**, **Land**.
- **Passwort**: Wer noch keins hat, klickt auf **„Passwort anfordern“**. Der Systemmanager schickt das Passwort dann per E-Mail. Das Passwort hier eintragen. Es besteht nur aus Großbuchstaben; Kleinbuchstaben wandelt das Feld automatisch um.
- **Beschreibung**: Vorne steht immer fest `[DL9LA x.y.z]`, dahinter darf ein eigener Text stehen. Diesen Text sehen die anderen in der Teilnehmerliste.
- **Feldlängen** (FRN-üblich): Rufzeichen 15 Zeichen, Name 20, Passwort 20, E-Mail 60, Stadt 23, Stadtteil 23, Beschreibung insgesamt 50 (mit der festen Kennung vorne).
- **Konten**: Mit „Neu …“, „Umbenennen …“ und „Löschen“ kann man mehrere Konten verwalten (z. B. für verschiedene Rufzeichen). Gewechselt wird oben im Hauptfenster bei „Konto“.

> Die Einstellungen werden in der Datei `einstellungen.txt` gespeichert, **das Passwort im Klartext**. Die Datei liegt unter Windows in `%APPDATA%\FRN-Client`, auf dem Mac in `~/Library/Application Support/FRN-Client`, unter Linux in `~/.config/frn-client`. Diese Datei nicht weitergeben.

## 3. Weitere Einstellungen

Die Einstellungen öffnen sich mit **⚙ Einstellungen** oder im Menü **Client › Einstellungen …**. Solange man mit einem Server verbunden ist, sind sie **gesperrt**. Erst trennen.

- **Audio Eingang**: Mikrofon wählen, Verstärkung einstellen. Mit „Mikrofon testen“ kann man den Pegel prüfen. Der Pegelbalken soll beim Sprechen meist grün und gelb sein, rot nur kurz.
- **Audio Ausgang**: Lautsprecher oder Kopfhörer und Lautstärke.
- **Sprechtaste**: Taste frei wählen (Standard: Leertaste). „Halten“ heißt: senden, solange die Taste gedrückt ist. „Einrasten“ heißt: einmal drücken = senden, noch mal drücken = aus. In Textfeldern (z. B. beim Chat) löst die Taste nicht aus.
  - **Im Hintergrund**: Tasten wie **F1–F24, Pause, Rollen, Einfg, Strg, Alt** wirken auch, wenn ein anderes Programm vorne ist (auch in der Mini-Ansicht). Leertaste, Buchstaben und Ziffern wirken nur, solange der FRN-Client vorne ist, sonst würde Schreiben in anderen Programmen senden. Auf dem Mac fragt macOS beim ersten Mal nach der **Eingabeüberwachung**: unter Systemeinstellungen › Datenschutz & Sicherheit › Eingabeüberwachung den FRN-Client erlauben und neu starten (nach einem Update evtl. erneut). Unter Linux geht das mit X11; unter reinem Wayland nur, solange der Client vorne ist.
  - **Taster an serieller Schnittstelle** (RS232 eingebaut oder USB-Seriell, z. B. FTDI, Prolific, CH340): Schnittstelle wählen. Belegung wie bei den üblichen FRN-Interfaces: Taster zwischen RTS (Pin 7) und CTS (Pin 8) am 9-poligen Stecker. Unter Linux muss der Benutzer in der Gruppe `dialout` sein.
- **Töne**: Signaltöne einzeln an- oder ausschalten und mit ▶ anhören. Hier ist auch die **Stundenansage**. Sie ist nur bei einem selbst zu hören und wird nicht gesendet. Mitgeliefert ist sie auf Deutsch, Englisch und Spanisch, passend zur eingestellten Sprache.
  **Eigene Ansagen:** 24 Dateien `stunde_00.wav` … `stunde_23.wav` (WAV, 16 Bit, mono) in einen beliebigen Ordner legen, z. B. „Meine Ansagen“ in den Dokumenten. Dann unter Einstellungen › Töne bei **Eigene Ansagen** auf „Ordner wählen …“ klicken, den Ordner auswählen und speichern. Mit ▶ kann man die Ansage der aktuellen Stunde probehören. Der Ordner gilt für die gerade eingestellte Sprache; für jede Sprache kann man einen eigenen Ordner wählen. Fehlt im Ordner eine Stunde, wird dafür die mitgelieferte Ansage genommen. Feld leer lassen = mitgelieferte Ansage.
- **Sonstiges**: Farbmodus, Schriftgröße, automatisch verbinden und die **Sprache** der Oberfläche (Deutsch, English, Español). Die Sprache lässt sich auch jederzeit oben im Menü **„🌐 Language“** wählen (heißt in jeder Sprache so); danach bietet das Programm einen Neustart an. Die Sprache wird nach einem Neustart des Programms umgestellt. Beim allerersten Start wird die Sprache des Rechners genommen.
  **Updates:** Der Client fragt beim Start bei GitHub nach, ob es eine neuere Version gibt. Dabei wird nur die Versionsnummer abgerufen, wie beim Öffnen der Release-Seite im Browser; Rufzeichen, Passwort oder Einstellungen werden nicht übertragen. Gibt es eine neue Version, kommt bei jedem Start eine Meldung, bis sie installiert ist. **„Installieren“** lädt das passende Paket, prüft es über die Prüfsumme von GitHub und installiert es: unter Windows startet das Setup (Windows fragt nach Admin-Rechten), auf dem Mac wird FRN-Client in „Programme“ ersetzt und neu gestartet, unter Linux (.deb) fragt das System nach dem Passwort. Klappt etwas nicht, führt „Zur Download-Seite“ zum Release. Von Hand geht das über **Client › Nach neuer Version suchen …**. Wer das nicht möchte, nimmt hier das Häkchen „Beim Start nach neuer Version suchen“ heraus.
- **Speichertasten**: die 6 Speichertasten von Hand beschriften, ändern oder leeren.

Den **Farbmodus** (dunkel, mittel, hell) wählt man im Menü **Ansicht › Farbmodus**.

## 4. Verbinden

- **Links** ist die **Serverliste** vom Systemmanager: Server › Räume › Teilnehmer. Sie aktualisiert sich von selbst. Mit **«** klappt man sie ein, mit **»** wieder aus.
- Einen Raum in der Liste anklicken, oder oben **Server** und **Raum** auswählen, dann auf **Verbinden** klicken.
- Wählt man während der Verbindung oben einen anderen Raum oder Server, wechselt der Client automatisch.
- **Trennen** beendet die Verbindung.

## 5. Hören und Sprechen

- **Status** oben:
  - **QRV** (grün): hören und sprechen.
  - **QRL** (gelb): nur hören, die Sprechtaste ist gesperrt.
  - **QRT** (grau): weder hören noch sprechen, auch keine Töne (kein Roger-Piep, keine Chat- oder Verbindungstöne, keine Stundenansage).
- **Sprechen**: Sprechtaste drücken oder auf den Knopf **SPRECHEN** klicken. Der Knopf wird rot und zählt von **3:00** herunter. Bei 10 Sekunden kommt ein Warnton, bei 0:00 hört der Client von selbst auf zu senden.
- Während des Sendens sind die Menüs, die Einstellungen und die Speichertasten gesperrt.
- Oben steht, wer gerade spricht: „Uhrzeit – RX: Rufzeichen, Name; Stadt“.
- Nach dem Durchgang steht dort, wer **zuletzt** gesprochen hat, mit Uhrzeit.
- Unten neben der Sprechtaste gibt es zwei Pegelbalken: **Mic** (dein Mikrofon) und **Net** (was von der Gegenstation ankommt).

## 6. Teilnehmerliste

- Die Farbe zeigt den Status: grün QRV, gelb QRL, grau QRT, rot = spricht gerade.
- Ein **rotes Verbotszeichen** bedeutet: stummgeschaltet oder gesperrt.
- Ein Symbol zeigt die Art des Teilnehmers: PC, Gateway, Crosslink oder Parrot.
- In der Spalte **Beschreibung** steht, was der Teilnehmer bei sich eingetragen hat.
- Der Reiter **Ereignisprotokoll** zeigt, wer wann gekommen und gegangen ist, außerdem Verbindungen und Hinweise.

## 7. Chat

- Unten Text eingeben und mit **Enter** oder **Senden** abschicken.
- **Private Nachricht**: neben dem Eingabefeld den Empfänger wählen, oder Rechtsklick auf einen Teilnehmer › „Private Nachricht an …“.

## 8. Speichertasten

Unten neben der Pegelanzeige sind **6 Speichertasten** für Server und Raum.

- **Speichern**: oben Server und Raum auswählen, dann eine Taste **10 Sekunden gedrückt halten**, bis es piept.
- **Benutzen**: Taste kurz drücken. Der Client verbindet sich mit diesem Server und Raum oder wechselt dorthin.
- Belegte Tasten sind farbig. Die Taste, mit deren Server und Raum man gerade verbunden ist, leuchtet voll. Leere Tasten haben einen gestrichelten Rand.

### Mini-Ansicht

Ein kleines Fenster, das immer im Vordergrund bleibt. Es zeigt Server und Raum, wer gerade spricht (grün = RX, rot = TX mit Restzeit) und hat eine große Sprechtaste.

- **Öffnen**: oben auf **▣ Mini** klicken, oder Menü Ansicht › Mini-Ansicht, oder Strg+M (Mac: Cmd+M). Die Verbindung bleibt bestehen.
- **Verschieben**: an einer freien Stelle mit der Maus packen und ziehen. Die Position wird gemerkt.
- Unter der Anzeige steht, wer zuletzt gesprochen hat, unter der Sprechtaste ein Pegelbalken: beim Senden **Mic** (Mikrofon), beim Empfang **Net** (Gegenstation).
- **Server/Raum wechseln**: oben auf Server und Raum (mit dem ▾) klicken. Es erscheinen die belegten Speichertasten und die Räume des aktuellen Servers.
- **Zurück zur großen Ansicht**: auf **⤢** klicken oder doppelt ins Fenster klicken.
- Die Sprechtaste der Tastatur (z. B. Leertaste) funktioniert auch hier.

## 9. Admin-Funktionen

Diese gibt es nur, wenn der Server einem Adminrechte gibt (Admin oder Besitzer des Servers).

- **Rechtsklick auf einen Teilnehmer**: Stummschalten / Stummschaltung aufheben, Sperren (blockieren). Der Besitzer kann außerdem Adminrechte geben und entziehen. Dabei kann man einen Kommentar eingeben.
- Weitere Reiter erscheinen oben, z. B. **Stummliste**, **Sperrliste**, **Adminliste**. Mit Rechtsklick hebt man dort Einträge wieder auf.
- Reiter **Zugriffsliste**:
  - Teilnehmer per E-Mail hinzufügen oder entfernen.
  - Häkchen „darf sprechen“ setzen.
  - Den Raum auf „nur Aufgeführte“ stellen.
  - **Info-Nachricht** setzen: Diesen Text sehen Teilnehmer beim Betreten des Raums.

## 10. Gateway-Betrieb (Testphase)

Damit verbindet der Client ein Funkgerät mit einem FRN-Raum: Was im Raum gesprochen wird, geht auf Funk, und was das Funkgerät empfängt, geht in den Raum. Eingeschaltet wird das unter **Einstellungen › Gateway**. Crosslink gibt es nicht.

**Anschließen:** Lautsprecher- oder Datenausgang des Funkgeräts an den Eingang einer Soundkarte, Ausgang der Soundkarte an den Mikrofon- oder Dateneingang des Funkgeräts, dazu eine Leitung zum Tasten (PTT). Am besten eine **eigene USB-Soundkarte** nur für das Funkgerät nehmen, sonst teilen sich PC-Töne und Funk einen Ausgang. Der Client schaltet die PC-Töne in diesem Fall ab. RS232-Leitungen (RTS, DTR) nie direkt an die PTT legen, sondern über einen Transistor oder Optokoppler.

**Soundkarte:** Frequenz eintragen (so sehen die anderen das Gateway), Ein- und Ausgang wählen, Pegel einstellen. Der Hochpass nimmt CTCSS-Töne und Brummen heraus.

**Sendetaste (PTT):**
- **Serielle Schnittstelle:** RS232, Schnittstellenkarten und USB-Seriell (FTDI, Prolific, CH340, CP210x), über RTS oder DTR.
  - Belegung am 9-poligen Stecker, passend zu den üblichen FRN-Interfaces: PTT an RTS (Pin 7) oder DTR (Pin 4), Masse Pin 5, Rauschsperre an CTS (Pin 8) oder DSR (Pin 6), wählbar auch DCD (Pin 1) und RI (Pin 9). Voreingestellt sind DTR und CTS; tastet das Interface nicht, die andere Leitung wählen.
  - Die andere der beiden Leitungen kann dauernd an sein (Versorgung für das Interface) oder anzeigen, dass gerade Funk in den Raum geht oder der Server verbunden ist.
  - Sendet das Funkgerät dauernd und hört beim Tasten auf: „Umgekehrt“ einschalten.
- **Pilotton:** für Interfaces, die nur an der Soundkarte hängen. Beim Senden liegt auf dem rechten Kanal ein Dauerton (2000 Hz), der die PTT schaltet; der Ton fürs Funkgerät kommt nur links (Kanäle lassen sich tauschen). Den Ausgang dafür laut genug stellen.
- **USB-Soundinterface:** Interfaces mit CM108/CM119 und das AIOC-Kabel (GPIO 1 bis 4, üblich ist 3).
- **USB-Relaiskarten:** mit CH340 (seriell) oder ohne Treiber (HID, „USBRelay“).
- **CAT:** Icom (CI-V), Kenwood/Elecraft, Yaesu oder ein eigener Befehl.
- **Hamlib:** über `rigctld`; das muss so gestartet sein, dass es die PTT schalten darf (z. B. mit `-P RIG`).
- **GPIO:** nur Linux, z. B. Raspberry Pi.
- **Keine:** das Funkgerät sendet über seine eigene VOX.

**Rauschsperre:** Über **VOX** (Tonpegel, braucht nur die Soundkarte) oder über ein **COS-Signal** des Funkgeräts an der seriellen Schnittstelle (CTS, DSR, DCD, RI), am CM108-Interface oder an GPIO. Bei VOX muss die Rauschsperre am Funkgerät geschlossen sein, sonst geht das Rauschen in den Raum.

**Zeiten:** *PTT-Vorlauf* (Zeit zwischen PTT und Ton), *PTT-Haltezeit* (PTT bleibt nach dem Ton noch an), *Empfang sperren* (kurz nach dem Senden nicht auf den Empfänger hören), eine *Pause vor der Antwort* für Funkgeräte, die langsam umschalten, *Empfang sperren nach dem Start* und die längste Sendezeit. Vom Funk in den Raum gilt immer die Grenze von 3 Minuten.

**Töne auf Funk:** Quittungston, Roger-Piep und Hinweistöne einzeln wählbar; die Tondateien kommen aus dem Reiter „Töne“. Dazu auf Wunsch Stundenansage und eine Kennung (Rufzeichen in Morse oder eigene Tondatei) in festen Abständen. Statt einer Datei geht auch ein Ordner, dann kommen die WAV-Dateien der Reihe nach. Einzeln einschaltbar sind kurze Töne am Anfang jeder Sendung auf Funk und am Anfang und Ende jedes Durchgangs in den Raum.

**Fernbedienung:** Mit DTMF-Tönen vom Funkgerät aus den Raum wechseln. Je Zeile ein Code, zum Beispiel `*01#=World` oder für einen anderen Server `*02#=server.example.org:10024/Test`. Der Code muss innerhalb von 15 Sekunden eingetippt sein, gewechselt wird nach dem Loslassen der Sprechtaste. Jeder auf dem Funkkanal kann die Codes benutzen, und im Raum hört man die Töne mit. Auf Wunsch antwortet das Gateway auf Privatnachrichten mit einem festen Text.

**Testen:** Unten auf der Seite **„Test starten“** drücken. Dann zeigt der Balken den Pegel vom Funkgerät und der Text darunter, ob die Rauschsperre offen ist. „PTT 2 Sekunden“ und „Testton 3 Sekunden“ schalten das Funkgerät **wirklich** auf Senden.

**Im Betrieb** steht unten rechts der Zustand des Gateways. Bricht die Verbindung ab, versucht der Client es ohne Meldungsfenster immer wieder. Für den Dauerbetrieb unter „Sonstiges“ das automatische Verbinden beim Programmstart einschalten und am Rechner den Ruhezustand abschalten. **QRL** sendet nichts vom Funk in den Raum, **QRT** schaltet das Gateway ganz still.

**Wichtig:** Beim Beenden schaltet der Client die PTT aus. Stürzt der Rechner ab, kann ein Relais oder ein CM108-Interface aber eingeschaltet bleiben. Deshalb am Funkgerät zusätzlich die Sendezeitbegrenzung (TOT) einschalten. Für den Betrieb eines Gateways gelten die Regeln der jeweiligen Funkanwendung und des Landes; dafür ist der Betreiber verantwortlich.

## 11. Hilfe bei Problemen

- **Kein Ton oder kein Mikrofon**: in den Einstellungen das richtige Gerät wählen. Auf dem Mac in den Systemeinstellungen › Datenschutz › Mikrofon den FRN-Client erlauben.
- **Ton knackt oder hat Lücken**: Im Ereignisprotokoll steht nach jedem Durchgang, ob die Lücken aus dem Internet oder vom eigenen Rechner kommen.
- **Programm startet nicht (Windows)**: Die Fehlermeldung steht in `%APPDATA%\FRN-Client\start_fehler.log`.
