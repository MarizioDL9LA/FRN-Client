"""
Farbmodi fuer den FRN-Client: dunkle (nicht schwarz), mittlere und helle.
Jeder Modus besteht aus wenigen Grundfarben; daraus wird das Qt-Stylesheet gebaut.
"""

FARBMODI = {
    "Türkisblau": dict(
        hintergrund="#121a24", flaeche="#1a2430", feld="#202d3c", rand="#2c3b4e",
        text="#e6edf3", gedimmt="#8fa1b5", akzent="#22c3b0", akzent2="#3a9bf5", akzent_text="#ffffff",
        sprechen="#16a34a", senden="#dc2626", markierung="#1f4a55", spricht="#3a2230"),
    "Mitternachtsblau": dict(
        hintergrund="#1b2333", flaeche="#243047", feld="#2c3a55", rand="#3a4a6a",
        text="#e3e8f2", gedimmt="#8b97ad", akzent="#4f8cff", akzent_text="#ffffff",
        sprechen="#2e9e5b", senden="#d64545", markierung="#3d5a8f", spricht="#5b4a1a"),
    "Petrol": dict(
        hintergrund="#1c2a2e", flaeche="#22363b", feld="#2a4248", rand="#38555c",
        text="#e2eeee", gedimmt="#88a3a6", akzent="#22b3a6", akzent_text="#06201d",
        sprechen="#2e9e5b", senden="#d64545", markierung="#2f6b66", spricht="#5c4f1c"),
    "Aubergine": dict(
        hintergrund="#261f2e", flaeche="#30273b", feld="#3a2f48", rand="#4d3f60",
        text="#ece4f4", gedimmt="#a294b3", akzent="#b67cf0", akzent_text="#1d1029",
        sprechen="#2e9e5b", senden="#d64545", markierung="#5a3f7d", spricht="#5c4a1e"),
    "Waldgrün": dict(
        hintergrund="#1e2822", flaeche="#26332b", feld="#2e3e34", rand="#3e5245",
        text="#e4efe6", gedimmt="#8fa595", akzent="#6cc070", akzent_text="#0f2412",
        sprechen="#3a9e4f", senden="#d64545", markierung="#3f6b48", spricht="#5c4f1c"),
    "Kupfer": dict(
        hintergrund="#2a2320", flaeche="#352c28", feld="#403530", rand="#56473f",
        text="#f2e9e3", gedimmt="#b0a094", akzent="#e08a4c", akzent_text="#2a1406",
        sprechen="#2e9e5b", senden="#d64545", markierung="#7a4e2e", spricht="#5c4a1e"),
    "Schiefer (mittel)": dict(
        hintergrund="#3b4656", flaeche="#465366", feld="#526077", rand="#66758d",
        text="#f2f5fa", gedimmt="#c0c9d6", akzent="#7fb2ff", akzent_text="#10233f",
        sprechen="#2e9e5b", senden="#d64545", markierung="#5d7aa8", spricht="#7a6526"),
    "Taubenblau (hell)": dict(
        hintergrund="#d9e1ec", flaeche="#e8eef5", feld="#f6f9fc", rand="#a9b7ca",
        text="#18212e", gedimmt="#566274", akzent="#2b67c9", akzent_text="#ffffff",
        sprechen="#2e8b57", senden="#c62828", markierung="#bcd2f2", spricht="#ffe39a"),
    "Sand (hell)": dict(
        hintergrund="#ece4d6", flaeche="#f6f0e6", feld="#fffbf4", rand="#cdbfa6",
        text="#2b2419", gedimmt="#6f6453", akzent="#b8662a", akzent_text="#ffffff",
        sprechen="#2e8b57", senden="#c62828", markierung="#ecd3b4", spricht="#ffe39a"),
    "Mint (hell)": dict(
        hintergrund="#dcebe4", flaeche="#eaf5f0", feld="#f7fcfa", rand="#a8c7b9",
        text="#16261f", gedimmt="#52675d", akzent="#1f8a66", akzent_text="#ffffff",
        sprechen="#2e8b57", senden="#c62828", markierung="#bfe3d3", spricht="#ffe39a"),
    "Hell": dict(
        hintergrund="#eef1f5", flaeche="#ffffff", feld="#ffffff", rand="#c9d1dc",
        text="#1d2430", gedimmt="#66707f", akzent="#2f6fdf", akzent_text="#ffffff",
        sprechen="#2e8b57", senden="#c62828", markierung="#cfe0ff", spricht="#ffe9a8"),
}

STANDARD_MODUS = "Türkisblau"


def _rgba(hexfarbe, deckkraft):
    h = hexfarbe.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {int(deckkraft * 255)})"


def _mische(a, b, anteil):
    """Mischt zwei Hex-Farben (anteil = Anteil von b, 0..1)."""
    a, b = a.lstrip("#"), b.lstrip("#")
    w = [round(int(a[i:i + 2], 16) * (1 - anteil) + int(b[i:i + 2], 16) * anteil) for i in (0, 2, 4)]
    return "#" + "".join(f"{x:02x}" for x in w)


def ist_hell(name):
    hg = FARBMODI.get(name, FARBMODI[STANDARD_MODUS])["hintergrund"].lstrip("#")
    return sum(int(hg[i:i + 2], 16) for i in (0, 2, 4)) > 3 * 150


def farben(name):
    """Alle Farben eines Modus, ergaenzt um abgeleitete Werte."""
    f = dict(FARBMODI.get(name, FARBMODI[STANDARD_MODUS]))
    f.setdefault("akzent2", _mische(f["akzent"], "#ffffff" if not ist_hell(name) else "#000000", 0.25))
    f["karte_oben"] = _mische(f["flaeche"], "#ffffff", 0.025)
    f["eingabe"] = _mische(f["feld"], f["hintergrund"], 0.35)
    return f


def verlauf(a, b, richtung="quer"):
    x2, y2 = (1, 1) if richtung == "quer" else (0, 1)
    return f"qlineargradient(x1:0, y1:0, x2:{x2}, y2:{y2}, stop:0 {a}, stop:1 {b})"


def _pfeil(farbe, richtung="unten"):
    """Kleiner Pfeil fuer Auswahllisten als SVG-Datei (Stylesheets koennen nur Bilddateien)."""
    import os
    import tempfile
    pfad = os.path.join(tempfile.gettempdir(), f"frn-client-pfeil-{richtung}-{farbe.lstrip('#')}.svg")
    if not os.path.exists(pfad):
        try:
            weg, b, h = ("M1 1l4 4 4-4", 10, 6) if richtung == "unten" else ("M1 1l4 4-4 4", 6, 10)
            with open(pfad, "w", encoding="utf-8") as d:
                d.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{b}" height="{h}" viewBox="0 0 {b} {h}">'
                        f'<path d="{weg}" fill="none" stroke="{farbe}" stroke-width="1.6" '
                        f'stroke-linecap="round" stroke-linejoin="round"/></svg>')
        except OSError:
            return ""
    return pfad.replace("\\", "/")


def stylesheet(name, groesse=13):
    f = farben(name)
    akz = verlauf(f["akzent"], f["akzent2"])
    akz_hover = verlauf(_mische(f["akzent"], "#ffffff", 0.12), _mische(f["akzent2"], "#ffffff", 0.12))
    gruen = verlauf(f["sprechen"], _mische(f["sprechen"], "#ffffff", 0.22))
    rot = verlauf(f["senden"], _mische(f["senden"], "#ffffff", 0.18))
    return f"""
    QWidget {{ color: {f['text']}; font-size: {groesse}px; }}
    QMainWindow, QDialog, QMessageBox, QInputDialog {{ background: {f['hintergrund']}; }}
    QLabel {{ background: transparent; }}
    QToolTip {{ background: {f['feld']}; color: {f['text']}; border: 1px solid {f['rand']};
        border-radius: 6px; padding: 5px 8px; }}
    QLabel#titel {{ color: {f['gedimmt']}; font-weight: bold; text-transform: uppercase;
                   font-size: {groesse - 2}px; letter-spacing: 1.5px; padding: 2px 2px 6px 2px; }}
    QLabel#marke {{ font-size: {groesse + 4}px; font-weight: 700; padding: 0 6px 0 2px; }}
    QLabel#marke_punkt {{ background: {akz}; color: #ffffff; border-radius: 9px;
        min-width: 30px; max-width: 30px; min-height: 30px; max-height: 30px; font-size: 15px; }}
    QFrame#karte {{ background: {verlauf(f['karte_oben'], f['flaeche'], 'senkrecht')};
        border: 1px solid {f['rand']}; border-radius: 16px; }}
    QMenuBar {{ background: {f['hintergrund']}; color: {f['gedimmt']}; padding: 2px 6px; }}
    QMenuBar::item {{ background: transparent; padding: 4px 10px; border-radius: 6px; }}
    QMenu {{ background: {f['flaeche']}; color: {f['text']}; border: 1px solid {f['rand']};
        border-radius: 10px; padding: 6px; }}
    QMenu::item {{ padding: 6px 22px 6px 14px; border-radius: 6px; background: transparent; }}
    QMenu::item:selected, QMenuBar::item:selected {{ background: {f['markierung']}; color: {f['text']}; }}
    QMenu::separator {{ height: 1px; background: {f['rand']}; margin: 5px 8px; }}
    QStatusBar {{ background: {f['hintergrund']}; color: {f['gedimmt']}; border-top: 1px solid {f['rand']}; }}
    QStatusBar QLabel {{ color: {f['text']}; padding: 0 8px; }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QKeySequenceEdit {{
        background: {f['eingabe']}; border: 1px solid {f['rand']}; border-radius: 9px;
        padding: 6px 10px; selection-background-color: {f['akzent']}; selection-color: #ffffff; }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox::down-arrow {{ image: url("{_pfeil(f['gedimmt'])}"); width: 10px; height: 6px; margin-right: 8px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border: 1px solid {f['akzent']}; }}
    QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
        background: {f['flaeche']}; color: {f['gedimmt']}; border: 1px dashed {f['rand']}; }}
    QCheckBox, QRadioButton {{ background: transparent; spacing: 8px; }}
    QCheckBox:disabled {{ color: {f['gedimmt']}; }}
    QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; border: 1px solid {f['rand']};
        background: {f['eingabe']}; }}
    QCheckBox::indicator:checked {{ background: {akz}; border: 1px solid {f['akzent']}; }}
    QComboBox QAbstractItemView {{ background: {f['flaeche']}; border: 1px solid {f['rand']}; border-radius: 8px;
        padding: 4px; outline: 0; selection-background-color: {f['markierung']}; selection-color: {f['text']}; }}
    QTextBrowser, QTextEdit, QListWidget, QTreeWidget, QTableWidget {{
        background: transparent; border: none; padding: 2px; outline: 0; }}
    QDialog QTextBrowser, QDialog QListWidget, QDialog QTreeWidget, QDialog QTextEdit {{
        background: {f['eingabe']}; border: 1px solid {f['rand']}; border-radius: 10px; }}
    QListWidget::item, QTreeWidget::item {{ padding: 6px 4px; border-radius: 0; }}
    QTreeWidget::item {{ border-bottom: 1px solid {_rgba(f['rand'], 0.55)}; }}
    QListWidget::item:selected, QTreeWidget::item:selected {{ background: {f['markierung']}; color: {f['text']}; }}
    QListWidget::item:hover, QTreeWidget::item:hover {{ background: {_rgba(f['akzent'], 0.10)}; }}
    QTreeWidget#karten::item, QTreeWidget#karten::item:selected, QTreeWidget#karten::item:hover,
    QTreeWidget#serverbaum::item, QTreeWidget#serverbaum::item:selected, QTreeWidget#serverbaum::item:hover {{
        background: transparent; border: none; padding: 0; }}
    QHeaderView {{ background: transparent; }}
    QHeaderView::section {{ background: transparent; color: {f['gedimmt']}; border: none;
        border-bottom: 1px solid {f['rand']}; padding: 6px 4px; font-weight: bold;
        font-size: {groesse - 2}px; text-transform: uppercase; letter-spacing: 1px; }}
    QTabWidget::pane {{ border: none; background: transparent; top: -1px; }}
    QDialog QTabWidget::pane {{ border: 1px solid {f['rand']}; border-radius: 12px; background: {f['flaeche']}; }}
    QTabBar {{ background: transparent; }}
    QTabBar::tab {{ background: transparent; color: {f['gedimmt']}; padding: 7px 16px; margin: 0 4px 8px 0;
        border-radius: 15px; border: 1px solid {f['rand']}; font-weight: bold; }}
    QTabBar::tab:hover {{ color: {f['text']}; border: 1px solid {f['akzent']}; }}
    QTabBar::tab:selected {{ background: {akz}; color: #ffffff; border: 1px solid transparent; }}
    QPushButton {{ background: {f['feld']}; border: 1px solid {f['rand']}; border-radius: 9px;
        padding: 7px 16px; font-weight: 600; }}
    QPushButton:hover {{ border: 1px solid {f['akzent']}; }}
    QDialogButtonBox QPushButton {{ min-width: 90px; }}
    QPushButton:pressed {{ background: {f['markierung']}; }}
    QPushButton:disabled {{ background: {f['flaeche']}; color: {f['gedimmt']}; border: 1px dashed {f['rand']}; }}
    QPushButton#haupt, QDialogButtonBox QPushButton:default {{ background: {akz}; color: #ffffff;
        border: none; font-weight: bold; padding: 7px 20px; }}
    QPushButton#haupt:hover {{ background: {akz_hover}; }}
    QPushButton#haupt:disabled {{ background: {f['feld']}; color: {f['gedimmt']}; }}
    QPushButton#sprechen {{ background: {gruen}; color: white; border: none; border-radius: 16px;
        font-size: {groesse + 5}px; font-weight: 800; letter-spacing: 2px; }}
    QPushButton#sprechen:hover {{ border: 2px solid {_rgba('#ffffff', 0.35)}; }}
    QPushButton#sprechen[sendet="true"] {{ background: {rot}; }}
    QPushButton#sprechen:disabled {{ background: {f['feld']}; color: {f['gedimmt']}; border: 1px solid {f['rand']}; }}
    QPushButton#speicher {{ background: transparent; border: 1px dashed {f['rand']}; border-radius: 10px;
        padding: 4px 8px; font-weight: bold; color: {f['gedimmt']}; }}
    QPushButton#speicher:hover {{ border: 1px dashed {f['akzent']}; color: {f['text']}; }}
    QPushButton#speicher[belegt="true"] {{ color: {f['text']}; border: 1px solid {_rgba(f['akzent'], 0.55)};
        background: {_mische(f['feld'], f['akzent'], 0.10)}; }}
    QPushButton#speicher[belegt="true"]:hover {{ border: 1px solid {f['akzent']};
        background: {_mische(f['feld'], f['akzent'], 0.22)}; }}
    QPushButton#speicher[aktiv="true"] {{ background: {akz}; color: #ffffff; border: none; }}
    QPushButton#speicher:pressed {{ background: {akz}; color: #ffffff; }}
    QPushButton#speicher:disabled {{ background: transparent; color: {f['gedimmt']}; border: 1px dashed {f['rand']}; }}
    QPushButton#klein {{ padding: 0; font-size: 16px; font-weight: bold; border-radius: 8px; }}
    QProgressBar {{ background: {f['eingabe']}; border: 1px solid {f['rand']}; border-radius: 9px;
        text-align: center; color: {f['text']}; min-height: 22px; font-weight: 600; }}
    QProgressBar::chunk {{ background: {akz}; border-radius: 8px; }}
    QSplitter::handle {{ background: transparent; }}
    QSplitter::handle:horizontal {{ width: 10px; }}
    QSplitter::handle:vertical {{ height: 10px; }}
    QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {f['rand']}; border-radius: 4px; min-height: 28px; }}
    QScrollBar::handle:vertical:hover {{ background: {f['gedimmt']}; }}
    QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; }}
    QScrollBar::handle:horizontal {{ background: {f['rand']}; border-radius: 4px; min-width: 28px; }}
    QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
        height: 0; width: 0; background: transparent; }}
    """


def farbe(name, schluessel):
    return farben(name)[schluessel]
