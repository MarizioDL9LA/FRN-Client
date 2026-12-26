# -*- coding: utf-8 -*-
# FRN-Client – Einstellungsseite „Gateway“
# Copyright (C) 2026 Marizio, DL9LA – GPL-3.0-or-later
"""Alle Einstellungen für den Gateway-Betrieb, mit Test von PTT, Testton und Rauschsperre."""
import qt_kompat  # noqa: F401
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QProgressBar, QPushButton, QSlider, QSpinBox, QTabWidget,
                               QVBoxLayout, QWidget)

import gateway
import ptt_ausgang
import sprechtaste_extern
import toene as toene_modul
from sprachen import T


class _Melder(QObject):
    signal = Signal(str, object)


class GatewaySeite(QWidget):
    def __init__(self, dialog, e, eingaenge, ausgaenge):
        super().__init__()
        self.dialog = dialog
        self.e = dict(gateway.STANDARD, **e)
        self.felder = {}                 # Schlüssel -> Funktion, die den Wert als Text liefert
        self.test = None
        self._melder = _Melder()
        self._melder.signal.connect(self._test_ereignis)
        haupt = QVBoxLayout(self)
        self.an = QCheckBox("Gateway-Betrieb einschalten (Funkgerät mit dem FRN-Raum verbinden)")
        self.an.setChecked(self.e["gateway"] == "1")
        haupt.addWidget(self.an)
        self.reiter = QTabWidget()
        haupt.addWidget(self.reiter, 1)
        self._seite_ton(eingaenge, ausgaenge)
        self._seite_ptt()
        self._seite_cos()
        self._seite_zeiten()
        self._seite_toene()
        self._seite_fern()
        self._testleiste(haupt)
        self.an.toggled.connect(self.reiter.setEnabled)
        self.an.toggled.connect(self.testfeld.setEnabled)
        self.reiter.setEnabled(self.an.isChecked())
        self.testfeld.setEnabled(self.an.isChecked())

    # ------------------------------------------------ Bausteine
    def _form(self, titel):
        s = QWidget()
        f = QFormLayout(s)
        self.reiter.addTab(s, titel)
        return f

    def _wahl(self, k, liste, zusatz=""):
        """Auswahlliste [(Wert, Anzeige)]; ein gespeicherter, gerade fehlender Wert bleibt erhalten."""
        c = QComboBox()
        for wert, text in liste:
            c.addItem(text, wert)
        alt = self.e.get(k, "")
        if c.findData(alt) < 0 and alt:
            c.addItem(alt, alt)
        c.setCurrentIndex(max(0, c.findData(alt)))
        c.setMinimumContentsLength(24)
        c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.felder[k] = lambda: c.currentData() or ""
        return c

    def _zahl(self, k, von, bis, einheit, schritt=50):
        s = QSpinBox()
        s.setRange(von, bis)
        s.setSingleStep(schritt)
        s.setSuffix(" " + einheit)
        s.setValue(int(gateway.zahl(self.e, k)))
        self.felder[k] = lambda: str(s.value())
        return s

    def _haken(self, k, text):
        c = QCheckBox(text)
        c.setChecked(gateway.an(self.e, k))
        self.felder[k] = lambda: "1" if c.isChecked() else "0"
        return c

    def _text(self, k, platzhalter="", laenge=60):
        t = QLineEdit(self.e.get(k, ""))
        t.setPlaceholderText(platzhalter)
        t.setMaxLength(laenge)
        self.felder[k] = lambda: t.text().strip()
        return t

    def _regler(self, k, bis=400):
        r = QSlider(Qt.Horizontal)
        r.setRange(5, bis)
        r.setValue(int(gateway.zahl(self.e, k) * 100))
        text = QLabel(f"{r.value()} %")
        text.setMinimumWidth(50)
        r.valueChanged.connect(lambda v: text.setText(f"{v} %"))
        z = QHBoxLayout()
        z.addWidget(r, 1)
        z.addWidget(text)
        self.felder[k] = lambda: f"{r.value() / 100:g}"
        return z, r

    @staticmethod
    def _hinweis(text):
        h = QLabel(text)
        h.setWordWrap(True)
        return h

    @staticmethod
    def _zeigen(form, feld, an):
        feld.setVisible(an)
        b = form.labelForField(feld)
        if b is not None:
            b.setVisible(an)

    def _ports(self):
        return [("", "– bitte wählen –")] + sprechtaste_extern.serielle_ports()

    def _hids(self, art):
        return [("", "Automatisch (erstes gefundenes)")] + ptt_ausgang.hid_geraete(art)

    # ------------------------------------------------ Seiten
    def _seite_ton(self, eingaenge, ausgaenge):
        f = self._form("Soundkarte")
        std = [("", T("Standard (Systemeinstellung)"))]
        f.addRow("Frequenz/Kanal:", self._text("gw_band", "z.B. 446.03125FM CTC88.5", 30))
        f.addRow("", self._hinweis("So sehen die anderen das Gateway in der Teilnehmerliste."))
        f.addRow("Eingang vom Funkgerät:", self._wahl("gw_eingabe", std + [(g, g) for g in eingaenge]))
        z, self.r_ein = self._regler("gw_ein_pegel", 1000)
        f.addRow("Pegel vom Funk:", z)
        self.w_aus = self._wahl("gw_ausgabe", std + [(g, g) for g in ausgaenge])
        f.addRow("Ausgang zum Funkgerät:", self.w_aus)
        z, self.r_aus = self._regler("gw_aus_pegel")
        f.addRow("Pegel zum Funk:", z)
        f.addRow("", self._haken("gw_hochpass", "Hochpass 300 Hz (entfernt CTCSS-Ton und Brummen)"))
        f.addRow("", self._haken("gw_agc_ein", "Lautstärke-Automatik vom Funk zum Netz"))
        f.addRow("", self._haken("gw_agc_aus", "Lautstärke-Automatik vom Netz zum Funk"))
        f.addRow("", self._haken("gw_mithoeren", "Raum am PC mithören"))
        self.h_karte = self._hinweis("Tipp: Für das Funkgerät eine eigene Soundkarte nehmen. Ist der Ausgang "
                                     "derselbe wie beim PC, bleiben alle PC-Töne aus, sonst gingen sie auf Funk.")
        f.addRow("", self.h_karte)

    def _seite_ptt(self):
        f = self._form("Sendetaste (PTT)")
        self.ptt_art = self._wahl("gw_ptt", ptt_ausgang.PTT_ARTEN)
        f.addRow("Funkgerät tasten über:", self.ptt_art)
        port = self._wahl("gw_ptt_port", self._ports())
        leitung = self._wahl("gw_ptt_leitung", ptt_ausgang.SERIELL_PTT)
        hid = self._wahl("gw_ptt_hid", self._hids("cm108") + self._hids("hidrelais")[1:])
        gpio = self._wahl("gw_ptt_gpio", [("3", "GPIO 3 (üblich)"), ("1", "GPIO 1"), ("2", "GPIO 2"), ("4", "GPIO 4")])
        kanal = self._zahl("gw_ptt_kanal", 1, 16, "", 1)
        cat = self._wahl("gw_cat", ptt_ausgang.CAT_VORLAGEN)
        self.e.setdefault("gw_cat_baud", "9600")
        baud = self._wahl("gw_cat_baud", [(b, b) for b in ptt_ausgang.BAUDRATEN])
        civ = self._text("gw_civ", "94", 4)
        cat_an = self._text("gw_cat_an", "TX;  oder  hex:FE FE 94 E0 1C 00 01 FD", 100)
        cat_aus = self._text("gw_cat_aus", "RX;  oder  hex:FE FE 94 E0 1C 00 00 FD", 100)
        rig = self._text("gw_rigctld", "127.0.0.1:4532")
        chip = self._text("gw_gpiochip", "/dev/gpiochip0")
        self.e.setdefault("gw_ptt_gpionr", "17")
        gnr = self._zahl("gw_ptt_gpionr", 0, 511, "", 1)
        um = self._haken("gw_ptt_umgekehrt", "Umgekehrt (aus = Leitung an)")
        frei = self._wahl("gw_frei", ptt_ausgang.FREIE_LEITUNG)
        pilot = self._haken("gw_pilot_links", "Kanäle vertauscht (Pilotton links, Ton rechts)")
        zeilen = [("Schnittstelle:", port, ("seriell", "relais", "cat")), ("Leitung:", leitung, ("seriell",)),
                  ("Andere Leitung (RTS/DTR):", frei, ("seriell",)), ("", pilot, ("pilotton",)),
                  ("USB-Gerät:", hid, ("cm108", "hidrelais")), ("Anschluss:", gpio, ("cm108",)),
                  ("Relais Nr.:", kanal, ("relais", "hidrelais")), ("Funkgerät:", cat, ("cat",)),
                  ("Baudrate:", baud, ("cat",)), ("CI-V-Adresse (hex):", civ, ("cat:icom",)),
                  ("Befehl Ein:", cat_an, ("cat:eigen",)), ("Befehl Aus:", cat_aus, ("cat:eigen",)),
                  ("Adresse:", rig, ("rigctld",)), ("GPIO-Chip:", chip, ("gpio",)), ("GPIO-Nummer:", gnr, ("gpio",)),
                  ("", um, ("seriell", "cm108", "relais", "hidrelais", "gpio"))]
        for name, feld, _ in zeilen:
            f.addRow(name, feld)
        texte = {
            "keine": "Der Client schaltet nichts. Das Funkgerät muss mit seiner eigenen VOX senden. "
                     "Dann den Vorlauf unter „Zeiten“ etwas länger einstellen.",
            "seriell": "Für RS232, USB-Seriell (FTDI, Prolific, CH340, CP210x) und Schnittstellenkarten. "
                       "Beim Einstecken oder Starten des Rechners kann die Leitung kurz schalten.",
            "pilotton": "Für Interfaces ohne serielle Schnittstelle: Beim Senden liegt auf dem rechten Kanal ein "
                        "Dauerton (2000 Hz), der die PTT schaltet. Der Ton fürs Funkgerät kommt nur links.",
            "cm108": "Für USB-Interfaces mit C-Media-Chip und das AIOC-Kabel. Üblich ist GPIO 3.",
            "relais": "Für USB-Relaiskarten, die als serielle Schnittstelle erscheinen (LCUS, CH340).",
            "hidrelais": "Für USB-Relaiskarten, die ohne Treiber laufen (USBRelay).",
            "cat": "Das Funkgerät wird über sein CAT-Kabel auf Senden geschaltet. Baudrate wie im Funkgerät einstellen.",
            "rigctld": "Für alle Funkgeräte, die Hamlib kennt. rigctld muss laufen.",
            "gpio": "Nur Linux, z. B. Raspberry Pi: Nummer des GPIO, nicht die Pin-Nummer."}
        hinweis = self._hinweis("")
        f.addRow("", hinweis)

        def zeigen(_=None):
            art = self.ptt_art.currentData()
            genau = f"{art}:{cat.currentData()}"
            for _n, feld, arten in zeilen:
                self._zeigen(f, feld, art in arten or genau in arten)
            hinweis.setText(texte.get(art, ""))
        self.ptt_art.currentIndexChanged.connect(zeigen)
        cat.currentIndexChanged.connect(zeigen)
        zeigen()

    def _seite_cos(self):
        f = self._form("Rauschsperre")
        art = self._wahl("gw_cos", ptt_ausgang.COS_ARTEN)
        f.addRow("Empfang erkennen über:", art)
        schwelle = self._zahl("gw_vox_schwelle", -60, -3, "dB", 1)
        nachlauf = self._zahl("gw_vox_nachlauf", 200, 5000, "ms", 100)
        port = self._wahl("gw_cos_port", self._ports())
        leitung = self._wahl("gw_cos_leitung", ptt_ausgang.SERIELL_COS)
        hid = self._wahl("gw_cos_hid", self._hids("cm108"))
        ein = self._wahl("gw_cos_eingang", ptt_ausgang.CM108_COS)
        self.e.setdefault("gw_cos_gpionr", "4")
        gnr = self._zahl("gw_cos_gpionr", 0, 511, "", 1)
        um = self._haken("gw_cos_umgekehrt", "Umgekehrt")
        auf = self._zahl("gw_oeffnen", 0, 2000, "ms")
        zu = self._zahl("gw_schliessen", 0, 5000, "ms")
        zeilen = [("VOX-Schwelle:", schwelle, ("vox",)), ("VOX-Nachlauf:", nachlauf, ("vox",)),
                  ("Schnittstelle:", port, ("seriell",)), ("Eingang:", leitung, ("seriell",)),
                  ("USB-Gerät:", hid, ("cm108",)), ("Eingang:", ein, ("cm108",)), ("GPIO-Nummer:", gnr, ("gpio",)),
                  ("", um, ("seriell", "cm108", "gpio")),
                  ("Öffnen nach:", auf, ("vox", "seriell", "cm108", "gpio")),
                  ("Schließen nach:", zu, ("seriell", "cm108", "gpio"))]
        for name, feld, _ in zeilen:
            f.addRow(name, feld)
        f.addRow("", self._haken("gw_kanal_frei", "Nur senden, wenn der Funkkanal frei ist"))
        f.addRow("", self._hinweis("Mit „Test starten“ unten sieht man Pegel und Rauschsperre. Die VOX-Schwelle "
                                   "so wählen, dass Sprache sicher öffnet und Ruhe nicht."))

        def zeigen(_=None):
            for _n, feld, arten in zeilen:
                self._zeigen(f, feld, art.currentData() in arten)
        art.currentIndexChanged.connect(zeigen)
        zeigen()

    def _seite_zeiten(self):
        f = self._form("Zeiten")
        f.addRow("PTT-Vorlauf vor dem Ton:", self._zahl("gw_vorlauf", 0, 3000, "ms"))
        f.addRow("PTT-Haltezeit nach dem Ton:", self._zahl("gw_haltezeit", 0, 5000, "ms"))
        f.addRow("Empfang sperren nach dem Senden:", self._zahl("gw_abfall", 0, 3000, "ms"))
        f.addRow("Pause vor der Antwort nach dem Empfang:", self._zahl("gw_pause", 0, 2000, "ms"))
        f.addRow("Empfang sperren nach dem Start:", self._zahl("gw_start_sperre", 0, 10000, "ms", 500))
        f.addRow("Funk höchstens senden:", self._zahl("gw_max_senden", 30, 600, "s", 10))
        f.addRow("", self._hinweis("Die Haltezeit überbrückt kleine Lücken und kurze Pausen zwischen zwei Durchgängen. "
                                   "„Empfang sperren“ verhindert, dass die eigene Rauschfahne das Gateway öffnet. "
                                   "Vom Funk ins Netz gilt immer die Grenze von 3 Minuten."))

    def _seite_toene(self):
        f = self._form("Töne auf Funk")
        for k, text in gateway.TOENE:
            f.addRow(self._haken("gw_ton_" + k, text))
        f.addRow(self._haken("gw_netz_beginn", "Ton in den Raum am Anfang jedes Durchgangs vom Funk"))
        f.addRow(self._haken("gw_netz_ende", "Ton in den Raum am Ende jedes Durchgangs vom Funk"))
        f.addRow(self._haken("gw_stundenansage", "Stundenansage auch auf Funk (muss unter „Töne“ eingeschaltet sein)"))
        ken = self._wahl("gw_kennung", [("aus", "Aus"), ("morse", "Rufzeichen in Morse"), ("datei", "Tondatei (WAV)"),
                                       ("ordner", "Tondateien aus einem Ordner, der Reihe nach")])
        f.addRow("Kennung senden:", ken)
        alle = self._zahl("gw_kennung_min", 1, 240, "min", 5)
        f.addRow("Alle:", alle)
        self.k_datei = self._text("gw_kennung_datei", laenge=400)
        knopf = QPushButton("Datei wählen …")
        knopf.clicked.connect(self._datei_waehlen)
        zeile = QWidget()
        z = QHBoxLayout(zeile)
        z.setContentsMargins(0, 0, 0, 0)
        z.addWidget(self.k_datei, 1)
        z.addWidget(knopf)
        f.addRow("Datei:", zeile)
        self.k_ordner = self._text("gw_kennung_ordner", laenge=400)
        knopf2 = QPushButton("Ordner wählen …")
        knopf2.clicked.connect(self._ordner_waehlen)
        zeile2 = QWidget()
        z = QHBoxLayout(zeile2)
        z.setContentsMargins(0, 0, 0, 0)
        z.addWidget(self.k_ordner, 1)
        z.addWidget(knopf2)
        f.addRow("Ordner:", zeile2)
        f.addRow("", self._hinweis("Die Tondateien und die Lautstärke kommen aus dem Reiter „Töne“."))

        def zeigen(_=None):
            self._zeigen(f, alle, ken.currentData() != "aus")
            self._zeigen(f, zeile, ken.currentData() == "datei")
            self._zeigen(f, zeile2, ken.currentData() == "ordner")
        ken.currentIndexChanged.connect(zeigen)
        zeigen()

    def _seite_fern(self):
        f = self._form("Fernbedienung")
        f.addRow("", self._haken("gw_dtmf", "Raum vom Funkgerät aus wechseln (DTMF)"))
        t = QPlainTextEdit("\n".join(z for z in self.e.get("gw_dtmf_befehle", "").split(";") if z))
        t.setPlaceholderText("*01#=World\n*02#=server.example.org:10024/Test")
        t.setMinimumHeight(110)
        self.felder["gw_dtmf_befehle"] = lambda: ";".join(
            z.strip() for z in t.toPlainText().replace(";", "\n").splitlines() if z.strip())
        f.addRow("Codes:", t)
        f.addRow("", self._hinweis("Je Zeile ein Code: Code=Raum, für einen anderen Server Code=Server:Port/Raum. "
                                   "Erlaubt sind 0 bis 9, A bis D, * und #. Gewechselt wird nach dem Loslassen der "
                                   "Sprechtaste. Jeder, der auf dem Funkkanal sendet, kann die Codes benutzen."))
        f.addRow("Antwort auf Privatnachrichten:", self._text("gw_antwort", "z.B. Hier ist ein Gateway, es liest niemand mit.", 200))
        f.addRow("", self._hinweis("Wird jedem Absender höchstens alle 10 Minuten geschickt. Leer = keine Antwort."))

    def _ordner_waehlen(self):
        pfad = QFileDialog.getExistingDirectory(self, "Ordner wählen", self.k_ordner.text())
        if pfad:
            self.k_ordner.setText(pfad)

    def _datei_waehlen(self):
        pfad, _ = QFileDialog.getOpenFileName(self, "Tondatei wählen", self.k_datei.text(), "WAV (*.wav)")
        if pfad:
            self.k_datei.setText(pfad)

    # ------------------------------------------------ Test
    def _testleiste(self, haupt):
        self.testfeld = QWidget()
        lay = QVBoxLayout(self.testfeld)
        lay.setContentsMargins(0, 0, 0, 0)
        z = QHBoxLayout()
        self.t_start = QPushButton("Test starten")
        self.t_start.setCheckable(True)
        self.t_start.toggled.connect(self._test_schalten)
        self.t_ptt = QPushButton("PTT 2 Sekunden")
        self.t_ptt.clicked.connect(lambda: self.test and self.test.spiele_pcm(bytes(2 * 2 * gateway.RATE)))
        self.t_ton = QPushButton("Testton 3 Sekunden")
        self.t_ton.clicked.connect(lambda: self.test and self.test.spiele_pcm(gateway.pruefton()))
        self.t_pegel = QProgressBar()
        self.t_pegel.setRange(-50, 0)
        self.t_pegel.setValue(-50)
        self.t_pegel.setFormat("%v dB")
        for w in (self.t_start, self.t_ptt, self.t_ton):
            z.addWidget(w)
        z.addWidget(self.t_pegel, 1)
        lay.addLayout(z)
        self.t_text = QLabel("Test ohne Verbindung zum Server, mit den Werten von hier. Achtung: Das Funkgerät sendet wirklich.")
        self.t_text.setWordWrap(True)
        lay.addWidget(self.t_text)
        haupt.addWidget(self.testfeld)
        self.t_ptt.setEnabled(False)
        self.t_ton.setEnabled(False)

    def _test_schalten(self, an):
        if not an:
            self.test_stopp()
            return
        if self.dialog.test_knopf.isChecked():         # Mikrofontest benutzt evtl. dieselbe Soundkarte
            self.dialog.test_knopf.setChecked(False)
        e = dict(self.dialog.e, **self.werte())
        e["gw_kennung"] = "aus"
        self.test = gateway.Gateway(e, self._melder.signal.emit, toene_modul.Toene(e))
        self.test.setze_status(1)                      # nur prüfen, nichts ins Netz
        self.test.start()
        self.t_start.setText("Test beenden")
        self.reiter.setEnabled(False)
        self.t_ptt.setEnabled(True)
        self.t_ton.setEnabled(True)

    def test_stopp(self):
        if self.test is None:
            return
        self.test.stopp()
        self.test = None
        self.t_start.blockSignals(True)
        self.t_start.setChecked(False)
        self.t_start.blockSignals(False)
        self.t_start.setText("Test starten")
        self.reiter.setEnabled(self.an.isChecked())
        self.t_ptt.setEnabled(False)
        self.t_ton.setEnabled(False)
        self.t_pegel.setValue(-50)
        self.t_text.setText("Test beendet.")

    def _test_ereignis(self, art, d):
        if self.test is None:
            return
        if art == "gw_pegel":
            self.t_pegel.setValue(int(max(-50, min(0, d))))
        elif art == "gw_zustand":
            cos, ptt, bereit = d
            if bereit:
                self.t_text.setText("PTT ist EIN" if ptt else "Rauschsperre OFFEN (Empfang)" if cos
                                    else "Bereit. Rauschsperre zu, PTT aus.")
        elif art == "gw_fehler":
            self.t_text.setText(d)

    def werte(self):
        w = {k: f() for k, f in self.felder.items()}
        w["gateway"] = "1" if self.an.isChecked() else "0"
        return w
