# -*- coding: utf-8 -*-
# FRN-Client – Sprachumschaltung der Oberflaeche (Deutsch, Englisch, Spanisch)
# Copyright (C) 2026 Marizio, DL9LA – GPL-3.0-or-later
"""Uebersetzt die Oberflaeche zur Laufzeit.

Der Programmtext bleibt deutsch. Beim Start wird mit installieren(sprache)
an den Stellen eingehakt, an denen Text sichtbar wird (Beschriftungen,
Knoepfe, Reiter, Menues, Hinweise, Meldungsfenster). Dort wird
- ein bekannter Text 1:1 ersetzt (WOERTER),
- ein zusammengesetzter Text ueber ein Muster ersetzt (MUSTER); die
  eingesetzten Teile werden ihrerseits uebersetzt, wenn sie bekannt sind.
Unbekannter Text (Rufzeichen, Raumnamen, Servernachrichten) bleibt wie er ist.
"""
import re

SPRACHEN = [("de", "Deutsch"), ("en", "English"), ("es", "Español")]
SPRACHE = "de"

# (Deutsch, Englisch, Spanisch)
_WOERTER = [
    # --- Sprechtaste im Hintergrund / seriell (0.1.30)
    ("Aus", "Off", "Apagado"),
    ("Diese Taste wirkt nur, solange der FRN-Client vorne ist, sonst würde Schreiben in anderen Programmen senden. Für Senden auch im Hintergrund eine Taste wie F9, Pause oder Rollen wählen.",
     "This key only works while FRN-Client is in front, otherwise typing in other programs would transmit. To transmit from the background as well, choose a key such as F9, Pause or Scroll Lock.",
     "Esta tecla solo funciona mientras FRN-Client está delante; si no, escribir en otros programas transmitiría. Para transmitir también en segundo plano, elige una tecla como F9, Pausa o Bloq Despl."),
    ("Diese Taste wirkt auch, wenn ein anderes Programm vorne ist.",
     "This key also works when another program is in front.",
     "Esta tecla también funciona cuando otro programa está delante."),
    ("Diese Taste wirkt auch, wenn ein anderes Programm vorne ist. Auf dem Mac dafür einmal unter Systemeinstellungen › Datenschutz & Sicherheit › Eingabeüberwachung den FRN-Client erlauben.",
     "This key also works when another program is in front. On the Mac, allow FRN-Client once under System Settings › Privacy & Security › Input Monitoring.",
     "Esta tecla también funciona cuando otro programa está delante. En el Mac, permite una vez FRN-Client en Ajustes del Sistema › Privacidad y seguridad › Monitorización de entrada."),
    ("<b>Taster an serieller Schnittstelle</b> (RS232 oder USB-Seriell)",
     "<b>Button on a serial port</b> (RS232 or USB serial)", "<b>Pulsador en puerto serie</b> (RS232 o USB-serie)"),
    ("Schnittstelle:", "Port:", "Puerto:"),
    ("Eingang:", "Input:", "Entrada:"),
    ("Umgekehrt (Taster öffnet beim Drücken)", "Inverted (button opens when pressed)", "Invertido (el pulsador abre al pulsar)"),
    ("DTR (Pin 4) und RTS (Pin 7) werden eingeschaltet. Den Taster zwischen DTR oder RTS und den gewählten Eingang schalten (9-poliger Stecker). Verhalten wie bei der Taste oben.",
     "DTR (pin 4) and RTS (pin 7) are switched on. Wire the button between DTR or RTS and the selected input (9-pin connector). Behaves like the key above.",
     "DTR (pin 4) y RTS (pin 7) se activan. Conecta el pulsador entre DTR o RTS y la entrada elegida (conector de 9 pines). Funciona igual que la tecla de arriba."),
    ("Sprechtaster gedrückt", "PTT button pressed", "Pulsador PTT pulsado"),
    ("Sprechtaster losgelassen", "PTT button released", "Pulsador PTT soltado"),
    ("Damit die Sprechtaste auch im Hintergrund geht: Systemeinstellungen › Datenschutz & Sicherheit › Eingabeüberwachung › FRN-Client erlauben, dann den FRN-Client neu starten.",
     "To use the PTT key in the background: allow FRN-Client under System Settings › Privacy & Security › Input Monitoring, then restart FRN-Client.",
     "Para usar la tecla PTT en segundo plano: permite FRN-Client en Ajustes del Sistema › Privacidad y seguridad › Monitorización de entrada y reinicia FRN-Client."),
    # --- Hauptfenster, Menues
    ("Client", "Client", "Cliente"),
    ("Einstellungen …", "Settings …", "Ajustes …"),
    ("Über FRN-Client …", "About FRN-Client …", "Acerca de FRN-Client …"),
    ("Über FRN-Client", "About FRN-Client", "Acerca de FRN-Client"),
    ("Beenden", "Quit", "Salir"),
    ("Ansicht", "View", "Ver"),
    ("Farbmodus", "Colour scheme", "Esquema de color"),
    ("Verbinden", "Connect", "Conectar"),
    ("Trennen", "Disconnect", "Desconectar"),
    ("Server:", "Server:", "Servidor:"),
    ("Raum:", "Room:", "Sala:"),
    ("Status:", "Status:", "Estado:"),
    ("Konto:", "Account:", "Cuenta:"),
    ("⚙  Einstellungen", "⚙  Settings", "⚙  Ajustes"),
    ("Diesen Server aus der Liste der zuletzt benutzten löschen",
     "Remove this server from the recently used list", "Quitar este servidor de la lista de recientes"),
    ("Konto wechseln (Zugangsdaten und Systemmanager)",
     "Switch account (login data and system manager)", "Cambiar de cuenta (datos de acceso y gestor del sistema)"),
    ("Chat einklappen", "Collapse chat", "Plegar chat"),
    ("Chat aufklappen", "Expand chat", "Desplegar chat"),
    ("▣  Mini", "▣  Mini", "▣  Mini"),
    ("Mini-Ansicht (immer im Vordergrund)", "Mini view (always on top)", "Vista mini (siempre visible)"),
    ("Kleine Ansicht, immer im Vordergrund", "Small view, always on top", "Vista pequeña, siempre visible"),
    ("Zurück zur großen Ansicht", "Back to the full view", "Volver a la vista completa"),
    ("Bereit", "Ready", "Listo"),
    ("Speicher", "Memory", "Memoria"),
    ("Keine Speicherplätze belegt", "No memory slots in use", "Ninguna memoria ocupada"),
    ("Räume auf diesem Server", "Rooms on this server", "Salas en este servidor"),
    ("Klicken: gespeicherten Server/Raum oder anderen Raum wählen",
     "Click: choose a saved server/room or another room", "Clic: elegir servidor/sala guardado u otra sala"),
    ("Server, Raum oder Rufzeichen suchen …", "Search server, room or callsign …", "Buscar servidor, sala o indicativo …"),
    ("sendet", "on air", "transmitiendo"),
    ("du", "you", "tú"),
    ("Doppelklick auf einen Raum wechselt dorthin", "Double-click a room to go there",
     "Doble clic en una sala para entrar"),
    ("Doppelklick: in diesen Raum gehen", "Double-click: go to this room", "Doble clic: entrar en esta sala"),
    ("Serverliste", "Server list", "Lista de servidores"),
    ("Serverliste einklappen", "Hide server list", "Ocultar lista de servidores"),
    ("Serverliste ausklappen", "Show server list", "Mostrar lista de servidores"),
    ("Teilnehmer im Raum", "Users in room", "Usuarios en la sala"),
    ("Teilnehmer", "Users", "Usuarios"),
    ("Ereignisprotokoll", "Event log", "Registro de eventos"),
    ("Chat", "Chat", "Chat"),
    ("an alle", "to everyone", "a todos"),
    ("Nachricht eingeben, Enter zum Senden", "Type a message, Enter to send",
     "Escribe un mensaje, Intro para enviar"),
    ("Senden", "Send", "Enviar"),
    ("Pegel der Gegenstation (was aus dem Netz ankommt)", "Level of the other station (what arrives from the network)",
     "Nivel de la otra estación (lo que llega de la red)"),
    ("Grün = leise bis gut, Gelb (ab -12 dB) = kräftig, richtig für Sprache, Rot (ab -3 dB) = zu laut",
     "Green = quiet to good, yellow (from -12 dB) = strong, right for speech, red (from -3 dB) = too loud",
     "Verde = bajo a bien, amarillo (desde -12 dB) = fuerte, correcto para voz, rojo (desde -3 dB) = demasiado alto"),
    ("Grün = leise bis gut, Gelb (ab -12 dB) = kräftig, richtig für Sprache, Rot (ab -3 dB) = zu laut, Verstärkung zurücknehmen.",
     "Green = quiet to good, yellow (from -12 dB) = strong, right for speech, red (from -3 dB) = too loud, reduce the gain.",
     "Verde = bajo a bien, amarillo (desde -12 dB) = fuerte, correcto para voz, rojo (desde -3 dB) = demasiado alto, baja la ganancia."),
    ("SPRECHEN", "TALK", "HABLAR"),
    ("Nicht verbunden", "Not connected", "No conectado"),
    ("Nicht verbunden.", "Not connected.", "No conectado."),
    ("Bereit  ·  kein Durchgang", "Ready  ·  no transmission", "Listo  ·  sin transmisión"),
    ("TX: warte auf Sendeerlaubnis …", "TX: waiting for permission to send …", "TX: esperando permiso para transmitir …"),
    ("du sendest", "you are transmitting", "estás transmitiendo"),
    ("Uhrzeit dieses Rechners", "Time on this computer", "Hora de este ordenador"),
    ("Speichertasten", "Memory buttons", "Botones de memoria"),
    ("Kein Server ausgewählt, nichts gespeichert.", "No server selected, nothing saved.",
     "Ningún servidor seleccionado, no se guardó nada."),
    ("Leerer Raum", "Empty room", "Sala vacía"),
    # Status
    ("QRV – hören und senden", "QRV – listen and transmit", "QRV – escuchar y transmitir"),
    ("QRL – nur hören", "QRL – listen only", "QRL – solo escuchar"),
    ("QRT – stumm, Senden gesperrt", "QRT – muted, transmitting locked", "QRT – silencio, transmisión bloqueada"),
    ("QRL: nur hören, Senden gesperrt", "QRL: listen only, transmitting locked",
     "QRL: solo escuchar, transmisión bloqueada"),
    ("QRT: weder hören noch senden", "QRT: neither listen nor transmit", "QRT: ni escuchar ni transmitir"),
    ("Senden geht nur im Status QRV.", "Transmitting only works in status QRV.",
     "Solo se puede transmitir en estado QRV."),
    ("Sendezeit von 3 Minuten erreicht, Durchgang automatisch beendet.",
     "3 minute transmit limit reached, transmission ended automatically.",
     "Se alcanzó el límite de 3 minutos, transmisión terminada automáticamente."),
    ("Sendezeit von 3 Minuten erreicht, Durchgang beendet.", "3 minute transmit limit reached, transmission ended.",
     "Se alcanzó el límite de 3 minutos, transmisión terminada."),
    ("Keine Sendeerlaubnis (spricht gerade jemand?)", "No permission to send (is someone talking?)",
     "Sin permiso para transmitir (¿está hablando alguien?)"),
    ("Verbinde in 5 Sekunden neu …", "Reconnecting in 5 seconds …", "Reconectando en 5 segundos …"),
    ("Verbindung verloren", "Connection lost", "Conexión perdida"),
    ("Anmeldung abgelehnt", "Login rejected", "Inicio de sesión rechazado"),
    ("Keine Verbindung", "No connection", "Sin conexión"),
    ("Melde ab, bitte kurz warten …", "Logging off, please wait a moment …", "Cerrando sesión, espera un momento …"),
    ("Einstellungen sind gesperrt, solange du verbunden bist. Bitte erst trennen.",
     "Settings are locked while you are connected. Please disconnect first.",
     "Los ajustes están bloqueados mientras estás conectado. Desconecta primero."),
    ("Gesperrt, solange du verbunden bist. Erst trennen.", "Locked while you are connected. Disconnect first.",
     "Bloqueado mientras estás conectado. Desconecta primero."),
    ("Das Mikrofon liefert keinen Ton. Bitte in den Einstellungen ein anderes Eingabegerät wählen (und am Mac bei Parallels das Mikrofon erlauben).",
     "The microphone delivers no sound. Please choose another input device in the settings (and on a Mac allow the microphone for Parallels).",
     "El micrófono no entrega sonido. Elige otro dispositivo de entrada en los ajustes (y en un Mac permite el micrófono para Parallels)."),
    # Rechte
    ("Serverbesitzer", "server owner", "propietario del servidor"),
    ("Raumbesitzer", "room owner", "propietario de la sala"),
    ("Admin", "Admin", "Admin"),
    ("als Serverbesitzer", "as server owner", "como propietario del servidor"),
    ("als Raumbesitzer", "as room owner", "como propietario de la sala"),
    ("als Admin", "as admin", "como admin"),
    # Ereignisse / Verwaltung
    ("Verbindung", "Connection", "Conexión"),
    ("Info", "Info", "Info"),
    ("Zugriff", "Access", "Acceso"),
    ("Adminrechte", "Admin rights", "Derechos de admin"),
    ("Stummliste", "Mute list", "Lista de silenciados"),
    ("Sperrliste", "Block list", "Lista de bloqueados"),
    ("Adminliste", "Admin list", "Lista de admins"),
    ("Zugangsliste", "Access list", "Lista de acceso"),
    ("Zugangsmodus", "Access mode", "Modo de acceso"),
    ("Raum-Info", "Room info", "Info de la sala"),
    ("stummgeschaltet", "muted", "silenciado"),
    ("wieder freigeschaltet", "unmuted", "reactivado"),
    ("freigeschaltet", "unmuted", "reactivado"),
    ("gesperrt", "blocked", "bloqueado"),
    ("entsperrt", "unblocked", "desbloqueado"),
    ("zum Admin gemacht", "made admin", "hecho admin"),
    ("als Admin entfernt", "removed as admin", "quitado como admin"),
    ("Adminrechte gegeben", "admin rights given", "derechos de admin concedidos"),
    ("Adminrechte entzogen", "admin rights removed", "derechos de admin retirados"),
    ("nur noch hören", "listen only from now", "solo escuchar a partir de ahora"),
    ("wieder sprechen", "talk again", "volver a hablar"),
    ("jetzt", "now", "ahora"),
    ("nicht mehr", "no longer", "ya no"),
    ("stummschalten", "mute", "silenciar"),
    ("sperren", "block", "bloquear"),
    ("Stummschalten", "Mute", "Silenciar"),
    ("Stummschaltung aufheben", "Unmute", "Quitar silencio"),
    ("Sperren (blockieren)", "Block", "Bloquear"),
    ("Sperre aufheben", "Unblock", "Desbloquear"),
    ("Adminrechte geben", "Give admin rights", "Dar derechos de admin"),
    ("Adminrechte entziehen", "Remove admin rights", "Quitar derechos de admin"),
    ("von einem Admin stummgeschaltet", "muted by an admin", "silenciado por un admin"),
    ("darf laut Zugriffsliste nur hören", "may only listen (access list)", "solo puede escuchar (lista de acceso)"),
    ("Zugang", "Access", "Acceso"),
    ("Zugriffsliste", "Access list", "Lista de acceso"),
    ("Nur aufgeführte Teilnehmer dürfen in den Raum", "Only listed users may enter the room",
     "Solo los usuarios de la lista pueden entrar en la sala"),
    ("Nur Teilnehmer mit Häkchen dürfen sprechen", "Only ticked users may talk",
     "Solo los usuarios marcados pueden hablar"),
    ("Hinzufügen …", "Add …", "Añadir …"),
    ("Entfernen", "Remove", "Quitar"),
    ("Info-Nachricht (Begrüßung im Raum)", "Info message (room greeting)", "Mensaje de info (bienvenida en la sala)"),
    ("Text, den Teilnehmer beim Betreten des Raums sehen", "Text users see when they enter the room",
     "Texto que ven los usuarios al entrar en la sala"),
    ("Übernehmen", "Apply", "Aplicar"),
    ("E-Mail-Adresse des Teilnehmers:", "User's e-mail address:", "Dirección de correo del usuario:"),
    ("Aus der Zugriffsliste entfernen", "Remove from access list", "Quitar de la lista de acceso"),
    ("Keine E-Mail-Adresse für diesen Eintrag, Befehl nicht gesendet.",
     "No e-mail address for this entry, command not sent.",
     "No hay dirección de correo para esta entrada, orden no enviada."),
    ("Darf sprechen", "May talk", "Puede hablar"),
    ("Rufzeichen, Name", "Callsign, name", "Indicativo, nombre"),
    ("Kennung", "ID", "ID"),
    ("E-Mail", "E-mail", "Correo"),
    ("Kommentar", "Comment", "Comentario"),
    ("Zeitpunkt", "Time", "Hora"),
    ("Ort", "Location", "Lugar"),
    ("Land", "Country", "País"),
    ("Band", "Band", "Banda"),
    ("Band/Kanal", "Band/channel", "Banda/canal"),
    ("Adresse", "Address", "Dirección"),
    ("Netz", "Network", "Red"),
    ("Beschreibung", "Description", "Descripción"),
    ("Eintrag", "Entry", "Entrada"),
    ("(leer)", "(empty)", "(vacío)"),
    ("Status", "Status", "Estado"),
    ("Server, Raum", "Server, room", "Servidor, sala"),
    ("Typ", "Type", "Tipo"),
    ("Raum", "Room", "Sala"),
    ("Ton", "Sound", "Sonido"),
    # --- Einstellungen
    ("Einstellungen", "Settings", "Ajustes"),
    ("Zugangsdaten", "Login data", "Datos de acceso"),
    ("Audio Eingang", "Audio input", "Entrada de audio"),
    ("Audio Ausgang", "Audio output", "Salida de audio"),
    ("Sprechtaste", "Push-to-talk", "Tecla para hablar"),
    ("Töne", "Sounds", "Sonidos"),
    ("Sonstiges", "Other", "Otros"),
    ("Speichern", "Save", "Guardar"),
    ("Abbrechen", "Cancel", "Cancelar"),
    ("Systemmanager hinzufügen", "Add system manager", "Añadir gestor del sistema"),
    ("Adresse (Name:Port), z.B. sysman.beispiel.de:10025", "Address (name:port), e.g. sysman.example.org:10025",
     "Dirección (nombre:puerto), p. ej. sysman.ejemplo.es:10025"),
    ("Rufzeichen", "Callsign", "Indicativo"),
    ("Nur Großbuchstaben, Kleinbuchstaben werden umgewandelt.",
     "Capital letters only, lower case is converted.", "Solo mayúsculas, las minúsculas se convierten."),
    ("Nur Großbuchstaben, Ziffern und / (z.B. für /P). Kleinbuchstaben werden umgewandelt.",
     "Capital letters, digits and / only (e.g. for /P). Lower case is converted.",
     "Solo mayúsculas, cifras y / (p. ej. para /P). Las minúsculas se convierten."),
    ("Vorname", "First name", "Nombre"),
    ("Passwort aus der Mail des Systemmanagers", "Password from the system manager's e-mail",
     "Contraseña del correo del gestor del sistema"),
    ("Passwort anfordern", "Request password", "Solicitar contraseña"),
    ("Schickt deine Angaben an den Systemmanager. Das Passwort kommt dann per E-Mail.",
     "Sends your details to the system manager. The password then arrives by e-mail.",
     "Envía tus datos al gestor del sistema. La contraseña llegará por correo."),
    ("Stadt", "City", "Ciudad"),
    ("Stadtteil oder Locator", "District or locator", "Barrio o locator"),
    ("eigener Text (optional)", "your own text (optional)", "texto propio (opcional)"),
    ("Steht immer vorne in der Beschreibung (Programm und Version)",
     "Always at the start of the description (program and version)",
     "Siempre al principio de la descripción (programa y versión)"),
    ("Neu …", "New …", "Nueva …"),
    ("Neues Konto anlegen, z.B. für einen anderen Systemmanager", "Create a new account, e.g. for another system manager",
     "Crear una cuenta nueva, p. ej. para otro gestor del sistema"),
    ("Löschen", "Delete", "Borrar"),
    ("Umbenennen …", "Rename …", "Renombrar …"),
    ("Systemmanager:", "System manager:", "Gestor del sistema:"),
    ("Systemmanager", "System manager", "Gestor del sistema"),
    ("Rufzeichen:", "Callsign:", "Indicativo:"),
    ("Name:", "Name:", "Nombre:"),
    ("E-Mail:", "E-mail:", "Correo:"),
    ("Passwort:", "Password:", "Contraseña:"),
    ("Land:", "Country:", "País:"),
    ("Stadt:", "City:", "Ciudad:"),
    ("Stadtteil / Locator:", "District / locator:", "Barrio / locator:"),
    ("Beschreibung:", "Description:", "Descripción:"),
    ("Mikrofon testen", "Test microphone", "Probar micrófono"),
    ("Test beenden", "Stop test", "Terminar prueba"),
    ("Eingabegerät:", "Input device:", "Dispositivo de entrada:"),
    ("Mikrofonlautstärke:", "Microphone volume:", "Volumen del micrófono:"),
    ("Verstärkung:", "Gain:", "Ganancia:"),
    ("Pegel:", "Level:", "Nivel:"),
    ("Beim Sprechen sollte der Balken meist zwischen -20 und -6 dB liegen.",
     "While talking the bar should mostly stay between -20 and -6 dB.",
     "Al hablar, la barra debería estar casi siempre entre -20 y -6 dB."),
    ("Ausgabegerät:", "Output device:", "Dispositivo de salida:"),
    ("Lautstärke:", "Volume:", "Volumen:"),
    ("Standard (Systemeinstellung)", "Default (system setting)", "Predeterminado (ajuste del sistema)"),
    ("Feld anklicken und dann die gewünschte Taste drücken (Esc = abbrechen).",
     "Click the field, then press the key you want (Esc = cancel).",
     "Haz clic en el campo y pulsa la tecla deseada (Esc = cancelar)."),
    ("Jetzt die gewünschte Taste drücken …", "Now press the key you want …", "Pulsa ahora la tecla deseada …"),
    ("Taste:", "Key:", "Tecla:"),
    ("Verhalten:", "Mode:", "Modo:"),
    ("Gedrückt halten", "Hold down", "Mantener pulsada"),
    ("Einrasten (drücken = an, nochmal = aus)", "Latch (press = on, press again = off)",
     "Enclavar (pulsar = activar, otra vez = desactivar)"),
    ("Leertaste", "Space", "Espacio"),
    ("Umschalt", "Shift", "Mayús"),
    ("Beim Programmstart automatisch verbinden", "Connect automatically when the program starts",
     "Conectar automáticamente al iniciar el programa"),
    ("Nach Verbindungsabbruch automatisch neu verbinden", "Reconnect automatically after a dropped connection",
     "Reconectar automáticamente tras perder la conexión"),
    ("Farbmodus:", "Colour scheme:", "Esquema de color:"),
    ("Schriftgröße:", "Font size:", "Tamaño de letra:"),
    ("Verbindung:", "Connection:", "Conexión:"),
    ("Sprache:", "Language:", "Idioma:"),
    ("Wird nach einem Neustart des Programms wirksam.", "Takes effect after restarting the program.",
     "Se aplica al reiniciar el programa."),
    ("Ordner wählen …", "Choose folder …", "Elegir carpeta …"),
    ("Ordner mit Tönen wählen", "Choose folder with sounds", "Elegir carpeta con sonidos"),
    ("Ton wählen", "Choose sound", "Elegir sonido"),
    ("WAV-Dateien (*.wav)", "WAV files (*.wav)", "Archivos WAV (*.wav)"),
    ("Speicherort:", "Location:", "Ubicación:"),
    ("<b>Aktiv / Ereignis</b>", "<b>Active / event</b>", "<b>Activo / evento</b>"),
    ("<b>Datei</b> (leer = eingebauter Ton)", "<b>File</b> (empty = built-in sound)",
     "<b>Archivo</b> (vacío = sonido incorporado)"),
    ("Probehören", "Preview", "Escuchar"),
    ("Lautstärke der Töne:", "Volume of sounds:", "Volumen de los sonidos:"),
    ("Stundenansage zur vollen Stunde (nur bei mir, wird nicht gesendet)",
     "Announce the time every full hour (only here, not transmitted)",
     "Señal horaria a cada hora en punto (solo aquí, no se transmite)"),
    ("Ansage der aktuellen Stunde probehören", "Preview the announcement for the current hour",
     "Escuchar la señal de la hora actual"),
    ("Quittungston (Sendeerlaubnis)", "Acknowledge tone (permission to send)", "Tono de confirmación (permiso para transmitir)"),
    ("Roger-Piep (Ende Empfang)", "Roger beep (end of reception)", "Pitido roger (fin de recepción)"),
    ("Sendeerlaubnis abgelehnt", "Permission to send refused", "Permiso para transmitir denegado"),
    ("Fehler / Anmeldung abgelehnt", "Error / login rejected", "Error / inicio de sesión rechazado"),
    ("Neue Chatnachricht", "New chat message", "Nuevo mensaje de chat"),
    ("Update installieren …", "Install update …", "Instalar actualización …"),
    ("Nach neuer Version suchen …", "Check for new version …", "Buscar versión nueva …"),
    ("Beim Start nach neuer Version suchen (fragt GitHub)", "Check for a new version at startup (asks GitHub)",
     "Buscar versión nueva al iniciar (consulta GitHub)"),
    ("Updates:", "Updates:", "Actualizaciones:"),
    ("Zur Download-Seite", "Open download page", "Ir a la página de descarga"),
    ("Installieren", "Install", "Instalar"),
    ("Schließen", "Close", "Cerrar"),
    ("„Installieren“ lädt die neue Version, prüft sie und installiert sie.",
     "“Install” downloads the new version, verifies it and installs it.",
     "«Instalar» descarga la versión nueva, la comprueba y la instala."),
    ("Jetzt neu starten", "Restart now", "Reiniciar ahora"),
    ("Update installiert. Jetzt neu starten?", "Update installed. Restart now?", "Actualización instalada. ¿Reiniciar ahora?"),
    ("Bitte das Programm beenden und FRN-Client aus dem geöffneten Fenster in „Programme“ ziehen (vorhandenes ersetzen).",
     "Please quit the program and drag FRN-Client from the opened window into “Applications” (replace the existing one).",
     "Cierra el programa y arrastra FRN-Client desde la ventana abierta a «Aplicaciones» (reemplaza el existente)."),
    ("Später", "Later", "Más tarde"),
    ("Die neue .deb-Datei herunterladen und über Client › „Update installieren …“ einspielen.",
     "Download the new .deb file and install it via Client › “Install update …”.",
     "Descarga el nuevo archivo .deb e instálalo con Cliente › «Instalar actualización …»."),
    ("Neue Version wählen (frn-client_….deb)", "Choose new version (frn-client_….deb)", "Elegir versión nueva (frn-client_….deb)"),
    ("Debian-Paket (frn-client_*.deb *.deb)", "Debian package (frn-client_*.deb *.deb)", "Paquete Debian (frn-client_*.deb *.deb)"),
    ("Update installiert. Bitte das Programm neu starten.", "Update installed. Please restart the program.",
     "Actualización instalada. Reinicia el programa."),
    ("Eigene Ansagen:", "Own announcements:", "Señales propias:"),
    ("leer = mitgelieferte Ansage", "empty = built-in announcement", "vacío = señal incluida"),
    ("Ordner mit eigenen Dateien stunde_00.wav … stunde_23.wav (WAV, 16 Bit). Gilt für die eingestellte Sprache.",
     "Folder with your own files stunde_00.wav … stunde_23.wav (WAV, 16 bit). Applies to the selected language.",
     "Carpeta con tus propios archivos stunde_00.wav … stunde_23.wav (WAV, 16 bits). Vale para el idioma elegido."),
    ("Ordner mit eigenen Ansagen wählen", "Choose folder with own announcements", "Elegir carpeta con señales propias"),
    ("Verbunden", "Connected", "Conectado"),
    (" · nur hören", " · listen only", " · solo escuchar"),
    ("nur 16-Bit-WAV wird unterstuetzt", "only 16-bit WAV is supported", "solo se admite WAV de 16 bits"),
    ("Keine vollstaendige Zeile vom Server.", "Incomplete line from the server.", "Línea incompleta del servidor."),
    ("Getrennt", "Disconnected", "Desconectado"),
    ("eigener", "own", "propio"),
    ("Sendezeit fast vorbei (noch 10 s)", "Transmit time almost over (10 s left)",
     "Tiempo de transmisión casi agotado (quedan 10 s)"),
    ("Konto", "Account", "Cuenta"),
    ("Neues Konto", "New account", "Cuenta nueva"),
    ("Name für das Konto (z.B. EU oder RU):", "Name for the account (e.g. EU or RU):",
     "Nombre de la cuenta (p. ej. EU o RU):"),
    ("Konto umbenennen", "Rename account", "Renombrar cuenta"),
    ("Neuer Name für das Konto:", "New name for the account:", "Nombre nuevo para la cuenta:"),
    ("Das letzte Konto kann nicht gelöscht werden.", "The last account cannot be deleted.",
     "No se puede borrar la última cuenta."),
    ("Gewählten eigenen Eintrag löschen", "Delete the selected own entry", "Borrar la entrada propia elegida"),
    ("Kurz drücken = verbinden.  10 Sekunden gedrückt halten = aktuellen Server und Raum speichern.  Hier kannst du sie auch von Hand ändern.",
     "Short press = connect.  Hold for 10 seconds = save current server and room.  You can also edit them here.",
     "Pulsación corta = conectar.  Mantener 10 segundos = guardar servidor y sala actuales.  Aquí también puedes cambiarlos a mano."),
    ("Nr.", "No.", "N.º"),
    ("Beschriftung", "Label", "Etiqueta"),
    ("Server (Adresse:Port)", "Server (address:port)", "Servidor (dirección:puerto)"),
    ("Server:Port", "Server:port", "Servidor:puerto"),
    ("Leeren", "Clear", "Vaciar"),
    # --- Meldungen aus Protokoll und Systemmanager
    ("Verbindung beendet.", "Connection closed.", "Conexión cerrada."),
    ("Passwort oder E-Mail falsch.", "Wrong password or e-mail.", "Contraseña o correo incorrectos."),
    ("Dieses Konto ist auf dem Server gesperrt.", "This account is blocked on the server.",
     "Esta cuenta está bloqueada en el servidor."),
    ("Der Server hat die Anmeldung abgelehnt.", "The server rejected the login.", "El servidor rechazó el inicio de sesión."),
    ("Der Server hat die Verbindung beendet.", "The server closed the connection.", "El servidor cerró la conexión."),
    ("Keine Antwort vom Server.", "No answer from the server.", "Sin respuesta del servidor."),
    ("Erledigt. Der Systemmanager schickt das Passwort an deine E-Mail-Adresse.",
     "Done. The system manager sends the password to your e-mail address.",
     "Hecho. El gestor del sistema envía la contraseña a tu correo."),
    ("Diesen Namen (Rufzeichen, Name) gibt es dort schon. Für ein bestehendes Konto bitte das Passwort aus der alten Mail nehmen oder den Betreiber des Systemmanagers fragen.",
     "This name (callsign, name) already exists there. For an existing account please use the password from the old e-mail or ask the system manager's operator.",
     "Este nombre (indicativo, nombre) ya existe allí. Para una cuenta existente usa la contraseña del correo antiguo o pregunta al operador del gestor del sistema."),
    ("Rufzeichen und Name bitte beide ausfüllen", "Please fill in both callsign and name",
     "Rellena indicativo y nombre"),
    ("E-Mail-Adresse fehlt oder ist ungültig", "E-mail address missing or invalid", "Falta el correo o no es válido"),
    ("Stadt und Stadtteil (oder Locator) bitte beide ausfüllen", "Please fill in both city and district (or locator)",
     "Rellena ciudad y barrio (o locator)"),
    ("Systemmanager hat die Verbindung beendet", "The system manager closed the connection",
     "El gestor del sistema cerró la conexión"),
    # Farbmodi (intern bleibt der deutsche Name)
    ("Türkisblau", "Turquoise blue", "Azul turquesa"),
    ("Mitternachtsblau", "Midnight blue", "Azul medianoche"),
    ("Petrol", "Petrol", "Petróleo"),
    ("Aubergine", "Aubergine", "Berenjena"),
    ("Waldgrün", "Forest green", "Verde bosque"),
    ("Kupfer", "Copper", "Cobre"),
    ("Schiefer (mittel)", "Slate (medium)", "Pizarra (medio)"),
    ("Taubenblau (hell)", "Dove blue (light)", "Azul paloma (claro)"),
    ("Sand (hell)", "Sand (light)", "Arena (claro)"),
    ("Mint (hell)", "Mint (light)", "Menta (claro)"),
    ("Hell", "Light", "Claro"),
]

# Zusammengesetzte Texte: {} steht fuer einen eingesetzten Teil.
_MUSTER = [
    ("Sprechtaste im Hintergrund nicht verfügbar: {}", "PTT key in the background not available: {0}", "Tecla PTT en segundo plano no disponible: {0}"),
    ("Sprechtaster an {} bereit ({})", "PTT button on {0} ready ({1})", "Pulsador PTT en {0} listo ({1})"),
    ("Sprechtaster an {} nicht verfügbar: {}", "PTT button on {0} not available: {1}", "Pulsador PTT en {0} no disponible: {1}"),
    ("Bereit  ·  zuletzt: {}", "Ready  ·  last: {0}", "Listo  ·  último: {0}"),
    ("Zuletzt: {}", "Last: {0}", "Último: {0}"),
    ("Anmeldung abgelehnt, versuche Raum {} …", "Login rejected, trying room {0} …", "Acceso rechazado, probando la sala {0} …"),
    ("Anmeldung abgelehnt: {} Du bist jetzt im Raum {}. Bitte die Zugangsdaten in den Einstellungen prüfen.",
     "Login rejected: {0} You are now in room {1}. Please check your login details in the settings.",
     "Acceso rechazado: {0} Ahora estás en la sala {1}. Revisa tus datos de acceso en los ajustes."),
    ("Neue Version {} ist verfügbar (installiert: {}).", "New version {0} is available (installed: {1}).",
     "Hay una versión nueva {0} (instalada: {1})."),
    ("{} wird geladen …", "Downloading {0} …", "Descargando {0} …"),
    ("Update konnte nicht geladen werden: {}", "Update could not be downloaded: {0}", "No se pudo descargar la actualización: {0}"),
    ("Update konnte nicht gestartet werden: {}", "Update could not be started: {0}", "No se pudo iniciar la actualización: {0}"),
    ("Du hast die neueste Version ({}).", "You have the latest version ({0}).", "Tienes la versión más reciente ({0})."),
    ("Keine Verbindung zu GitHub:\n{}", "No connection to GitHub:\n{0}", "Sin conexión con GitHub:\n{0}"),
    ("Update wird installiert: {}", "Installing update: {0}", "Instalando actualización: {0}"),
    ("Update nicht installiert:\n{}", "Update not installed:\n{0}", "Actualización no instalada:\n{0}"),
    ("Mikrofon geht nicht:\n{}", "Microphone not working:\n{0}", "El micrófono no funciona:\n{0}"),
    ("Ein Konto „{}“ gibt es schon.", "An account “{0}” already exists.", "Ya existe una cuenta «{0}»."),
    ("Konto „{}“ löschen?", "Delete account “{0}”?", "¿Borrar la cuenta «{0}»?"),
    ("Deine Angaben werden an {} geschickt:\n\n{}\n{}\n{}, {}\n\nDas Passwort kommt dann per E-Mail. Weiter?",
     "Your details will be sent to {0}:\n\n{1}\n{2}\n{3}, {4}\n\nThe password then arrives by e-mail. Continue?",
     "Tus datos se enviarán a {0}:\n\n{1}\n{2}\n{3}, {4}\n\nLa contraseña llegará por correo. ¿Continuar?"),
    ("Der Systemmanager ist nicht erreichbar: {}", "The system manager cannot be reached: {0}",
     "No se puede contactar con el gestor del sistema: {0}"),
    ("Bitte erst ergänzen:\n\n• {}", "Please complete first:\n\n• {0}", "Completa primero:\n\n• {0}"),
    ("Antwort des Systemmanagers: {}", "Answer from the system manager: {0}", "Respuesta del gestor del sistema: {0}"),
    ("{}   (zum Ändern klicken)", "{0}   (click to change)", "{0}   (clic para cambiar)"),
    ("Taste {}", "Key {0}", "Tecla {0}"),
    ("nicht verfügbar ({})", "not available ({0})", "no disponible ({0})"),
    ("{}  ({} Server, {} TN)", "{0}  ({1} servers, {2} users)", "{0}  ({1} servidores, {2} usuarios)"),
    ("{}  – nicht erreichbar, neuer Versuch gleich", "{0}  – not reachable, retrying shortly",
     "{0}  – no accesible, se reintentará enseguida"),
    ("{}  – Serverliste wird geladen …", "{0}  – loading server list …", "{0}  – cargando lista de servidores …"),
    ("Ton nicht verfügbar: {}", "Sound not available: {0}", "Sonido no disponible: {0}"),
    ("Verbinde mit {}:{}, Raum {} …", "Connecting to {0}:{1}, room {2} …", "Conectando con {0}:{1}, sala {2} …"),
    ("Anmeldung nicht möglich:\n{}", "Login not possible:\n{0}", "No es posible iniciar sesión:\n{0}"),
    ("Keine Verbindung zu {}:{}:\n{}", "No connection to {0}:{1}:\n{2}", "Sin conexión con {0}:{1}:\n{2}"),
    ("Verbunden mit {}:{}, Raum {}", "Connected to {0}:{1}, room {2}", "Conectado con {0}:{1}, sala {2}"),
    ("Verbunden, Raum {}, {} Teilnehmer", "Connected, room {0}, {1} users", "Conectado, sala {0}, {1} usuarios"),
    ("Verbunden, Raum {}", "Connected, room {0}", "Conectado, sala {0}"),
    ("Deine Rechte hier: {} (Rechtsklick auf Teilnehmer für Verwaltung)",
     "Your rights here: {0} (right-click a user to manage)",
     "Tus derechos aquí: {0} (clic derecho en un usuario para gestionar)"),
    ("verbunden {} mit {}:{}/{}", "connected {0} to {1}:{2}/{3}", "conectado {0} con {1}:{2}/{3}"),
    ("getrennt von {}", "disconnected from {0}", "desconectado de {0}"),
    ("Serverliste vom {}. Doppelklick auf einen Raum wechselt dorthin.",
     "Server list from {0}. Double-click a room to go there.",
     "Lista de servidores de {0}. Doble clic en una sala para entrar."),
    ("Serverliste nicht abrufbar: {}", "Server list not available: {0}", "Lista de servidores no disponible: {0}"),
    ("Verbindung getrennt: {}", "Disconnected: {0}", "Desconectado: {0}"),
    ("du sendest  ·  noch {}", "you are transmitting  ·  {0} left", "estás transmitiendo  ·  quedan {0}"),
    ("Mikro war beim Senden zu laut ({} Spitzen begrenzt). Mikro-Verstärkung etwas zurücknehmen.",
     "Mic was too loud while transmitting ({0} peaks limited). Reduce the mic gain a little.",
     "El micro estaba demasiado alto al transmitir ({0} picos limitados). Baja un poco la ganancia del micro."),
    ("Stundenansage {} Uhr", "Time announcement {0}:00", "Señal horaria {0}:00"),
    ("Speicher {}: {}, Raum {}\nKurz drücken = verbinden, {} s halten = neu speichern",
     "Memory {0}: {1}, room {2}\nShort press = connect, hold {3} s = save again",
     "Memoria {0}: {1}, sala {2}\nPulsación corta = conectar, mantener {3} s = guardar de nuevo"),
    ("Leer. {} Sekunden gedrückt halten = aktuellen Server und Raum hier speichern",
     "Empty. Hold for {0} seconds = save current server and room here",
     "Vacía. Mantener {0} segundos = guardar aquí servidor y sala actuales"),
    ("Speichern in {} s …", "Saving in {0} s …", "Guardando en {0} s …"),
    ("Speicher {}: {}, Raum {} gespeichert.", "Memory {0}: {1}, room {2} saved.", "Memoria {0}: {1}, sala {2} guardada."),
    ("Speicher {} ist leer. {} Sekunden gedrückt halten, um den aktuellen Server und Raum zu speichern.",
     "Memory {0} is empty. Hold for {1} seconds to save the current server and room.",
     "La memoria {0} está vacía. Mantén {1} segundos para guardar el servidor y la sala actuales."),
    ("Speicher {}", "Memory {0}", "Memoria {0}"),
    ("SENDEN  {}", "TX  {0}", "TX  {0}"),
    ("Ton von [{}]: {} Lücken (Internet), {} Aussetzer der Tonausgabe (Rechner)",
     "Audio from [{0}]: {1} gaps (internet), {2} playback dropouts (computer)",
     "Audio de [{0}]: {1} huecos (internet), {2} cortes de reproducción (ordenador)"),
    ("Teilnehmer [{}] hat sich verbunden.", "User [{0}] connected.", "El usuario [{0}] se ha conectado."),
    ("Teilnehmer [{}] hat sich getrennt.", "User [{0}] disconnected.", "El usuario [{0}] se ha desconectado."),
    ("[{}] wurde {}", "[{0}] was {1}", "[{0}] fue {1}"),
    ("[{}] Status jetzt {}", "[{0}] status now {1}", "[{0}] estado ahora {1}"),
    ("[{}] darf {} sprechen", "[{0}] may {1} talk", "[{0}] {1} puede hablar"),
    ("[{}] darf {}", "[{0}]: {1}", "[{0}]: {1}"),
    ("[{}] hat [{}] {}", "[{0}] has {2} [{1}]", "[{0}] ha {2} a [{1}]"),
    ("[{}] zur Zugriffsliste hinzugefügt", "[{0}] added to the access list", "[{0}] añadido a la lista de acceso"),
    ("[{}] aus der Zugriffsliste entfernt", "[{0}] removed from the access list", "[{0}] quitado de la lista de acceso"),
    ("{} aus der Zugriffsliste entfernen?", "Remove {0} from the access list?", "¿Quitar {0} de la lista de acceso?"),
    ("{} aktualisiert", "{0} updated", "{0} actualizada"),
    ("[{}] {}", "[{0}] {1}", "[{0}] {1}"),
    ("Befehl nicht gesendet: {}", "Command not sent: {0}", "Orden no enviada: {0}"),
    ("Info – {}", "Info – {0}", "Info – {0}"),
    ("Info-Nachricht gesetzt: {}", "Info message set: {0}", "Mensaje de info establecido: {0}"),
    ("Info vom Raum: {}", "Room info: {0}", "Info de la sala: {0}"),
    ("{} {}.\nKommentar (freiwillig, z.B. Grund):", "{1} {0}.\nComment (optional, e.g. reason):",
     "{1} a {0}.\nComentario (opcional, p. ej. motivo):"),
    ("{} {} (Befehl gesendet)", "{0} {1} (command sent)", "{0} {1} (orden enviada)"),
    ("privat an {}", "private to {0}", "privado a {0}"),
    ("Private Nachricht an {}", "Private message to {0}", "Mensaje privado a {0}"),
    ("Konto gewechselt: {} ({})", "Account switched: {0} ({1})", "Cuenta cambiada: {0} ({1})"),
    ("Teilnehmer {}", "Users {0}", "Usuarios {0}"),
    ("Zugriffsliste ({})", "Access list ({0})", "Lista de acceso ({0})"),
    ("Senden abgebrochen: {}", "Transmission aborted: {0}", "Transmisión cancelada: {0}"),
    ("Keine Verbindung zu {}", "No connection to {0}", "Sin conexión con {0}"),
    ("Antwort: {}", "Answer: {0}", "Respuesta: {0}"),
    ("<b>FRN-Client DL9LA</b><br>Version {}<br><br>Inoffizieller Client für das Free Radio Network (nur PC-Betrieb).<br>Freie Software unter der GNU GPL v3 oder neuer, ohne jede Gewährleistung.<br>Mitgelieferte Bausteine und ihre Lizenzen: Datei DRITTANBIETER.md und Ordner LIZENZEN im Programmordner.<br><br>Tonausgabe über: {}<br>Einstellungen und Mitschnitt:<br><small>{}</small>",
     "<b>FRN-Client DL9LA</b><br>Version {0}<br><br>Unofficial client for the Free Radio Network (PC mode only).<br>Free software under the GNU GPL v3 or later, without any warranty.<br>Included components and their licences: file DRITTANBIETER.md and folder LIZENZEN in the program folder.<br><br>Audio via: {1}<br>Settings and log:<br><small>{2}</small>",
     "<b>FRN-Client DL9LA</b><br>Versión {0}<br><br>Cliente no oficial para Free Radio Network (solo modo PC).<br>Software libre bajo la GNU GPL v3 o posterior, sin ninguna garantía.<br>Componentes incluidos y sus licencias: archivo DRITTANBIETER.md y carpeta LIZENZEN en la carpeta del programa.<br><br>Audio mediante: {1}<br>Ajustes y registro:<br><small>{2}</small>"),
    ("{} ({})", "{0} ({1})", "{0} ({1})"),
]

_SPALTE = {"de": 0, "en": 1, "es": 2}
_tabelle = {}
_muster = []


def _laden(sprache):
    global _tabelle, _muster
    s = _SPALTE.get(sprache, 0)
    _tabelle = {z[0]: z[s] for z in _WOERTER}
    _muster = []
    for de, *ueb in _MUSTER:
        teile = de.split("{}")
        rx = "^" + "(.*?)".join(re.escape(t) for t in teile) + "$"
        _muster.append((re.compile(rx, re.S), ueb[s - 1]))


_ROH = 0      # > 0: gerade nichts uebersetzen (Text steht schon in der richtigen Sprache)


class roh:
    """with sprachen.roh(): ...  -> Texte darin werden nicht uebersetzt."""
    def __enter__(self):
        global _ROH
        _ROH += 1

    def __exit__(self, *a):
        global _ROH
        _ROH -= 1


def T(text):
    """Text in die eingestellte Sprache uebersetzen (unbekannter Text bleibt)."""
    if SPRACHE == "de" or _ROH or not isinstance(text, str) or not text:
        return text
    t = _tabelle.get(text)
    if t is not None:
        return t
    for rx, ziel in _muster:
        m = rx.match(text)
        if m:
            return ziel.format(*(_tabelle.get(g, g) for g in m.groups()))
    return text


def _wort(text):
    """Nur feste Woerter (fuer Auswahllisten, deren Text das Programm wieder liest)."""
    if SPRACHE == "de" or _ROH or not isinstance(text, str):
        return text
    return _tabelle.get(text, text)


def _haken(klasse, name, wo, nur_woerter=False):
    """Methode so umhaengen, dass die Text-Argumente an den Stellen 'wo' uebersetzt werden."""
    alt = getattr(klasse, name, None)
    f = _wort if nur_woerter else T
    if alt is None:
        return

    def neu(*a, **k):
        a = list(a)
        for i in wo:
            if i < len(a):
                if isinstance(a[i], str):
                    a[i] = f(a[i])
                elif isinstance(a[i], (list, tuple)) and a[i] and all(isinstance(x, str) for x in a[i]):
                    a[i] = [f(x) for x in a[i]]
        for key in ("text", "title", "label"):
            if isinstance(k.get(key), str) and key != "text":
                k[key] = T(k[key])
        return alt(*a, **k)

    if isinstance(klasse.__dict__.get(name), staticmethod):
        setattr(klasse, name, staticmethod(neu))
    else:
        setattr(klasse, name, neu)


def installieren(sprache):
    """Sprache setzen und, falls nicht Deutsch, die Oberflaechen-Haken einhaengen."""
    global SPRACHE
    SPRACHE = sprache if sprache in _SPALTE else "de"
    _laden(SPRACHE)
    if SPRACHE == "de":
        return
    from PySide6 import QtWidgets as W, QtGui as G
    # Konstruktoren: erstes Text-Argument (Index 1, da 0 = self)
    for kl in (W.QLabel, W.QPushButton, W.QCheckBox, W.QRadioButton, W.QGroupBox, W.QMenu, G.QAction):
        _haken(kl, "__init__", (1,))
    _haken(W.QTreeWidgetItem, "__init__", (1, 2))
    # Methoden mit Text an Stelle 1
    for kl, namen in ((W.QLabel, ("setText",)), (W.QAbstractButton, ("setText",)), (G.QAction, ("setText", "setToolTip")),
                      (W.QGroupBox, ("setTitle",)), (W.QWidget, ("setToolTip", "setWindowTitle")),
                      (W.QLineEdit, ("setPlaceholderText",)), (W.QStatusBar, ("showMessage",)),
                      (W.QMenuBar, ("addMenu",)), (W.QMenu, ("addMenu", "addAction", "setTitle")),
                      (W.QProgressBar, ("setFormat",)), (W.QTreeWidget, ("setHeaderLabels",)),
                      (W.QTableWidget, ("setHorizontalHeaderLabels",)), (W.QMessageBox, ("setText",)),
                      (W.QFormLayout, ("addRow",))):
        for n in namen:
            _haken(kl, n, (1,))
    _haken(W.QTreeWidgetItem, "setText", (2,))
    _haken(W.QTreeWidgetItem, "setToolTip", (2,))
    _haken(W.QTabWidget, "addTab", (2,))
    _haken(W.QTabWidget, "setTabText", (2,))
    _haken(W.QTabWidget, "setTabToolTip", (2,))
    _haken(W.QMessageBox, "__init__", (2, 3))
    for n in ("question", "information", "warning", "critical"):
        _haken(W.QMessageBox, n, (1, 2))
    _haken(W.QInputDialog, "getText", (1, 2))
    _haken(W.QFileDialog, "getOpenFileName", (1, 3))
    _haken(W.QFileDialog, "getExistingDirectory", (1,))
    # Auswahllisten nur fuer bekannte, feste Eintraege (Rest wie Geraete, Raeume bleibt)
    _haken(W.QComboBox, "addItem", (1,), nur_woerter=True)
    _haken(W.QComboBox, "addItems", (1,), nur_woerter=True)
