"""
Farbmodi fuer den FRN-Client: dunkle (nicht schwarz), mittlere und helle.
Jeder Modus besteht aus wenigen Grundfarben; daraus wird das Qt-Stylesheet gebaut.
"""

FARBMODI = {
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

STANDARD_MODUS = "Mitternachtsblau"


def _rgba(hexfarbe, deckkraft):
    h = hexfarbe.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {int(deckkraft * 255)})"


def stylesheet(name, groesse=13):
    f = FARBMODI.get(name, FARBMODI[STANDARD_MODUS])
    return f"""
    QWidget {{ background: {f['hintergrund']}; color: {f['text']}; font-size: {groesse}px; }}
    QMainWindow, QDialog {{ background: {f['hintergrund']}; }}
    QLabel {{ background: transparent; }}
    QLabel#titel {{ color: {f['gedimmt']}; font-weight: bold; text-transform: uppercase;
                   font-size: {groesse - 2}px; letter-spacing: 1px; padding: 4px 2px 2px 2px; }}
    QMenuBar, QMenu {{ background: {f['flaeche']}; color: {f['text']}; }}
    QMenu::item:selected, QMenuBar::item:selected {{ background: {f['markierung']}; }}
    QStatusBar {{ background: {f['flaeche']}; color: {f['gedimmt']}; }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background: {f['feld']}; border: 1px solid {f['rand']}; border-radius: 6px;
        padding: 5px 8px; selection-background-color: {f['akzent']}; }}
    QLineEdit:focus, QComboBox:focus {{ border: 1px solid {f['akzent']}; }}
    QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QPushButton:disabled {{
        background: {f['flaeche']}; color: {f['gedimmt']}; border: 1px dashed {f['rand']}; }}
    QCheckBox:disabled {{ color: {f['gedimmt']}; }}
    QComboBox QAbstractItemView {{ background: {f['feld']}; border: 1px solid {f['rand']};
        selection-background-color: {f['markierung']}; }}
    QTextBrowser, QListWidget, QTreeWidget {{
        background: {f['flaeche']}; border: 1px solid {f['rand']}; border-radius: 8px; padding: 4px; }}
    QListWidget::item, QTreeWidget::item {{ padding: 4px; border-radius: 4px; }}
    QListWidget::item:selected, QTreeWidget::item:selected {{ background: {f['markierung']}; color: {f['text']}; }}
    QListWidget::item:hover, QTreeWidget::item:hover {{ background: {f['feld']}; }}
    QHeaderView::section {{ background: {f['feld']}; color: {f['gedimmt']}; border: none;
        padding: 5px; font-weight: bold; }}
    QPushButton {{ background: {f['feld']}; border: 1px solid {f['rand']}; border-radius: 6px;
        padding: 6px 14px; }}
    QPushButton:hover {{ border: 1px solid {f['akzent']}; }}
    QPushButton#haupt {{ background: {f['akzent']}; color: {f['akzent_text']}; border: none; font-weight: bold; }}
    QPushButton#sprechen {{ background: {f['sprechen']}; color: white; border: none; border-radius: 12px;
        font-size: 16px; font-weight: bold; }}
    QPushButton#sprechen[sendet="true"] {{ background: {f['senden']}; }}
    QPushButton#speicher {{ background: transparent; border: 1px dashed {f['rand']}; border-radius: 8px;
        padding: 4px 8px; font-weight: bold; color: {f['gedimmt']}; }}
    QPushButton#speicher:hover {{ border: 1px dashed {f['akzent']}; color: {f['text']}; }}
    QPushButton#speicher[belegt="true"] {{ color: {f['text']}; border: 1px solid {_rgba(f['akzent'], 0.85)};
        border-left: 4px solid {f['akzent']};
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {_rgba(f['akzent'], 0.38)}, stop:1 {_rgba(f['akzent'], 0.16)}); }}
    QPushButton#speicher[belegt="true"]:hover {{ border: 1px solid {f['akzent']}; border-left: 4px solid {f['akzent']};
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {_rgba(f['akzent'], 0.55)}, stop:1 {_rgba(f['akzent'], 0.28)}); }}
    QPushButton#speicher[aktiv="true"] {{ background: {f['akzent']}; color: {f['akzent_text']};
        border: 2px solid {f['text']}; }}
    QPushButton#speicher:pressed {{ background: {f['akzent']}; color: {f['akzent_text']}; }}
    QPushButton#speicher:disabled {{ background: {f['flaeche']}; color: {f['gedimmt']}; border: 1px dashed {f['rand']}; }}
    QPushButton#sprechen:disabled {{ background: {f['rand']}; color: {f['gedimmt']}; }}
    QProgressBar {{ background: {f['feld']}; border: 1px solid {f['rand']}; border-radius: 6px;
        text-align: center; color: {f['text']}; height: 18px; }}
    QProgressBar::chunk {{ background: {f['akzent']}; border-radius: 5px; }}
    QSplitter::handle {{ background: {f['hintergrund']}; width: 6px; }}
    QCheckBox {{ background: transparent; }}
    QScrollBar:vertical {{ background: {f['flaeche']}; width: 10px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {f['rand']}; border-radius: 5px; min-height: 24px; }}
    QScrollBar:horizontal {{ background: {f['flaeche']}; height: 10px; margin: 0; }}
    QScrollBar::handle:horizontal {{ background: {f['rand']}; border-radius: 5px; min-width: 24px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    """


def farbe(name, schluessel):
    return FARBMODI.get(name, FARBMODI[STANDARD_MODUS])[schluessel]
