# -*- coding: utf-8 -*-
# FRN-Client – Qt-Ausgleich für ältere Systeme
# Copyright (C) 2026 Marizio, DL9LA – GPL-3.0-or-later
"""Das Programm ist für PySide6 (Qt 6) geschrieben.

Qt 6 läuft unter Windows erst ab Windows 10. Für Windows 7 und 8 gibt es ein
eigenes Paket mit PySide2 (Qt 5.15). Fehlt PySide6, stellt dieses Modul PySide2
unter dem Namen PySide6 bereit und gleicht die wenigen Unterschiede aus, die das
Programm braucht. Mit PySide6 tut es nichts.
"""
import sys

QT5 = False
try:
    import PySide6  # noqa: F401
except ImportError:
    import types
    import PySide2
    from PySide2 import QtCore, QtGui, QtWidgets
    QT5 = True

    # Klassen, die in Qt 6 nach QtGui umgezogen sind
    QtGui.QAction = QtWidgets.QAction
    QtGui.QActionGroup = QtWidgets.QActionGroup
    QtGui.QShortcut = QtWidgets.QShortcut

    # exec() statt exec_()
    for _kl in (QtWidgets.QApplication, QtCore.QCoreApplication, QtWidgets.QDialog, QtWidgets.QMessageBox,
                QtWidgets.QMenu, QtWidgets.QProgressDialog, QtWidgets.QFileDialog, QtWidgets.QInputDialog,
                QtCore.QEventLoop):
        if not hasattr(_kl, "exec"):
            _kl.exec = _kl.exec_

    # QLibraryInfo.path(QLibraryInfo.LibraryPath.X)
    QtCore.QLibraryInfo.path = staticmethod(QtCore.QLibraryInfo.location)
    QtCore.QLibraryInfo.LibraryPath = QtCore.QLibraryInfo

    # Mausposition wie in Qt 6
    if not hasattr(QtGui.QMouseEvent, "globalPosition"):
        QtGui.QMouseEvent.globalPosition = lambda self: QtCore.QPointF(self.globalPos())
    if not hasattr(QtGui.QMouseEvent, "position"):
        QtGui.QMouseEvent.position = lambda self: QtCore.QPointF(self.pos())

    # scharfe Darstellung auf Bildschirmen mit Skalierung (in Qt 6 immer an)
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    paket = types.ModuleType("PySide6")
    paket.__path__ = []
    paket.__version__ = PySide2.__version__
    paket.QtCore, paket.QtGui, paket.QtWidgets = QtCore, QtGui, QtWidgets
    sys.modules["PySide6"] = paket
    sys.modules["PySide6.QtCore"] = QtCore
    sys.modules["PySide6.QtGui"] = QtGui
    sys.modules["PySide6.QtWidgets"] = QtWidgets
