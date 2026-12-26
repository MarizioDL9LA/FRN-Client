# FRN-Client für Windows, macOS, Linux und Android

> [!IMPORTANT]
> **Stand Dezember 2026:** Version 0.1.31 bleibt jetzt erst einmal so bestehen. Für Rückmeldungen bin ich dankbar. Ich sammle sie und arbeite sie gebündelt ab, statt für jede Kleinigkeit eine neue Version herauszubringen. Updates gibt es alle paar Wochen, und wenn es dringend ist, auch zeitnah. Der Client ist ein privates Projekt in meiner Freizeit, deshalb geht es so schnell voran, wie Zeit und Beruf es zulassen. Danke für euer Verständnis und viel Spaß beim Funken!
>
> **As of December 2026:** version 0.1.31 will stay as it is for now. I am grateful for feedback. I collect it and work through it in batches instead of releasing a new version for every small issue. Updates come every few weeks, and sooner if something is urgent. The client is a private project in my spare time, so things move as fast as my time and job allow. Thank you for your understanding, and have fun on the air!
>
> **Diciembre de 2026:** la versión 0.1.31 se queda así por ahora. Agradezco cualquier comentario. Los recojo y los resuelvo por bloques, en lugar de publicar una versión nueva por cada pequeño problema. Habrá actualizaciones cada pocas semanas y, si algo es urgente, antes. El cliente es un proyecto privado que hago en mi tiempo libre, así que avanza tan rápido como me lo permiten el tiempo y el trabajo. ¡Gracias por vuestra comprensión y que disfrutéis en el aire!

Kostenloser **FRN-Client** für das **Free Radio Network (FRN)** mit moderner Oberfläche: hören, sprechen und chatten am PC, am Mac, auf dem Handy, auf dem Tablet und auf Android-Funkgeräten. Von DL9LA.

**[Neueste Version herunterladen](https://github.com/MarizioDL9LA/FRN-Client/releases/latest)** (Windows, macOS, Linux, Android)

**English:** Free **FRN client** for the **Free Radio Network** on Windows, Mac, Linux and Android. Listen, talk and chat from your PC, phone or tablet. Interface in English, German and Spanish. [Download the latest version](https://github.com/MarizioDL9LA/FRN-Client/releases/latest).

**Español:** **Cliente FRN** gratuito para la **Free Radio Network** en Windows, Mac, Linux y Android. Escucha, habla y chatea desde el PC, el móvil o la tableta. Interfaz en español, inglés y alemán. [Descargar la última versión](https://github.com/MarizioDL9LA/FRN-Client/releases/latest).

Am PC in Python mit Qt (PySide6) geschrieben, unter Android in Java ohne fremde Bibliotheken.

> **Hinweis:** Dies ist ein **inoffizieller** Client.
> Das FRN-Protokoll wurde anhand öffentlich verfügbarer Beschreibungen nachgebaut, damit der Client mit bestehenden FRN-Servern zusammenarbeitet.

> **Privates Projekt, kein Support:** Ich teile den Client gern zum Benutzen. Fehler dürfen gemeldet werden, aber ob und wann ich sie bearbeite, entscheide ich selbst. Es gibt keinen Support und keine Weiterentwicklung auf Zuruf. Bitte so benutzen, wie er ist, oder eben nicht.
> *Private project, no support: feel free to use it and to report bugs, but whether and when they get fixed is up to me. Use it as it is, or don't.*

## Was er kann

- Anmelden an FRN-Servern (PC- und Gateway-Betrieb, kein Crosslink); beim Wechsel von Server oder Raum wartet er, bis die alte Anmeldung sauber beendet ist (keine Doppelanmeldungen)
- Serverliste vom Systemmanager (Sysman) als Baum (Server › Räume › Teilnehmer) mit Teilnehmerzahlen, aktualisiert sich von selbst; Suchfeld für Server, Raum oder Rufzeichen; Doppelklick auf einen Raum wechselt dorthin
- Eingebaute Systemmanager: `sysman.freeradionetwork.de:10025` (DE), `sysman.freeradionetwork.eu:10025` (EU) und `sysman.lpd-net.ru:10025` (RU). Weitere kann man jederzeit selbst eintragen (Einstellungen › Zugangsdaten › Systemmanager › ＋), z. B. wenn es neue gibt
- **Mehrere Konten**: z. B. je ein Konto für DE, EU und RU, jeweils mit eigenen Zugangsdaten und eigenem Systemmanager. Gewechselt wird mit einem Klick oben im Hauptfenster bei „Konto“, die Serverliste stellt sich dabei automatisch um
- Passwort direkt aus dem Programm beim Systemmanager anfordern
- Teilnehmerliste als Karten: Symbol je Art (PC, Gateway, Crosslink, Parrot), Status-Farbe und -Plakette (QRV/QRL/QRT), Rufzeichen groß, Ort und Beschreibung darunter, bei Gateways die Frequenz; wer gerade sendet, wird rot hervorgehoben; Stumm-/Sperr-Symbol
- Hören und Sprechen (GSM 06.10), Sprechtaste frei belegbar, halten oder einrasten, auch im Hintergrund und als Taster an einer seriellen Schnittstelle (RS232/USB)
- **Gateway-Betrieb** (Testphase): Funkgerät über Soundkarte mit einem Raum verbinden. PTT über RS232/USB-Seriell (RTS/DTR), Pilotton, CM108-Interfaces, USB-Relais, CAT, Hamlib oder GPIO (Linux), Rauschsperre über VOX oder COS, einstellbare Vorlauf- und Haltezeit, Quittungstöne, Kennung
- 3-Minuten-Sendezähler mit Warnton und automatischem Ende
- Chat, auch privat; einklappbar für mehr Platz, klappt bei einer Nachricht von selbst auf
- Mini-Ansicht: kleines Fenster, immer im Vordergrund, mit Sprechtaste, RX/TX-Anzeige und Auswahl der Speichertasten
- Anzeige, wer zuletzt gesprochen hat; Pegelbalken für Mikrofon (Mic) und Empfang (Net)
- Admin-Funktionen: stummschalten, sperren, Adminrechte, Zugriffsliste, Info-Nachricht, Kommentare
- Ereignisprotokoll, Uhr, Stundenansage auf Deutsch, Englisch oder Spanisch, auch mit eigenen Aufnahmen (nur lokal, abschaltbar)
- 6 Speichertasten für Server + Raum (kurz drücken = verbinden, 10 Sekunden halten = aktuellen Server und Raum speichern)
- Eigener Status QRV/QRL/QRT steuert Hören und Senden, automatisch neu verbinden nach Abbruch
- Signaltöne einzeln abschaltbar oder durch eigene WAV-Dateien ersetzbar
- Modernes Aussehen mit mehreren dunklen und hellen Farbmodi (Standard: Türkisblau), Schriftgröße einstellbar, Pegelanzeige fürs Mikrofon mit Mikrofontest
- Meldung beim Start, wenn es eine neue Version gibt, mit Knopf „Installieren“: lädt das passende Paket, prüft es über die Prüfsumme von GitHub und installiert es (abschaltbar)
- Sprache jederzeit oben im Menü „🌐 Language“ umstellbar
- Oberfläche auf Deutsch, Englisch und Spanisch (User interface in English and Spanish)

Eine ausführliche Bedienungsanleitung steht in [ANLEITUNG.md](ANLEITUNG.md).

## Installieren

Fertige Pakete gibt es unter **Releases**:

- **Windows:** `FRN-Client-x.y.z-Windows.zip` entpacken und das Setup starten.
- **macOS (Apple-Chip):** DMG öffnen, FRN-Client in „Programme“ ziehen. Das Programm ist nicht bei Apple signiert, deshalb blockiert macOS den ersten Start: einmal öffnen, die Meldung mit „Fertig“ schließen, dann **Systemeinstellungen › Datenschutz & Sicherheit** öffnen, ganz nach unten scrollen und bei „FRN-Client“ auf **„Dennoch öffnen“** klicken, mit Passwort bestätigen. Danach startet es normal. Das Mikrofon beim ersten Sprechen erlauben.
- **Linux (Debian, Ubuntu, Mint, Raspberry Pi OS):** `frn-client_x.y.z_amd64.deb` bzw. `_arm64.deb` doppelklicken und „Installieren“. Danach steht der FRN-Client im Menü.
  **Update auf eine neue Version:** Ab Version 0.1.18 im FRN-Client oben im Menü **Client › „Update installieren …“** wählen, die neue .deb-Datei aussuchen und das eigene Passwort eingeben. Danach das Programm neu starten. (Ein Doppelklick auf die neue .deb funktioniert unter Ubuntu 24.04 nicht, weil das App Center eine .deb nicht über eine vorhandene Version installieren kann; es zeigt dann nur grau „Installed“.) Ältere Versionen bis 0.1.17 einmalig im Terminal entfernen: `sudo apt remove frn-client`, danach die neue .deb doppelklicken. Zum Deinstallieren gibt es ab 0.1.18 im Anwendungsmenü den Eintrag **„FRN-Client deinstallieren“**. Die Einstellungen bleiben immer erhalten (Ordner `~/.config/frn-client`).
- **Andere Linux-Distributionen:** `FRN-Client-x.y.z-Linux-<arch>.tar.xz` entpacken und `FRN-Client` starten (ohne root).
- **Android (Handy, Tablet, Funkgeräte wie Hytera P50, ab Android 7):** `FRN-Client-x.y.z-Android.apk` herunterladen, öffnen und das Installieren erlauben. Einzelheiten in [android/ANLEITUNG.md](android/ANLEITUNG.md).

## Selbst starten (aus dem Quelltext)

```
python3 -m pip install PySide6-Essentials sounddevice
python3 frn_client.py
```

Zusätzlich wird die GSM-Bibliothek **libgsm** gebraucht (Linux: Paket `libgsm1`; Mac/Windows: siehe `bau/`).

## Eigene Stundenansagen

Mitgeliefert ist die Stundenansage auf Deutsch, Englisch und Spanisch, passend zur eingestellten Sprache. So tauscht man sie gegen eigene Aufnahmen:

1. 24 Dateien aufnehmen und **`stunde_00.wav`** bis **`stunde_23.wav`** nennen (WAV, 16 Bit, mono).
2. In einen beliebigen Ordner legen, z. B. „Meine Ansagen“.
3. Im Programm unter **Einstellungen › Töne › „Eigene Ansagen“** auf „Ordner wählen …“ klicken, den Ordner wählen und speichern.
4. Mit ▶ die Ansage der aktuellen Stunde probehören.

Der Ordner gilt immer für die gerade eingestellte Sprache, man kann also für Deutsch, Englisch und Spanisch je einen eigenen wählen. Fehlt eine Stunde im Ordner, springt die mitgelieferte Ansage ein. Feld leer = mitgelieferte Ansage.

## Einstellungen und Datenschutz

Die Einstellungen liegen in `einstellungen.txt` im Datenordner
(Windows `%APPDATA%\FRN-Client`, macOS `~/Library/Application Support/FRN-Client`, Linux `~/.config/frn-client`).
**Das FRN-Passwort steht dort im Klartext.** Diese Datei nie weitergeben oder hochladen.

## Pakete bauen

- macOS: `bash bau/build_mac.sh`
- Windows: Schritte in `bau/build_windows.sh` (Installer mit NSIS)
- Linux: `bash bau/build_linux.sh` (baut x86_64 und aarch64)
- Android: `bash android/bau/bau.sh`, siehe [android/ANLEITUNG.md](android/ANLEITUNG.md)

## Lizenz

Copyright (C) 2026 Marizio, DL9LA

Dieses Programm ist freie Software: Sie können es unter den Bedingungen der
**GNU General Public License Version 3** oder (nach Ihrer Wahl) jeder späteren Version weitergeben und/oder verändern.
Es wird OHNE JEDE GEWÄHRLEISTUNG bereitgestellt. Den vollständigen Text finden Sie in `LICENSE`.

Mitgelieferte Bausteine anderer Autoren und deren Lizenzen: siehe `DRITTANBIETER.md` und Ordner `LIZENZEN/`.
