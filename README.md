# FRN-Client DL9LA

Ein freier Client für das **Free Radio Network (FRN)** mit grafischer Oberfläche für **Windows, macOS und Linux**.
Geschrieben in Python mit Qt (PySide6).

> **Hinweis:** Dies ist ein **inoffizieller** Client.
> Das FRN-Protokoll wurde anhand öffentlich verfügbarer Beschreibungen nachgebaut, damit der Client mit bestehenden FRN-Servern zusammenarbeitet.

## Was er kann

- Anmelden an FRN-Servern (nur PC-Betrieb, kein Gateway/Crosslink)
- Serverliste vom Sysman als Baum (Server › Räume › Teilnehmer), Raumwechsel
- Teilnehmerliste mit Status (QRV/QRL/QRT), Beschreibung, Stumm-/Sperr-Symbol
- Hören und Sprechen (GSM 06.10), Sprechtaste frei belegbar, halten oder einrasten
- 3-Minuten-Sendezähler mit Warnton und automatischem Ende
- Chat, auch privat
- Admin-Funktionen: stummschalten, sperren, Adminrechte, Zugriffsliste, Info-Nachricht, Kommentare
- Ereignisprotokoll, Uhr, Stundenansage (nur lokal, abschaltbar)
- 6 Speichertasten für Server + Raum
- Mehrere Konten, mehrere dunkle und helle Farbmodi

## Installieren

Fertige Pakete gibt es unter **Releases**:

- **Windows:** `FRN-Client-x.y.z-Windows.zip` entpacken und das Setup starten.
- **macOS (Apple-Chip):** DMG öffnen, FRN-Client in „Programme“ ziehen. Beim ersten Start Rechtsklick › Öffnen (das Programm ist nicht bei Apple signiert).
- **Linux:** folgt.

## Selbst starten (aus dem Quelltext)

```
python3 -m pip install PySide6-Essentials sounddevice
python3 frn_client.py
```

Zusätzlich wird die GSM-Bibliothek **libgsm** gebraucht (Linux: Paket `libgsm1`; Mac/Windows: siehe `bau/`).

## Einstellungen und Datenschutz

Die Einstellungen liegen in `einstellungen.txt` im Datenordner
(Windows `%APPDATA%\FRN-Client`, macOS `~/Library/Application Support/FRN-Client`, Linux `~/.config/frn-client`).
**Das FRN-Passwort steht dort im Klartext.** Diese Datei nie weitergeben oder hochladen.

## Pakete bauen

- macOS: `bash bau/build_mac.sh`
- Windows: Schritte in `bau/build_windows.sh` (Installer mit NSIS)

## Lizenz

Copyright (C) 2026 Marizio, DL9LA

Dieses Programm ist freie Software: Sie können es unter den Bedingungen der
**GNU General Public License Version 3** oder (nach Ihrer Wahl) jeder späteren Version weitergeben und/oder verändern.
Es wird OHNE JEDE GEWÄHRLEISTUNG bereitgestellt. Den vollständigen Text finden Sie in `LICENSE`.

Mitgelieferte Bausteine anderer Autoren und deren Lizenzen: siehe `DRITTANBIETER.md` und Ordner `LIZENZEN/`.
