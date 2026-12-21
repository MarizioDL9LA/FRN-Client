import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QColor, QPen, QFont, QBrush
from PySide6.QtCore import Qt, QRectF
app=QGuiApplication([])
def bild(n):
    im=QImage(n,n,QImage.Format_ARGB32); im.fill(Qt.transparent)
    p=QPainter(im); p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#2b3440")); p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(n*0.04,n*0.04,n*0.92,n*0.92), n*0.2, n*0.2)
    # Funkwellen
    pen=QPen(QColor("#4fc3f7")); pen.setWidthF(max(1.5,n*0.055)); pen.setCapStyle(Qt.RoundCap); p.setPen(pen); p.setBrush(Qt.NoBrush)
    cx,cy=n*0.5,n*0.40
    for r in (0.13,0.23,0.33):
        R=n*r; p.drawArc(QRectF(cx-R,cy-R,2*R,2*R), 40*16, 100*16)
    p.setBrush(QColor("#4fc3f7")); p.setPen(Qt.NoPen); p.drawEllipse(QRectF(cx-n*0.05,cy-n*0.05,n*0.1,n*0.1))
    f=QFont("DejaVu Sans"); f.setBold(True); f.setPixelSize(int(n*0.27)); p.setFont(f); p.setPen(QColor("#e8edf2"))
    p.drawText(QRectF(0,n*0.52,n,n*0.38), Qt.AlignCenter, "FRN")
    p.end(); return im
bild(256).save(sys.argv[1]+"/frn256.png")
