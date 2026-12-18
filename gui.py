"""Pulsar desktop window: pairing QR, hotspot switch, live controller replica per player."""
import ctypes
import sys
import threading

import segno
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt, QPointF, QRectF, pyqtSignal

import hotspot
from config import BIT, BUTTONS, PRESETS
from inject import KEY_NAMES
from server import SLOT_COLORS, local_ips

if sys.platform == "win32":
    from ctypes import wintypes

# ---------------------------------------------------------------------------
# Design tokens (obsidian glassmorphism + crimson accent)
# ---------------------------------------------------------------------------
BG_DEEP = "#050507"
BG_MID = "#0b0b0f"
ACCENT = "#ff2d3d"
ACCENT_HOVER = "#ff4756"
ACCENT_PRESSED = "#d92030"
ACCENT_GLOW = "rgba(255, 45, 61, 115)"

TEXT = "#f4f4f6"
MUTED = "#8a8a92"
DIM = "#55555e"
GREEN = "#34d399"
FACE = {"y": "#f5c418", "x": "#3898ff", "b": "#ff2d3d", "a": "#47cf3c"}

RADIUS_CARD = 24
RADIUS_PILL = 16
RADIUS_BTN = 14
FONT_STACK = "'Segoe UI Variable', 'Segoe UI', sans-serif"

QSS = f"""
* {{
    font-family: {FONT_STACK};
    color: {TEXT};
}}
QMainWindow, QDialog {{
    background: {BG_DEEP};
}}
QLabel {{
    background: transparent;
}}
QLabel#h1 {{
    font-size: 16px;
    font-weight: 700;
    color: {TEXT};
}}
QLabel#h2 {{
    font-size: 14px;
    font-weight: 600;
    color: {TEXT};
}}
QLabel#muted {{
    color: {MUTED};
    font-size: 12px;
}}
QLabel#caption {{
    color: {MUTED};
    font-size: 11px;
}}
QLabel#url {{
    font-size: 13px;
    font-weight: 600;
    color: {TEXT};
}}
QLabel#ping {{
    font-size: 12px;
    font-weight: 600;
    color: {GREEN};
}}
QFrame#glassPill {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 16), stop:1 rgba(255, 255, 255, 7));
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: {RADIUS_PILL}px;
}}
QFrame#segWrap {{
    background: rgba(255, 255, 255, 8);
    border: 1px solid rgba(255, 255, 255, 22);
    border-radius: 17px;
}}
QPushButton {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 18), stop:1 rgba(255, 255, 255, 8));
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: {RADIUS_BTN}px;
    padding: 7px 13px;
    font-size: 12px;
    font-weight: 600;
    color: {TEXT};
}}
QPushButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 28), stop:1 rgba(255, 255, 255, 14));
    border-color: rgba(255, 255, 255, 48);
}}
QPushButton:pressed {{
    background: rgba(255, 255, 255, 10);
}}
QPushButton:disabled {{
    color: {DIM};
    background: rgba(255, 255, 255, 5);
    border-color: rgba(255, 255, 255, 14);
}}
QPushButton#primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {ACCENT}, stop:1 #e11d38);
    color: #ffffff;
    border: 1px solid rgba(255, 130, 140, 120);
}}
QPushButton#primary:hover {{
    background: {ACCENT_HOVER};
}}
QPushButton#primary:pressed {{
    background: {ACCENT_PRESSED};
}}
QPushButton#primary:disabled {{
    background: rgba(255, 45, 61, 60);
    color: rgba(255, 255, 255, 120);
    border-color: transparent;
}}
QPushButton#segBtn {{
    background: transparent;
    border: none;
    border-radius: 13px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
    color: {MUTED};
}}
QPushButton#segBtn:hover {{
    color: {TEXT};
    background: rgba(255, 255, 255, 10);
}}
QPushButton#segBtn:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {ACCENT}, stop:1 #e11d38);
    color: #ffffff;
}}
QPushButton#footerBtn {{
    padding: 6px 10px;
    font-size: 11px;
    border-radius: 13px;
}}
QPushButton#navBtn {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 16px;
    padding: 9px 10px;
    text-align: left;
    font-size: 12px;
    font-weight: 600;
    color: {MUTED};
}}
QPushButton#navBtn:hover {{
    background: rgba(255, 255, 255, 10);
    color: {TEXT};
}}
QPushButton#navBtn:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(255, 45, 61, 56), stop:1 rgba(255, 255, 255, 10));
    border: 1px solid rgba(255, 45, 61, 110);
    color: {TEXT};
}}
QPushButton#winBtn, QPushButton#winCloseBtn {{
    background: transparent;
    border: none;
    border-radius: 8px;
    padding: 0px;
}}
QPushButton#winBtn:hover {{
    background: rgba(255, 255, 255, 18);
}}
QPushButton#winCloseBtn:hover {{
    background: rgba(255, 45, 61, 200);
}}
QLineEdit {{
    background: rgba(255, 255, 255, 10);
    border: 1px solid rgba(255, 255, 255, 26);
    border-radius: 12px;
    padding: 8px 12px;
    font-size: 13px;
    color: {TEXT};
}}
QLineEdit:focus {{
    border-color: {ACCENT};
    background: rgba(255, 255, 255, 14);
}}
QComboBox {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 16), stop:1 rgba(255, 255, 255, 7));
    border: 1px solid rgba(255, 255, 255, 26);
    border-radius: {RADIUS_BTN}px;
    padding: 5px 10px;
    min-height: 20px;
    font-size: 12px;
    font-weight: 600;
}}
QComboBox:hover {{
    border-color: rgba(255, 255, 255, 48);
}}
QComboBox::drop-down {{
    border: none;
    width: 18px;
}}
QComboBox QAbstractItemView {{
    background: #141419;
    color: {TEXT};
    selection-background-color: {ACCENT};
    selection-color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 34);
    border-radius: 10px;
    padding: 4px;
    outline: 0;
}}
QToolTip {{
    background: #18181f;
    color: {TEXT};
    border: 1px solid rgba(255, 255, 255, 36);
    border-radius: 8px;
    padding: 5px 8px;
}}
"""


# ---------------------------------------------------------------------------
# Crisp HiDPI vector icon painters
# ---------------------------------------------------------------------------
def _dpr():
    app = QtWidgets.QApplication.instance()
    return app.devicePixelRatio() if app else 1.0


def _ui_font(px, weight=QtGui.QFont.Normal):
    f = QtGui.QFont("Segoe UI Variable")
    f.setFamilies(["Segoe UI Variable", "Segoe UI", "sans-serif"])
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def _pixmap_icon(draw_fn, size=16, color=TEXT):
    # Oversample at least 2x so small 13-18px vector icons stay razor-sharp even at 100% DPI.
    scale = max(2.0, _dpr())
    px = int(round(size * scale))
    pm = QtGui.QPixmap(px, px)
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(scale)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
    p.scale(size / 24.0, size / 24.0)
    draw_fn(p, QtGui.QColor(color))
    p.end()
    return pm


def build_app_icon(sizes=(16, 24, 32, 48, 64, 128, 256)):
    """Build a multi-resolution QIcon so taskbar, titlebar, and tray get exact native sizes."""
    icon = QtGui.QIcon()
    for sz in sizes:
        icon.addPixmap(draw_icon(sz))
    return icon


def _qicon(draw_fn, size=16, color=TEXT):
    return QtGui.QIcon(_pixmap_icon(draw_fn, size, color))


def _pen(color, w=1.9):
    pen = QtGui.QPen(color, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    return pen


def _ico_logo(p, c):
    # Sculpted crimson gamepad emblem with clean D-pad + 4 button cutouts
    p.setPen(Qt.NoPen)
    g = QtGui.QLinearGradient(2, 4, 22, 20)
    g.setColorAt(0.0, c.lighter(115))
    g.setColorAt(1.0, c.darker(120))
    p.setBrush(g)
    p.drawRoundedRect(QRectF(1.8, 4.8, 20.4, 14.4), 7.2, 7.2)
    p.setBrush(QtGui.QColor(BG_DEEP))
    p.drawRoundedRect(QRectF(5.2, 11.1, 5.2, 1.8), 0.7, 0.7)
    p.drawRoundedRect(QRectF(6.9, 9.4, 1.8, 5.2), 0.7, 0.7)
    for bx, by in ((16.2, 9.7), (18.4, 11.9), (16.2, 14.1), (14.0, 11.9)):
        p.drawEllipse(QPointF(bx, by), 1.05, 1.05)


def _ico_win_min(p, c):
    p.setPen(_pen(c, 1.8))
    p.drawLine(QPointF(6.5, 12), QPointF(17.5, 12))


def _ico_win_max(p, c):
    p.setPen(_pen(c, 1.7))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(6.5, 6.5, 11, 11), 2.0, 2.0)


def _ico_win_close(p, c):
    p.setPen(_pen(c, 1.8))
    p.drawLine(QPointF(7, 7), QPointF(17, 17))
    p.drawLine(QPointF(17, 7), QPointF(7, 17))


def _ico_home(p, c):
    p.setPen(_pen(c, 1.9))
    p.setBrush(Qt.NoBrush)
    roof = QtGui.QPainterPath()
    roof.moveTo(3.5, 10.6)
    roof.lineTo(12, 3.8)
    roof.lineTo(20.5, 10.6)
    p.drawPath(roof)
    body = QtGui.QPainterPath()
    body.moveTo(5.6, 9.4)
    body.lineTo(5.6, 18.8)
    body.quadTo(5.6, 19.6, 6.4, 19.6)
    body.lineTo(9.8, 19.6)
    body.lineTo(9.8, 14.2)
    body.quadTo(9.8, 13.4, 10.6, 13.4)
    body.lineTo(13.4, 13.4)
    body.quadTo(14.2, 13.4, 14.2, 14.2)
    body.lineTo(14.2, 19.6)
    body.lineTo(17.6, 19.6)
    body.quadTo(18.4, 19.6, 18.4, 18.8)
    body.lineTo(18.4, 9.4)
    p.drawPath(body)


def _ico_settings(p, c):
    # Proper sculpted 8-tooth cogwheel silhouette with hollow center
    import math
    path = QtGui.QPainterPath()
    teeth = 8
    r_out, r_in = 9.4, 6.7
    pts = []
    for i in range(teeth * 4):
        ang = (i / (teeth * 4)) * 2 * math.pi - math.pi / 2
        mod = i % 4
        rad = r_out if mod in (0, 1) else r_in
        pts.append(QPointF(12 + rad * math.cos(ang), 12 + rad * math.sin(ang)))
    path.moveTo(pts[0])
    for pt in pts[1:]:
        path.lineTo(pt)
    path.closeSubpath()
    hole = QtGui.QPainterPath()
    hole.addEllipse(QPointF(12, 12), 3.1, 3.1)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawPath(path.subtracted(hole))


def _ico_info(p, c):
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(12, 12), 8.8, 8.8)
    p.setBrush(QtGui.QColor(BG_DEEP))
    p.drawEllipse(QPointF(12, 7.8), 1.25, 1.25)
    p.drawRoundedRect(QRectF(10.9, 10.6, 2.2, 6.2), 1.1, 1.1)


def _ico_help(p, c):
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(12, 12), 8.8, 8.8)
    p.setPen(_pen(QtGui.QColor(BG_DEEP), 2.0))
    p.setBrush(Qt.NoBrush)
    arc = QtGui.QPainterPath()
    arc.moveTo(9.4, 9.0)
    arc.cubicTo(9.4, 6.5, 14.6, 6.5, 14.6, 9.2)
    arc.cubicTo(14.6, 11.1, 12, 11.4, 12, 13.4)
    p.drawPath(arc)
    p.setPen(Qt.NoPen)
    p.setBrush(QtGui.QColor(BG_DEEP))
    p.drawEllipse(QPointF(12, 16.7), 1.2, 1.2)


def _ico_crown(p, c):
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    path = QtGui.QPainterPath()
    path.moveTo(4.0, 17.2)
    path.lineTo(3.2, 8.8)
    path.lineTo(8.3, 12.2)
    path.lineTo(12.0, 5.8)
    path.lineTo(15.7, 12.2)
    path.lineTo(20.8, 8.8)
    path.lineTo(20.0, 17.2)
    path.closeSubpath()
    p.drawPath(path)
    for tx, ty in ((3.2, 8.4), (12.0, 5.4), (20.8, 8.4)):
        p.drawEllipse(QPointF(tx, ty), 1.2, 1.2)
    p.drawRoundedRect(QRectF(4.2, 18.6, 15.6, 1.9), 0.95, 0.95)


def _ico_radar(p, c):
    # Glowing crimson radar pulse waves
    glow = QtGui.QRadialGradient(QPointF(12, 12), 11.5)
    c0 = QtGui.QColor(c)
    c0.setAlpha(68)
    c1 = QtGui.QColor(c)
    c1.setAlpha(0)
    glow.setColorAt(0.0, c0)
    glow.setColorAt(1.0, c1)
    p.setPen(Qt.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QPointF(12, 12), 11.5, 11.5)

    p.setPen(_pen(c, 2.0))
    p.setBrush(Qt.NoBrush)
    for r in (4.3, 7.4, 10.4):
        p.drawArc(QRectF(12 - r, 12 - r, 2 * r, 2 * r), 35 * 16, 185 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(12, 12), 2.3, 2.3)


def _ico_wifi(p, c):
    p.setPen(_pen(c, 2.0))
    p.setBrush(Qt.NoBrush)
    for r in (9.6, 6.4, 3.3):
        p.drawArc(QRectF(12 - r, 17.2 - r, 2 * r, 2 * r), 44 * 16, 92 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(12, 18.2), 1.55, 1.55)


def _ico_pad(p, c):
    p.setPen(_pen(c, 1.75))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(2.8, 6.8, 18.4, 10.4), 5.2, 5.2)
    p.drawLine(QPointF(6.2, 12), QPointF(9.6, 12))
    p.drawLine(QPointF(7.9, 10.3), QPointF(7.9, 13.7))
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(15.6, 10.5), 1.05, 1.05)
    p.drawEllipse(QPointF(17.4, 13.1), 1.05, 1.05)


def _ico_phone(p, c):
    p.setPen(_pen(c, 1.75))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(6.6, 3.0, 10.8, 18.0), 2.6, 2.6)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawRoundedRect(QRectF(10.0, 5.0, 4.0, 1.1), 0.55, 0.55)
    p.drawRoundedRect(QRectF(9.8, 18.2, 4.4, 1.2), 0.6, 0.6)


def _ico_copy(p, c):
    p.setPen(_pen(c, 1.75))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(8.2, 8.2, 11.3, 11.3), 2.4, 2.4)
    back = QtGui.QPainterPath()
    back.moveTo(6.0, 15.5)
    back.lineTo(5.6, 15.5)
    back.quadTo(4.4, 15.5, 4.4, 14.3)
    back.lineTo(4.4, 5.6)
    back.quadTo(4.4, 4.4, 5.6, 4.4)
    back.lineTo(14.3, 4.4)
    back.quadTo(15.5, 4.4, 15.5, 5.6)
    back.lineTo(15.5, 6.0)
    p.drawPath(back)


def _ico_hotspot(p, c):
    p.setPen(_pen(c, 1.85))
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(12, 11.8), QPointF(12, 19.6))
    p.drawLine(QPointF(9.4, 19.6), QPointF(14.6, 19.6))
    for r in (4.4, 8.0):
        p.drawArc(QRectF(12 - r, 10.5 - r, 2 * r, 2 * r), 135 * 16, 90 * 16)
        p.drawArc(QRectF(12 - r, 10.5 - r, 2 * r, 2 * r), -45 * 16, 90 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(12, 10.5), 2.1, 2.1)


def _ico_stop_square(p, c):
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawRoundedRect(QRectF(5.5, 5.5, 13, 13), 3.4, 3.4)


def _ico_refresh(p, c):
    p.setPen(_pen(c, 1.95))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(4.8, 4.8, 14.4, 14.4), 38 * 16, 282 * 16)
    head = QtGui.QPainterPath()
    head.moveTo(15.2, 4.8)
    head.lineTo(19.2, 4.8)
    head.lineTo(19.2, 8.8)
    p.drawPath(head)


def _ico_clock(p, c):
    p.setPen(_pen(c, 1.75))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(12, 12), 8.2, 8.2)
    p.drawLine(QPointF(12, 7.6), QPointF(12, 12.2))
    p.drawLine(QPointF(12, 12.2), QPointF(15.2, 14.2))


def _ico_bars(p, c):
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    for i, h in enumerate((4.2, 7.2, 10.2, 13.4)):
        x = 4.6 + i * 4.2
        p.drawRoundedRect(QRectF(x, 19.0 - h, 2.4, h), 1.2, 1.2)


def _ico_keyboard(p, c):
    p.setPen(_pen(c, 1.65))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(2.6, 5.8, 18.8, 12.4), 2.8, 2.8)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    for x in (5.4, 8.6, 11.8, 15.0, 17.6):
        p.drawRoundedRect(QRectF(x - 0.85, 8.6, 1.7, 1.7), 0.5, 0.5)
        p.drawRoundedRect(QRectF(x - 0.85, 11.4, 1.7, 1.7), 0.5, 0.5)
    p.drawRoundedRect(QRectF(7.2, 14.4, 9.6, 1.6), 0.8, 0.8)


def _ico_buzz(p, c):
    p.setPen(_pen(c, 1.75))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(7.6, 4.2, 8.8, 15.6), 2.2, 2.2)
    # Curved vibration waves on both sides
    p.drawArc(QRectF(3.2, 7.5, 5.2, 9.0), 130 * 16, 100 * 16)
    p.drawArc(QRectF(15.6, 7.5, 5.2, 9.0), -50 * 16, 100 * 16)
    p.drawLine(QPointF(10.6, 17.4), QPointF(13.4, 17.4))


def _ico_unlink(p, c):
    p.setPen(_pen(c, 1.85))
    p.setBrush(Qt.NoBrush)
    p.save()
    p.translate(12, 12)
    p.rotate(-45)
    # Left & right broken chain links
    left = QtGui.QPainterPath()
    left.moveTo(-2.2, -3.2)
    left.lineTo(-6.2, -3.2)
    left.arcTo(QRectF(-9.4, -3.2, 6.4, 6.4), 90, 180)
    left.lineTo(-2.2, 3.2)
    p.drawPath(left)
    right = QtGui.QPainterPath()
    right.moveTo(2.2, -3.2)
    right.lineTo(6.2, -3.2)
    right.arcTo(QRectF(3.0, -3.2, 6.4, 6.4), 90, -180)
    right.lineTo(2.2, 3.2)
    p.drawPath(right)
    p.restore()
    p.drawLine(QPointF(9.5, 5.2), QPointF(10.5, 7.6))
    p.drawLine(QPointF(13.5, 16.4), QPointF(14.5, 18.8))


def _ico_chevron(p, c):
    p.setPen(_pen(c, 1.95))
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(7.2, 9.6), QPointF(12, 14.4))
    p.drawLine(QPointF(12, 14.4), QPointF(16.8, 9.6))


def draw_icon(size=256):
    """Render the high-detail Pulsar obsidian-glass & crimson gamepad app icon."""
    pm = QtGui.QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
    s = size / 256.0
    p.scale(s, s)

    # Outer obsidian squircle with subtle crimson ambient glow
    tile = QRectF(10, 10, 236, 236)
    bg = QtGui.QRadialGradient(128, 106, 175)
    bg.setColorAt(0.0, QtGui.QColor("#2c1018"))
    bg.setColorAt(0.55, QtGui.QColor("#111116"))
    bg.setColorAt(1.0, QtGui.QColor("#050507"))
    p.setBrush(bg)
    rim = QtGui.QLinearGradient(0, 10, 0, 246)
    rim.setColorAt(0.0, QtGui.QColor(255, 255, 255, 72))
    rim.setColorAt(0.5, QtGui.QColor(255, 255, 255, 22))
    rim.setColorAt(1.0, QtGui.QColor(255, 45, 61, 55))
    p.setPen(QtGui.QPen(rim, 4.5))
    p.drawRoundedRect(tile, 58, 58)

    # Ambient crimson halo behind centerpiece
    halo = QtGui.QRadialGradient(128, 128, 105)
    halo.setColorAt(0.0, QtGui.QColor(255, 45, 61, 125))
    halo.setColorAt(0.6, QtGui.QColor(255, 45, 61, 36))
    halo.setColorAt(1.0, QtGui.QColor(255, 45, 61, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(halo)
    p.drawEllipse(QPointF(128, 128), 105, 105)

    # Symmetric top & bottom wireless pulse arcs
    p.setBrush(Qt.NoBrush)
    for r, a, w in ((94, 75, 7), (78, 130, 7)):
        p.setPen(QtGui.QPen(QtGui.QColor(255, 65, 80, a), w, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(128 - r, 128 - r, 2 * r, 2 * r), 46 * 16, 88 * 16)
        p.drawArc(QRectF(128 - r, 128 - r, 2 * r, 2 * r), 226 * 16, 88 * 16)

    # Glossy crimson pill gamepad centerpiece
    pad = QRectF(42, 82, 172, 92)
    pg = QtGui.QLinearGradient(0, 82, 0, 174)
    pg.setColorAt(0.0, QtGui.QColor("#ff4d5b"))
    pg.setColorAt(0.55, QtGui.QColor("#ff2d3d"))
    pg.setColorAt(1.0, QtGui.QColor("#b81428"))
    p.setBrush(pg)
    p.setPen(QtGui.QPen(QtGui.QColor(255, 210, 215, 150), 3.0))
    p.drawRoundedRect(pad, 46, 46)

    # Dark recessed D-pad on left
    p.setPen(Qt.NoPen)
    p.setBrush(QtGui.QColor(12, 10, 14, 215))
    p.drawEllipse(QPointF(86, 128), 28, 28)
    p.setBrush(QtGui.QColor("#f5f5f7"))
    p.drawRoundedRect(QRectF(72, 123, 28, 10), 4, 4)
    p.drawRoundedRect(QRectF(81, 114, 10, 28), 4, 4)

    # Dark button well + colored ABXY dots on right
    p.setBrush(QtGui.QColor(12, 10, 14, 215))
    p.drawEllipse(QPointF(170, 128), 28, 28)
    for name, dx, dy in (("y", 0, -14), ("x", -14, 0), ("b", 14, 0), ("a", 0, 14)):
        p.setBrush(QtGui.QColor(FACE[name]))
        p.drawEllipse(QPointF(170 + dx, 128 + dy), 6.2, 6.2)

    # Subtle white pulse node in the center
    p.setBrush(QtGui.QColor(255, 255, 255, 210))
    p.drawEllipse(QPointF(128, 128), 5.5, 5.5)

    p.end()
    return pm


def build_app_icon(sizes=(16, 24, 32, 48, 64, 128, 256)):
    """Build a multi-resolution QIcon so taskbar, titlebar, and tray get exact native sizes."""
    icon = QtGui.QIcon()
    for sz in sizes:
        icon.addPixmap(draw_icon(sz))
    return icon


# ---------------------------------------------------------------------------
# Reusable glass widgets
# ---------------------------------------------------------------------------
class GlassCard(QtWidgets.QFrame):
    """Translucent dark-glass card with subtle top specular gradient and 1px inner border."""

    def __init__(self, radius=RADIUS_CARD, glow_left=False, parent=None):
        super().__init__(parent)
        self._radius = radius
        self._glow_left = glow_left
        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QtGui.QPainterPath()
        path.addRoundedRect(r, self._radius, self._radius)

        # Simulated frosted glass gradient
        bg = QtGui.QLinearGradient(r.topLeft(), r.bottomRight())
        bg.setColorAt(0.0, QtGui.QColor(255, 255, 255, 17))
        bg.setColorAt(0.35, QtGui.QColor(24, 24, 30, 195))
        bg.setColorAt(1.0, QtGui.QColor(12, 12, 16, 225))
        p.fillPath(path, bg)

        if self._glow_left:
            rg = QtGui.QRadialGradient(QPointF(r.left() + 30, r.top() + 90), 120)
            rg.setColorAt(0.0, QtGui.QColor(255, 45, 61, 42))
            rg.setColorAt(1.0, QtGui.QColor(255, 45, 61, 0))
            p.fillPath(path, rg)

        # Crisp 1px top-lit inner border
        border = QtGui.QLinearGradient(r.topLeft(), r.bottomLeft())
        border.setColorAt(0.0, QtGui.QColor(255, 255, 255, 44))
        border.setColorAt(0.5, QtGui.QColor(255, 255, 255, 22))
        border.setColorAt(1.0, QtGui.QColor(255, 255, 255, 28))
        p.setPen(QtGui.QPen(border, 1.0))
        p.drawPath(path)


class GlassComboBox(QtWidgets.QComboBox):
    """Combo box with optional left icon, compact icon-only mode, and crisp vector chevron."""

    def __init__(self, left_icon=None, compact=False, parent=None):
        super().__init__(parent)
        self._left_icon = left_icon
        self._compact = compact
        self.setCursor(Qt.PointingHandCursor)
        if compact:
            self.setFixedWidth(28)
            self.view().setMinimumWidth(155)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        opt = QtWidgets.QStyleOptionComboBox()
        self.initStyleOption(opt)

        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        hovered = bool(opt.state & QtWidgets.QStyle.State_MouseOver)
        bg = QtGui.QLinearGradient(r.topLeft(), r.bottomLeft())
        bg.setColorAt(0.0, QtGui.QColor(255, 255, 255, 24 if hovered else 14))
        bg.setColorAt(1.0, QtGui.QColor(255, 255, 255, 12 if hovered else 6))
        p.setBrush(bg)
        p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 46 if hovered else 24), 1.0))
        p.drawRoundedRect(r, 12 if self._compact else RADIUS_BTN, 12 if self._compact else RADIUS_BTN)

        if self._compact:
            chev = _pixmap_icon(_ico_chevron, 13, TEXT if hovered else MUTED)
            p.drawPixmap(int((self.width() - 13) / 2), int((self.height() - 13) / 2), chev)
            return

        x_left = 10.0
        if self._left_icon is not None:
            pm = _pixmap_icon(self._left_icon, 13, MUTED)
            p.drawPixmap(int(x_left), int((self.height() - 13) / 2), pm)
            x_left += 18.0

        chev = _pixmap_icon(_ico_chevron, 12, MUTED)
        p.drawPixmap(int(self.width() - 19), int((self.height() - 12) / 2), chev)

        text_rect = QRectF(x_left, 0, max(10.0, self.width() - x_left - 21.0), self.height())
        p.setPen(QtGui.QColor(TEXT))
        p.setFont(self.font())
        elided = p.fontMetrics().elidedText(self.currentText(), Qt.ElideRight, int(text_rect.width()))
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, elided)


class NavButton(QtWidgets.QPushButton):
    """Sidebar navigation item with glowing red icon badge when active."""

    def __init__(self, label, icon_fn, parent=None):
        super().__init__(label, parent)
        self._icon_fn = icon_fn
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(38)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        checked = self.isChecked()
        hovered = self.underMouse()

        if checked:
            bg = QtGui.QLinearGradient(r.topLeft(), r.topRight())
            bg.setColorAt(0.0, QtGui.QColor(255, 45, 61, 46))
            bg.setColorAt(0.7, QtGui.QColor(255, 255, 255, 10))
            bg.setColorAt(1.0, QtGui.QColor(255, 255, 255, 6))
            p.setBrush(bg)
            p.setPen(QtGui.QPen(QtGui.QColor(255, 45, 61, 95), 1.0))
            p.drawRoundedRect(r, 15, 15)

            badge = QRectF(r.left() + 6, r.center().y() - 13, 26, 26)
            glow = QtGui.QRadialGradient(badge.center(), 20)
            glow.setColorAt(0.0, QtGui.QColor(255, 45, 61, 130))
            glow.setColorAt(1.0, QtGui.QColor(255, 45, 61, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(badge.center(), 20, 20)

            p.setBrush(QtGui.QColor(ACCENT))
            p.drawRoundedRect(badge, 9, 9)
            p.drawPixmap(int(badge.center().x() - 7.5), int(badge.center().y() - 7.5),
                         _pixmap_icon(self._icon_fn, 15, "#ffffff"))
        else:
            if hovered:
                p.setBrush(QtGui.QColor(255, 255, 255, 12))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(r, 15, 15)
            p.drawPixmap(int(r.left() + 11), int(r.center().y() - 8),
                         _pixmap_icon(self._icon_fn, 16, TEXT if hovered else MUTED))

        p.setPen(QtGui.QColor(TEXT if (checked or hovered) else MUTED))
        p.setFont(_ui_font(12, QtGui.QFont.DemiBold if checked else QtGui.QFont.Medium))
        p.drawText(QRectF(r.left() + 38, r.top(), r.width() - 42, r.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, self.text())


# ---------------------------------------------------------------------------
# Core Pulsar widgets (contract-preserved)
# ---------------------------------------------------------------------------
class ControllerView(QtWidgets.QWidget):
    """Paints a glossy dark-glass miniature of the phone layout from live state."""
    W, H = 520, 270

    def __init__(self, color):
        super().__init__()
        self.color = QtGui.QColor(color)
        self.buttons = self.lx = self.ly = 0
        self.connected = False
        self.cfg = {}
        self.setMinimumSize(280, 136)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

    def set_state(self, buttons, lx, ly):
        if (buttons, lx, ly) != (self.buttons, self.lx, self.ly):
            self.buttons, self.lx, self.ly = buttons, lx, ly
            self.update()

    def set_connected(self, on, cfg=None):
        self.connected = on
        self.cfg = cfg or {}
        if not on:
            self.buttons = self.lx = self.ly = 0
        self.update()

    def _on(self, name):
        return bool(self.buttons & BIT[name])

    def _paint_glow(self, p, center, radius, color, alpha):
        g = QtGui.QRadialGradient(center, radius)
        c0 = QtGui.QColor(color)
        c0.setAlpha(alpha)
        c1 = QtGui.QColor(color)
        c1.setAlpha(0)
        g.setColorAt(0.0, c0)
        g.setColorAt(1.0, c1)
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(center, radius, radius)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        k = min(self.width() / self.W, self.height() / self.H)
        p.translate((self.width() - self.W * k) / 2, (self.height() - self.H * k) / 2)
        p.scale(k, k)
        lefty = bool(self.cfg.get("lefty"))
        mx = (lambda x: self.W - x) if lefty else (lambda x: x)
        live = self.connected
        active_red = QtGui.QColor(ACCENT)

        # Soft ambient halo behind controller wells (painted directly for 60Hz+ smoothness)
        halo_alpha = 46 if live else 22
        for cx in (148, 372):
            self._paint_glow(p, QPointF(cx, 144), 135, QtGui.QColor("#ffffff"), halo_alpha)

        # Pill-shaped obsidian glass body
        body = QtGui.QPainterPath()
        body.addRoundedRect(QRectF(24, 28, 472, 228), 114, 114)
        bg = QtGui.QLinearGradient(0, 28, 0, 256)
        bg.setColorAt(0.0, QtGui.QColor(40, 42, 50, 240))
        bg.setColorAt(0.35, QtGui.QColor(20, 21, 26, 245))
        bg.setColorAt(1.0, QtGui.QColor(9, 9, 12, 250))
        p.fillPath(body, bg)

        # Specular rim highlight
        rim = QtGui.QLinearGradient(0, 28, 0, 256)
        rim.setColorAt(0.0, QtGui.QColor(255, 255, 255, 125 if live else 55))
        rim.setColorAt(0.5, QtGui.QColor(255, 255, 255, 36 if live else 18))
        rim.setColorAt(1.0, QtGui.QColor(255, 255, 255, 22 if live else 12))
        p.setPen(QtGui.QPen(rim, 2.0))
        p.drawPath(body)

        # Shoulders
        if self.cfg.get("shoulders"):
            for name, cx in (("l", mx(138)), ("r", mx(382))):
                on = self._on(name)
                r = QRectF(cx - 72, 6, 144, 20)
                if on:
                    self._paint_glow(p, QPointF(cx, 16), 44, active_red, 110)
                p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 80 if on else 32), 1.2))
                p.setBrush(active_red if on else QtGui.QColor(28, 29, 36, 230))
                p.drawRoundedRect(r, 9, 9)
                p.setPen(QtGui.QColor("#ffffff" if on else MUTED))
                p.setFont(_ui_font(10, QtGui.QFont.Bold))
                p.drawText(r, Qt.AlignCenter, name.upper())

        # Left and right recessed circular wells
        lc, rc = QPointF(mx(138), 142), QPointF(mx(382), 142)
        for c in (lc, rc):
            well = QtGui.QRadialGradient(c, 92)
            well.setColorAt(0.0, QtGui.QColor(5, 5, 8, 235))
            well.setColorAt(0.85, QtGui.QColor(11, 11, 15, 235))
            well.setColorAt(1.0, QtGui.QColor(26, 27, 34, 180))
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 20), 1.2))
            p.setBrush(well)
            p.drawEllipse(c, 88, 88)

        # Direction control (analog stick or D-pad)
        if self.cfg.get("stick") == "analog":
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 26), 1.6))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(lc, 62, 62)
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 16), 1.2))
            p.drawEllipse(lc, 48, 48)
            off = QPointF(self.lx / 127.0 * 34, self.ly / 127.0 * 34)
            knob = lc + off
            moving = bool(self.lx or self.ly)
            if moving:
                self._paint_glow(p, knob, 48, active_red, 125)
            kg = QtGui.QRadialGradient(knob - QPointF(9, 10), 42)
            kg.setColorAt(0.0, QtGui.QColor("#3c3f4a"))
            kg.setColorAt(0.6, QtGui.QColor("#1c1d24"))
            kg.setColorAt(1.0, QtGui.QColor("#0d0d11"))
            p.setBrush(kg)
            p.setPen(QtGui.QPen(active_red if moving else QtGui.QColor(255, 255, 255, 55), 2.5 if moving else 1.5))
            p.drawEllipse(knob, 31, 31)
            # Inner cap ring
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 26), 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(knob, 21, 21)
        else:
            arms = {
                "up": QRectF(-18, -62, 36, 46),
                "down": QRectF(-18, 16, 36, 46),
                "left": QRectF(-62, -18, 46, 36),
                "right": QRectF(16, -18, 46, 36),
            }
            for name, rect in arms.items():
                on = self._on(name)
                tr = rect.translated(lc)
                if on:
                    self._paint_glow(p, tr.center(), 36, active_red, 130)
                p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 90 if on else 34), 1.2))
                p.setBrush(active_red if on else QtGui.QColor("#262832"))
                p.drawRoundedRect(tr, 8, 8)
            p.setPen(Qt.NoPen)
            p.setBrush(QtGui.QColor("#22242d"))
            p.drawRect(QRectF(-19, -19, 38, 38).translated(lc))
            p.setBrush(QtGui.QColor("#16171e"))
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 28), 1.0))
            p.drawEllipse(lc, 10, 10)

        # Face buttons (Y yellow, X blue, B red, A green)
        for name, (dx, dy) in {"y": (0, -49), "x": (-49, 0), "b": (49, 0), "a": (0, 49)}.items():
            c = rc + QPointF(dx, dy)
            on = self._on(name)
            col = QtGui.QColor(FACE[name])
            self._paint_glow(p, c, 44 if on else 34, col, 135 if on else (42 if live else 16))
            if on:
                p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 220), 2.8))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(c, 29, 29)
            btn_g = QtGui.QRadialGradient(c - QPointF(7, 9), 34)
            btn_g.setColorAt(0.0, col.lighter(145 if on else 120))
            btn_g.setColorAt(0.55, col if on else col.darker(115))
            btn_g.setColorAt(1.0, col.darker(150 if on else 185))
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 110 if on else 55), 1.2))
            p.setBrush(btn_g)
            p.drawEllipse(c, 25, 25)
            p.setPen(QtGui.QColor("#ffffff"))
            p.setFont(_ui_font(15, QtGui.QFont.Bold))
            p.drawText(QRectF(c.x() - 25, c.y() - 25, 50, 50), Qt.AlignCenter, name.upper())

        # Select / Start tilted pills
        for name, x in (("select", 232), ("start", 288)):
            on = self._on(name)
            p.save()
            p.translate(x, 226)
            p.rotate(-22)
            if on:
                self._paint_glow(p, QPointF(0, 0), 26, active_red, 135)
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 85 if on else 28), 1.0))
            p.setBrush(active_red if on else QtGui.QColor("#1e2028"))
            p.drawRoundedRect(QRectF(-20, -6.5, 40, 13), 6.5, 6.5)
            p.restore()

        # Waiting / Reconnecting frosted glass overlay pill
        if not live:
            p.setPen(Qt.NoPen)
            p.setBrush(QtGui.QColor(5, 5, 8, 150))
            p.drawPath(body)
            pill = QRectF(146, 118, 228, 46)
            p.setBrush(QtGui.QColor(18, 19, 25, 232))
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 44), 1.2))
            p.drawRoundedRect(pill, 16, 16)
            pm = _pixmap_icon(_ico_phone, 17, TEXT)
            p.drawPixmap(int(pill.left() + 18), int(pill.center().y() - 8.5), pm)
            p.setPen(QtGui.QColor(TEXT))
            p.setFont(_ui_font(14, QtGui.QFont.DemiBold))
            p.drawText(QRectF(pill.left() + 40, pill.top(), pill.width() - 48, pill.height()),
                       Qt.AlignVCenter | Qt.AlignLeft, "Waiting for a phone")


class QrWidget(QtWidgets.QWidget):
    """QR code tile with white ambient halo, 4 corner brackets, and lobby-full dim overlay."""

    def __init__(self):
        super().__init__()
        self.text = ""
        self.dim_text = ""
        self.setMinimumSize(176, 176)
        self.setMaximumSize(244, 244)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return w

    def sizeHint(self):
        return QtCore.QSize(216, 216)

    def set_text(self, text):
        self.text = text
        self.update()

    def set_dim(self, text):
        self.dim_text = text
        self.update()

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        side = min(self.width(), self.height())
        ox = (self.width() - side) / 2.0
        oy = (self.height() - side) / 2.0

        # Soft white ambient glow behind QR tile
        center = QPointF(self.width() / 2.0, self.height() / 2.0)
        glow = QtGui.QRadialGradient(center, side * 0.56)
        glow.setColorAt(0.0, QtGui.QColor(255, 255, 255, 72))
        glow.setColorAt(0.65, QtGui.QColor(255, 255, 255, 28))
        glow.setColorAt(1.0, QtGui.QColor(255, 255, 255, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(center, side * 0.56, side * 0.56)

        # Corner brackets frame
        margin = side * 0.045
        b_rect = QRectF(ox + margin, oy + margin, side - 2 * margin, side - 2 * margin)
        arm = side * 0.12
        cr = 8.0
        p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 195), 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        # Top-left, Top-right, Bottom-left, Bottom-right brackets
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            cx = b_rect.left() if sx > 0 else b_rect.right()
            cy = b_rect.top() if sy > 0 else b_rect.bottom()
            path = QtGui.QPainterPath()
            path.moveTo(cx + sx * arm, cy)
            path.lineTo(cx + sx * cr, cy)
            path.quadTo(cx, cy, cx, cy + sy * cr)
            path.lineTo(cx, cy + sy * arm)
            p.drawPath(path)

        # White rounded QR tile
        inset = side * 0.105
        tile = QRectF(ox + inset, oy + inset, side - 2 * inset, side - 2 * inset)
        p.setPen(Qt.NoPen)
        p.setBrush(QtGui.QColor("#f5f5f7"))
        p.drawRoundedRect(tile, 16, 16)

        if self.text:
            m = [list(row) for row in segno.make(self.text, error="m", boost_error=False).matrix]
            n = len(m)
            pad = max(10.0, tile.width() * 0.068)
            cell = (tile.width() - 2 * pad) / n
            p.setBrush(QtGui.QColor("#09090d"))
            for y, row in enumerate(m):
                for x, v in enumerate(row):
                    if v:
                        p.drawRect(QRectF(tile.left() + pad + x * cell,
                                          tile.top() + pad + y * cell,
                                          cell + 0.55, cell + 0.55))

        if self.dim_text:
            p.setBrush(QtGui.QColor(10, 10, 14, 230))
            p.drawRoundedRect(tile, 16, 16)
            p.setPen(QtGui.QColor(TEXT))
            p.setFont(_ui_font(12, QtGui.QFont.DemiBold))
            p.drawText(tile.adjusted(14, 0, -14, 0), Qt.AlignCenter | Qt.TextWordWrap, self.dim_text)


class KeyMapDialog(QtWidgets.QDialog):
    LABELS = {"up": "Up", "down": "Down", "left": "Left", "right": "Right", "a": "A", "b": "B", "x": "X", "y": "Y",
              "l": "L shoulder", "r": "R shoulder", "start": "Start", "select": "Select"}

    def __init__(self, parent, slot, mapping, others):
        super().__init__(parent)
        self.setWindowTitle(f"Player {slot + 1} keys")
        self.others = others
        self.combos = {}
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)

        card = GlassCard(radius=18)
        cl = QtWidgets.QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        grid = QtWidgets.QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)
        for i, name in enumerate(BUTTONS):
            cb = GlassComboBox()
            cb.addItems(KEY_NAMES)
            cb.setCurrentText(mapping.get(name, KEY_NAMES[0]))
            cb.currentTextChanged.connect(self._check)
            lbl = QtWidgets.QLabel(self.LABELS[name])
            lbl.setObjectName("muted")
            grid.addWidget(lbl, i % 6, (i // 6) * 2)
            grid.addWidget(cb, i % 6, (i // 6) * 2 + 1)
            self.combos[name] = cb
        cl.addLayout(grid)
        lay.addWidget(card)

        self.warn = QtWidgets.QLabel("")
        self.warn.setStyleSheet(f"color: {ACCENT}; font-size: 12px;")
        self.warn.setWordWrap(True)
        lay.addWidget(self.warn)
        row = QtWidgets.QHBoxLayout()
        row.addStretch()
        cancel = QtWidgets.QPushButton("Cancel")
        save = QtWidgets.QPushButton("Save keys")
        save.setObjectName("primary")
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(save)
        lay.addLayout(row)
        self._check()

    def mapping(self):
        return {n: c.currentText() for n, c in self.combos.items()}

    def _check(self):
        m = self.mapping()
        vals = list(m.values())
        dup = sorted({v for v in vals if vals.count(v) > 1})
        clash = sorted(set(vals) & self.others)
        msg = []
        if dup:
            msg.append("Used twice on this pad: " + ", ".join(dup))
        if clash:
            msg.append("Also used by another player: " + ", ".join(clash))
        self.warn.setText("\n".join(msg))


class PlayerCard(GlassCard):
    preset_changed = pyqtSignal(int, str)
    edit_keys = pyqtSignal(int)
    buzz = pyqtSignal(int)
    kick = pyqtSignal(int)

    def __init__(self, slot, preset):
        super().__init__(radius=RADIUS_CARD)
        self.slot = slot
        color = SLOT_COLORS[slot % len(SLOT_COLORS)]
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(18, 13, 18, 13)
        lay.setSpacing(6)

        head = QtWidgets.QHBoxLayout()
        head.setSpacing(8)
        self.dot = QtWidgets.QLabel()
        self.dot.setFixedSize(10, 10)
        title = QtWidgets.QLabel(f"Player {slot + 1}")
        title.setObjectName("h1")
        self.dev_name = QtWidgets.QLabel("")
        self.dev_name.setObjectName("muted")
        self.status_ico = QtWidgets.QLabel()
        self.status_ico.setFixedSize(16, 16)
        self.status = QtWidgets.QLabel("Waiting for a phone...")
        self.status.setObjectName("muted")
        self.bars_ico = QtWidgets.QLabel()
        self.bars_ico.setFixedSize(14, 14)

        head.addWidget(self.dot)
        head.addWidget(title)
        head.addWidget(self.dev_name)
        head.addStretch()
        head.addWidget(self.status_ico)
        head.addWidget(self.status)
        head.addWidget(self.bars_ico)
        lay.addLayout(head)

        self.view = ControllerView(color)
        lay.addWidget(self.view, 1)

        row = QtWidgets.QHBoxLayout()
        row.setSpacing(6)
        self.btn_edit = QtWidgets.QPushButton("Edit keys")
        self.btn_edit.setObjectName("footerBtn")
        self.btn_edit.setIcon(_qicon(_ico_keyboard, 13, MUTED))
        self.btn_edit.setCursor(Qt.PointingHandCursor)
        self.btn_edit.clicked.connect(lambda: self.edit_keys.emit(self.slot))

        self.combo = GlassComboBox(left_icon=_ico_keyboard)
        self.combo.addItems(list(PRESETS) + ["Custom"])
        self.combo.setCurrentText(preset)
        self.combo.activated[str].connect(lambda n: self.preset_changed.emit(self.slot, n))
        self.combo.setToolTip("Which keyboard keys this player's buttons press")
        self.combo.setMinimumWidth(90)

        self.btn_buzz = QtWidgets.QPushButton("Buzz phone")
        self.btn_buzz.setObjectName("footerBtn")
        self.btn_buzz.setCursor(Qt.PointingHandCursor)
        self.btn_kick = QtWidgets.QPushButton("Disconnect")
        self.btn_kick.setObjectName("footerBtn")
        self.btn_kick.setCursor(Qt.PointingHandCursor)
        self.btn_buzz.clicked.connect(lambda: self.buzz.emit(self.slot))
        self.btn_kick.clicked.connect(lambda: self.kick.emit(self.slot))

        row.addWidget(self.btn_edit)
        row.addWidget(self.combo)
        row.addStretch()
        row.addWidget(self.btn_buzz)
        row.addWidget(self.btn_kick)
        lay.addLayout(row)
        self.set_info(None)

    def set_info(self, info):
        on = bool(info and info["connected"])
        self.btn_buzz.setEnabled(on)
        self.btn_kick.setEnabled(on)
        self.btn_buzz.setIcon(_qicon(_ico_buzz, 14, TEXT if on else DIM))
        self.btn_kick.setIcon(_qicon(_ico_unlink, 14, TEXT if on else DIM))

        if on:
            self.dot.setStyleSheet(
                f"background: {ACCENT}; border-radius: 5px; border: 1px solid rgba(255, 160, 170, 140);"
            )
            name = (info.get("name") or "").strip()
            self.dev_name.setText(f"· {name}" if name and name != "Phone" else "")
            self.status_ico.setPixmap(_pixmap_icon(_ico_wifi, 15, GREEN))
            rtt = info.get("rtt")
            self.status.setObjectName("ping")
            self.status.setText(f"{rtt} ms" if rtt is not None else "Connected")
            self.bars_ico.setPixmap(_pixmap_icon(_ico_bars, 13, GREEN))
            self.bars_ico.setVisible(True)
        else:
            self.dot.setStyleSheet(f"background: {DIM}; border-radius: 5px;")
            self.dev_name.setText("")
            self.status_ico.setPixmap(_pixmap_icon(_ico_clock, 14, MUTED))
            self.status.setObjectName("muted")
            self.status.setText("Reconnecting..." if (info and info.get("reserved")) else "Waiting for a phone...")
            self.bars_ico.setVisible(False)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.view.set_connected(on, info["cfg"] if info else {})


class Bridge(QtCore.QObject):
    """Thread-safe hop from the server thread / worker threads into Qt."""
    players = pyqtSignal(list)
    state = pyqtSignal(int, int, int, int)
    hotspot = pyqtSignal(str, bool, dict)


# ---------------------------------------------------------------------------
# Custom frameless title bar
# ---------------------------------------------------------------------------
class TitleBar(QtWidgets.QWidget):
    """Custom title bar with logo, drag-to-move, double-click maximize, and window controls."""

    def __init__(self, win):
        super().__init__(win)
        self._win = win
        self._drag_pos = None
        self.setFixedHeight(42)

        lay = QtWidgets.QHBoxLayout(self)
        lay.setContentsMargins(18, 8, 12, 2)
        lay.setSpacing(10)

        logo = QtWidgets.QLabel()
        logo.setPixmap(_pixmap_icon(_ico_logo, 22, ACCENT))
        logo.setFixedSize(22, 22)
        title = QtWidgets.QLabel("Pulsar")
        title.setFont(_ui_font(15, QtGui.QFont.DemiBold))

        self.btn_min = QtWidgets.QPushButton()
        self.btn_min.setObjectName("winBtn")
        self.btn_min.setFixedSize(34, 28)
        self.btn_min.setIcon(_qicon(_ico_win_min, 14, MUTED))
        self.btn_min.setToolTip("Minimize")
        self.btn_min.clicked.connect(win.showMinimized)

        self.btn_max = QtWidgets.QPushButton()
        self.btn_max.setObjectName("winBtn")
        self.btn_max.setFixedSize(34, 28)
        self.btn_max.setIcon(_qicon(_ico_win_max, 13, MUTED))
        self.btn_max.setToolTip("Maximize")
        self.btn_max.clicked.connect(win.toggle_maximize)

        self.btn_close = QtWidgets.QPushButton()
        self.btn_close.setObjectName("winCloseBtn")
        self.btn_close.setFixedSize(34, 28)
        self.btn_close.setIcon(_qicon(_ico_win_close, 13, MUTED))
        self.btn_close.setToolTip("Hide to tray")
        self.btn_close.clicked.connect(win.close)

        lay.addWidget(logo)
        lay.addWidget(title)
        lay.addStretch()
        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_max)
        lay.addWidget(self.btn_close)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not isinstance(self.childAt(e.pos()), QtWidgets.QAbstractButton):
            self._drag_pos = e.globalPos() - self._win.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e):
        if self._drag_pos is not None and (e.buttons() & Qt.LeftButton) and not self._win.isMaximized():
            self._win.move(e.globalPos() - self._drag_pos)
            e.accept()

    def mouseReleaseEvent(self, e):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and not isinstance(self.childAt(e.pos()), QtWidgets.QAbstractButton):
            self._win.toggle_maximize()
            e.accept()


# ---------------------------------------------------------------------------
# Main application window
# ---------------------------------------------------------------------------
class PulsarWindow(QtWidgets.QMainWindow):
    def __init__(self, config, server, bridge):
        super().__init__()
        self.cfg, self.server, self.bridge = config, server, bridge
        self.hotspot_on = False
        self.qr_mode = "app"
        self.connected_count = 0
        self._win_framed = False
        self._resize_edge = None
        self._resize_origin = None
        self._resize_geom = None

        self.setWindowTitle("Pulsar")
        self.setWindowIcon(build_app_icon())
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setMinimumSize(1000, 640)
        self.resize(1180, 700)
        self.setStyleSheet(QSS)

        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        outer = QtWidgets.QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.titlebar = TitleBar(self)
        outer.addWidget(self.titlebar)

        body = QtWidgets.QHBoxLayout()
        body.setContentsMargins(16, 6, 16, 8)
        body.setSpacing(16)
        outer.addLayout(body, 1)

        # ---- left sidebar
        sidebar = GlassCard(radius=RADIUS_CARD, glow_left=True)
        sidebar.setFixedWidth(116)
        s_lay = QtWidgets.QVBoxLayout(sidebar)
        s_lay.setContentsMargins(8, 14, 8, 12)
        s_lay.setSpacing(6)

        self._nav_group = QtWidgets.QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_items = []
        nav_defs = [
            ("Home", _ico_home),
            ("Settings", _ico_settings),
            ("About", _ico_info),
            ("Help", _ico_help),
        ]
        for idx, (label, ico_fn) in enumerate(nav_defs):
            btn = NavButton(label, ico_fn)
            btn.clicked.connect(lambda _=False, i=idx: self._select_page(i))
            self._nav_group.addButton(btn, idx)
            self._nav_items.append((btn, ico_fn))
            s_lay.addWidget(btn)

        s_lay.addStretch()
        crown = QtWidgets.QLabel()
        crown.setPixmap(_pixmap_icon(_ico_crown, 20, ACCENT))
        crown.setAlignment(Qt.AlignCenter)
        crown_glow = QtWidgets.QGraphicsDropShadowEffect(crown)
        crown_glow.setBlurRadius(14)
        crown_glow.setOffset(0, 0)
        crown_glow.setColor(QtGui.QColor(255, 45, 61, 130))
        crown.setGraphicsEffect(crown_glow)
        tagline = QtWidgets.QLabel("Play. Connect. Control.")
        tagline.setAlignment(Qt.AlignCenter)
        tagline.setStyleSheet(f"color: {MUTED}; font-size: 9px; font-weight: 500;")
        s_lay.addWidget(crown)
        s_lay.addSpacing(2)
        s_lay.addWidget(tagline)
        body.addWidget(sidebar)

        # ---- main stacked area + bottom info bar
        content_col = QtWidgets.QVBoxLayout()
        content_col.setSpacing(10)
        body.addLayout(content_col, 1)

        self.stack = QtWidgets.QStackedWidget()
        content_col.addWidget(self.stack, 1)

        self.stack.addWidget(self._build_home_page())
        self.stack.addWidget(self._build_settings_page())
        self.stack.addWidget(self._build_about_page())
        self.stack.addWidget(self._build_help_page())

        # Bottom info bar
        foot_row = QtWidgets.QHBoxLayout()
        foot_row.setContentsMargins(0, 0, 0, 6)
        foot_row.setSpacing(7)
        foot_row.addStretch()
        foot_ico = QtWidgets.QLabel()
        foot_ico.setPixmap(_pixmap_icon(_ico_info, 15, MUTED))
        foot = QtWidgets.QLabel(
            "Pulsar works best with a stable Wi-Fi connection. Make sure both devices are on the same network."
        )
        foot.setObjectName("muted")
        foot_row.addWidget(foot_ico)
        foot_row.addWidget(foot)
        foot_row.addStretch()
        content_col.addLayout(foot_row)

        self._select_page(0)
        self.bridge.players.connect(self.on_players)
        self.bridge.state.connect(self.on_state)
        self.bridge.hotspot.connect(self.on_hotspot_result)
        self.refresh_networks()
        self.set_qr_mode("app")
        self.on_players([p.snapshot() for p in self.server.players])
        threading.Thread(target=lambda: self.bridge.hotspot.emit("status", *hotspot.status()), daemon=True).start()

    # ---------- page builders ----------
    def _build_home_page(self):
        page = QtWidgets.QWidget()
        outer = QtWidgets.QHBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(16)

        # ---- center card: Scan to play
        center = GlassCard(radius=RADIUS_CARD)
        center.setMinimumWidth(366)
        center.setMaximumWidth(450)
        ll = QtWidgets.QVBoxLayout(center)
        ll.setContentsMargins(18, 16, 18, 16)
        ll.setSpacing(8)

        # Header + segmented toggle
        hdr = QtWidgets.QHBoxLayout()
        hdr.setSpacing(10)
        radar_badge = QtWidgets.QLabel()
        radar_badge.setFixedSize(32, 32)
        radar_badge.setAlignment(Qt.AlignCenter)
        radar_badge.setPixmap(_pixmap_icon(_ico_radar, 24, ACCENT))

        title_col = QtWidgets.QVBoxLayout()
        title_col.setSpacing(1)
        t = QtWidgets.QLabel("Scan to play")
        t.setObjectName("h1")
        sub = QtWidgets.QLabel("Join with your phone camera")
        sub.setObjectName("caption")
        title_col.addWidget(t)
        title_col.addWidget(sub)

        self.seg_holder = QtWidgets.QFrame()
        self.seg_holder.setObjectName("segWrap")
        self.seg = QtWidgets.QHBoxLayout(self.seg_holder)
        self.seg.setContentsMargins(3, 3, 3, 3)
        self.seg.setSpacing(3)
        self.btn_wifi = QtWidgets.QPushButton("Join Wi-Fi")
        self.btn_app = QtWidgets.QPushButton("Open controller")
        self.btn_wifi.setToolTip("Step 1: Join the PC's hotspot Wi-Fi")
        self.btn_app.setToolTip("Step 2: Open the controller in your phone browser")
        for b, m, ico in (
            (self.btn_wifi, "wifi", _ico_wifi),
            (self.btn_app, "app", _ico_pad),
        ):
            b.setObjectName("segBtn")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(_qicon(ico, 13, TEXT))
            b.clicked.connect(lambda _=False, mode=m: self.set_qr_mode(mode))
            self.seg.addWidget(b)

        hdr.addWidget(radar_badge)
        hdr.addLayout(title_col, 1)
        hdr.addWidget(self.seg_holder)
        ll.addLayout(hdr)

        ll.addStretch(1)
        self.qr = QrWidget()
        ll.addWidget(self.qr, 0, Qt.AlignHCenter)

        # Caption under QR
        hint_row = QtWidgets.QHBoxLayout()
        hint_row.setSpacing(6)
        hint_row.setAlignment(Qt.AlignCenter)
        phone_ico = QtWidgets.QLabel()
        phone_ico.setPixmap(_pixmap_icon(_ico_phone, 14, MUTED))
        self.hint = QtWidgets.QLabel("Scan this QR code on your phone to connect")
        self.hint.setObjectName("caption")
        self.hint.setWordWrap(True)
        self.hint.setMinimumWidth(250)
        self.hint.setAlignment(Qt.AlignCenter)
        hint_row.addWidget(phone_ico)
        hint_row.addWidget(self.hint)
        ll.addLayout(hint_row)

        # Glass pill row: wifi icon + address + compact network picker + Copy link
        addr_pill = QtWidgets.QFrame()
        addr_pill.setObjectName("glassPill")
        addr_lay = QtWidgets.QHBoxLayout(addr_pill)
        addr_lay.setContentsMargins(12, 5, 6, 5)
        addr_lay.setSpacing(8)
        wifi_ico = QtWidgets.QLabel()
        wifi_ico.setPixmap(_pixmap_icon(_ico_wifi, 16, TEXT))
        self.url = QtWidgets.QLabel("")
        self.url.setObjectName("url")
        self.url.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.net = GlassComboBox(compact=True)
        self.net.setToolTip("Network address the phone should use")
        self.net.activated.connect(lambda _i: self.refresh_qr())
        copy = QtWidgets.QPushButton("Copy link")
        copy.setObjectName("footerBtn")
        copy.setIcon(_qicon(_ico_copy, 13, TEXT))
        copy.setCursor(Qt.PointingHandCursor)
        copy.clicked.connect(lambda: QtWidgets.QApplication.clipboard().setText(self.current_url()))
        addr_lay.addWidget(wifi_ico)
        addr_lay.addWidget(self.url, 1)
        addr_lay.addWidget(self.net)
        addr_lay.addWidget(copy)
        ll.addWidget(addr_pill)

        # OR divider
        or_row = QtWidgets.QHBoxLayout()
        or_row.setSpacing(10)
        l_line = QtWidgets.QFrame()
        l_line.setFixedHeight(1)
        l_line.setStyleSheet("background: rgba(255, 255, 255, 22);")
        r_line = QtWidgets.QFrame()
        r_line.setFixedHeight(1)
        r_line.setStyleSheet("background: rgba(255, 255, 255, 22);")
        or_lbl = QtWidgets.QLabel("OR")
        or_lbl.setStyleSheet(f"color: {MUTED}; font-size: 10px; font-weight: 700; letter-spacing: 1px;")
        or_row.addWidget(l_line, 1)
        or_row.addWidget(or_lbl)
        or_row.addWidget(r_line, 1)
        ll.addLayout(or_row)

        # Hotspot section
        hs_hdr = QtWidgets.QHBoxLayout()
        hs_hdr.setSpacing(10)
        hs_ico = QtWidgets.QLabel()
        hs_ico.setPixmap(_pixmap_icon(_ico_hotspot, 22, ACCENT))
        hs_ico.setFixedSize(26, 26)
        hs_txt = QtWidgets.QVBoxLayout()
        hs_txt.setSpacing(1)
        h = QtWidgets.QLabel("No router? Host a hotspot")
        h.setObjectName("h2")
        self.hs_info = QtWidgets.QLabel("Turn on mobile hotspot and connect your phone.")
        self.hs_info.setObjectName("caption")
        self.hs_info.setWordWrap(True)
        hs_txt.addWidget(h)
        hs_txt.addWidget(self.hs_info)
        hs_hdr.addWidget(hs_ico, 0, Qt.AlignTop)
        hs_hdr.addLayout(hs_txt, 1)
        ll.addLayout(hs_hdr)

        self.hs_btn = QtWidgets.QPushButton("Start hotspot")
        self.hs_btn.setCursor(Qt.PointingHandCursor)
        self.hs_btn.setMinimumHeight(36)
        self.hs_btn.clicked.connect(self.toggle_hotspot)
        ll.addWidget(self.hs_btn)

        reset = QtWidgets.QPushButton("Reset pairing")
        reset.setIcon(_qicon(_ico_refresh, 14, TEXT))
        reset.setCursor(Qt.PointingHandCursor)
        reset.setMinimumHeight(36)
        reset.setToolTip("Creates a new code. Phones that paired before will need to scan again.")
        reset.clicked.connect(self.reset_pairing)
        ll.addWidget(reset)
        ll.addStretch(1)

        outer.addWidget(center, 0)

        # ---- right column: player cards
        right = QtWidgets.QVBoxLayout()
        right.setSpacing(14)
        self.cards = []
        for i in range(len(self.server.players)):
            names = self.cfg["keymaps"]
            preset = "Custom" if str(i) in self.cfg["custom_maps"] else (names[i] if i < len(names) else "Arrows")
            c = PlayerCard(i, preset)
            c.preset_changed.connect(self.on_preset)
            c.edit_keys.connect(self.on_edit_keys)
            c.buzz.connect(lambda s: self.server.buzz(s))
            c.kick.connect(lambda s: self.server.kick(s))
            self.cards.append(c)
            right.addWidget(c, 1)
        outer.addLayout(right, 1)
        return page

    def _build_settings_page(self):
        page = GlassCard(radius=RADIUS_CARD)
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(14)

        title = QtWidgets.QLabel("Settings")
        title.setObjectName("h1")
        sub = QtWidgets.QLabel("Configure your mobile hotspot credentials and pairing security.")
        sub.setObjectName("muted")
        lay.addWidget(title)
        lay.addWidget(sub)

        form = QtWidgets.QFormLayout()
        form.setSpacing(12)
        hs = self.cfg["hotspot"]
        self._set_ssid = QtWidgets.QLineEdit(hs.get("ssid", "Pulsar"))
        self._set_ssid.setMaximumWidth(320)
        self._set_pass = QtWidgets.QLineEdit(hs.get("password", ""))
        self._set_pass.setMaximumWidth(320)
        form.addRow(QtWidgets.QLabel("Hotspot name (SSID)"), self._set_ssid)
        form.addRow(QtWidgets.QLabel("Hotspot password"), self._set_pass)
        lay.addLayout(form)

        btns = QtWidgets.QHBoxLayout()
        btns.setSpacing(10)
        save_btn = QtWidgets.QPushButton("Save hotspot settings")
        save_btn.setObjectName("primary")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.clicked.connect(self._save_hotspot_settings)

        reset_btn = QtWidgets.QPushButton("Reset pairing")
        reset_btn.setIcon(_qicon(_ico_refresh, 14, TEXT))
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.clicked.connect(self.reset_pairing)

        self._set_saved_lbl = QtWidgets.QLabel("")
        self._set_saved_lbl.setObjectName("muted")
        btns.addWidget(save_btn)
        btns.addWidget(reset_btn)
        btns.addWidget(self._set_saved_lbl)
        btns.addStretch()
        lay.addLayout(btns)
        lay.addStretch()
        return page

    def _save_hotspot_settings(self):
        ssid = self._set_ssid.text().strip() or "Pulsar"
        pw = self._set_pass.text().strip()
        self.cfg["hotspot"]["ssid"] = ssid
        if pw:
            self.cfg["hotspot"]["password"] = pw
        self.cfg.save()
        self.refresh_qr()
        self._set_saved_lbl.setText("Saved.")

    def _build_about_page(self):
        page = GlassCard(radius=RADIUS_CARD)
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(10)
        title = QtWidgets.QLabel("About Pulsar")
        title.setObjectName("h1")
        body = QtWidgets.QLabel(
            "Pulsar turns any phone on your Wi-Fi or Windows Mobile Hotspot into a zero-install, "
            "low-latency game controller.\n\n"
            "• Instant browser controller — no app store install required.\n"
            "• Hardware scancode input for games, emulators, and browsers.\n"
            "• Per-player key presets and custom key mapping.\n\n"
            "Play. Connect. Control."
        )
        body.setObjectName("muted")
        body.setWordWrap(True)
        lay.addWidget(title)
        lay.addWidget(body)
        lay.addStretch()
        return page

    def _build_help_page(self):
        page = GlassCard(radius=RADIUS_CARD)
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(10)
        title = QtWidgets.QLabel("Help & Tips")
        title.setObjectName("h1")
        body = QtWidgets.QLabel(
            "1. Scan the QR code on the Home tab with your phone camera.\n"
            "2. Both devices must be on the same Wi-Fi network, or turn on Mobile Hotspot from the Home tab.\n"
            "3. Pulsar types into whichever window is in front — click your game window, then play.\n"
            "4. Use the dropdown on each player card to switch between Arrows, WASD, IJKL, or Custom keys.\n"
            "5. Closing the window minimizes Pulsar to the system tray; right-click the tray icon to Quit."
        )
        body.setObjectName("muted")
        body.setWordWrap(True)
        lay.addWidget(title)
        lay.addWidget(body)
        lay.addStretch()
        return page

    def _select_page(self, index):
        self.stack.setCurrentIndex(index)
        for i, (btn, _ico_fn) in enumerate(self._nav_items):
            btn.setChecked(i == index)
            btn.update()

    # ---------- custom paint & frameless Windows snap/resize ----------
    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        r = self.rect()
        bg = QtGui.QRadialGradient(QPointF(r.width() * 0.5, r.height() * 0.42), max(r.width(), r.height()) * 0.72)
        bg.setColorAt(0.0, QtGui.QColor("#141418"))
        bg.setColorAt(0.55, QtGui.QColor(BG_MID))
        bg.setColorAt(1.0, QtGui.QColor(BG_DEEP))
        p.fillRect(r, bg)

        # Subtle crimson ambient glow under sidebar top & center card
        for cx, cy, rad, alpha in ((82, 175, 190, 26), (340, 220, 260, 14)):
            rg = QtGui.QRadialGradient(QPointF(cx, cy), rad)
            rg.setColorAt(0.0, QtGui.QColor(255, 45, 61, alpha))
            rg.setColorAt(1.0, QtGui.QColor(255, 45, 61, 0))
            p.fillRect(r, rg)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def showEvent(self, e):
        super().showEvent(e)
        if sys.platform == "win32" and not self._win_framed:
            self._win_framed = True
            try:
                hwnd = int(self.winId())
                user32 = ctypes.windll.user32
                GWL_STYLE = -16
                WS_THICKFRAME = 0x00040000
                WS_MAXIMIZEBOX = 0x00010000
                WS_MINIMIZEBOX = 0x00020000
                WS_CAPTION = 0x00C00000
                style = user32.GetWindowLongW(hwnd, GWL_STYLE)
                user32.SetWindowLongW(hwnd, GWL_STYLE, style | WS_THICKFRAME | WS_MAXIMIZEBOX | WS_MINIMIZEBOX | WS_CAPTION)
            except Exception:
                pass

    def nativeEvent(self, eventType, message):
        if sys.platform == "win32" and eventType == b"windows_generic_MSG":
            try:
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == 0x0083 and msg.wParam:  # WM_NCCALCSIZE: remove native frame while keeping snap
                    if ctypes.windll.user32.IsZoomed(msg.hWnd):
                        class _NCCALCSIZE_PARAMS(ctypes.Structure):
                            _fields_ = [("rgrc", wintypes.RECT * 3), ("lppos", ctypes.c_void_p)]
                        params = _NCCALCSIZE_PARAMS.from_address(msg.lParam)
                        pad = ctypes.windll.user32.GetSystemMetrics(33) + ctypes.windll.user32.GetSystemMetrics(92)
                        params.rgrc[0].left += pad
                        params.rgrc[0].top += pad
                        params.rgrc[0].right -= pad
                        params.rgrc[0].bottom -= pad
                    return True, 0
                if msg.message == 0x0084:  # WM_NCHITTEST: native resize edges & caption snap
                    gx = ctypes.c_short(msg.lParam & 0xFFFF).value
                    gy = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
                    dpr = self.devicePixelRatioF()
                    lx = gx / dpr
                    ly = gy / dpr
                    pos = self.mapFromGlobal(QtCore.QPoint(int(round(lx)), int(round(ly))))
                    w, h = self.width(), self.height()
                    m = 6
                    if not self.isMaximized():
                        left = pos.x() < m
                        right = pos.x() >= w - m
                        top = pos.y() < m
                        bottom = pos.y() >= h - m
                        if top and left:
                            return True, 13
                        if top and right:
                            return True, 14
                        if bottom and left:
                            return True, 16
                        if bottom and right:
                            return True, 17
                        if left:
                            return True, 10
                        if right:
                            return True, 11
                        if top:
                            return True, 12
                        if bottom:
                            return True, 15
                    tb_pos = self.titlebar.mapFromParent(pos)
                    if self.titlebar.rect().contains(tb_pos):
                        if not isinstance(self.titlebar.childAt(tb_pos), QtWidgets.QAbstractButton):
                            return True, 2  # HTCAPTION
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    # ---------- pairing ----------
    def refresh_networks(self, prefer=None):
        ips = local_ips()
        if self.hotspot_on and hotspot.HOTSPOT_IP not in ips:
            ips.insert(0, hotspot.HOTSPOT_IP)
        if self.hotspot_on:
            prefer = hotspot.HOTSPOT_IP
        cur = prefer or (self.net.currentText() if self.net.count() else None)
        self.net.clear()
        self.net.addItems(ips)
        if cur in ips:
            self.net.setCurrentText(cur)

    def current_url(self):
        ip = self.net.currentText() or "127.0.0.1"
        return f"http://{ip}:{self.server.port}/?k={self.cfg['token']}"

    def set_qr_mode(self, mode):
        self.qr_mode = mode if (mode == "app" or self.hotspot_on) else "app"
        self.btn_wifi.setChecked(self.qr_mode == "wifi")
        self.btn_app.setChecked(self.qr_mode == "app")
        self.seg_holder.setVisible(self.hotspot_on)
        self.refresh_qr()

    def refresh_qr(self):
        hs = self.cfg["hotspot"]
        if self.qr_mode == "wifi":
            self.qr.set_text(hotspot.wifi_qr_payload(hs["ssid"], hs["password"]))
            self.hint.setText(f"Point your camera here to join “{hs['ssid']}”, then switch to Open controller.")
            self.url.setText(f"Password: {hs['password']}")
        else:
            self.qr.set_text(self.current_url())
            self.hint.setText("Scan this QR code on your phone to connect")
            self.url.setText(self.current_url().split("?")[0].replace("http://", "").rstrip("/"))
        full = self.connected_count >= len(self.server.players)
        self.qr.set_dim(f"{self.connected_count} of {len(self.server.players)} players connected.\n"
                        "Disconnect one to add another." if full and self.qr_mode == "app" else "")

    def reset_pairing(self):
        self.cfg.reset_token()
        self.refresh_qr()

    # ---------- hotspot ----------
    def toggle_hotspot(self):
        self.hs_btn.setEnabled(False)
        self.hs_btn.setIcon(QtGui.QIcon())
        self.hs_btn.setText("Working…")
        hs = self.cfg["hotspot"]
        if self.hotspot_on:
            fn, tag = hotspot.stop, "stop"
        else:
            fn, tag = (lambda: hotspot.start(hs["ssid"], hs["password"])), "start"
        threading.Thread(target=lambda: self.bridge.hotspot.emit(tag, *fn()), daemon=True).start()

    def _sync_hotspot_btn(self):
        if self.hotspot_on:
            self.hs_btn.setText("Stop hotspot")
            self.hs_btn.setIcon(_qicon(_ico_stop_square, 14, ACCENT))
        else:
            self.hs_btn.setText("Start hotspot")
            self.hs_btn.setIcon(_qicon(_ico_hotspot, 14, TEXT))

    def on_hotspot_result(self, tag, ok, data):
        self.hs_btn.setEnabled(True)
        if tag == "status" and not ok:
            self._sync_hotspot_btn()
            return
        if not ok:
            self.hs_info.setText(data.get("error", "Could not change the hotspot."))
            self._sync_hotspot_btn()
            return
        self.hotspot_on = bool(data.get("on"))
        if self.hotspot_on and data.get("ssid"):
            self.cfg["hotspot"]["ssid"] = data["ssid"]
            if data.get("password"):
                self.cfg["hotspot"]["password"] = data["password"]
            self.cfg.save()
            self._set_ssid.setText(self.cfg["hotspot"]["ssid"])
            self._set_pass.setText(self.cfg["hotspot"]["password"])
        self._sync_hotspot_btn()
        self.hs_info.setText(f"Hotspot “{self.cfg['hotspot']['ssid']}” is on. Scan Join Wi-Fi, then Open controller."
                             if self.hotspot_on else
                             "Turn on mobile hotspot and connect your phone.")
        self.refresh_networks()
        self.set_qr_mode("wifi" if self.hotspot_on and self.connected_count == 0 else "app")

    # ---------- players ----------
    def on_players(self, snaps):
        self.connected_count = sum(1 for s in snaps if s["connected"])
        for card, s in zip(self.cards, snaps):
            card.set_info(s)
        if self.hotspot_on and self.connected_count and self.qr_mode == "wifi":
            self.set_qr_mode("app")
        else:
            self.refresh_qr()
        self.statusBar().hide()

    def on_state(self, slot, buttons, lx, ly):
        if slot < len(self.cards):
            self.cards[slot].view.set_state(buttons, lx, ly)

    def on_preset(self, slot, name):
        if name == "Custom":
            self.on_edit_keys(slot)
            return
        self.cfg.set_preset(slot, name)
        self.server.set_keymap(slot, self.cfg.keymap(slot))

    def on_edit_keys(self, slot):
        others = set()
        for i in range(len(self.server.players)):
            if i != slot:
                others |= set(self.cfg.keymap(i).values())
        dlg = KeyMapDialog(self, slot, self.cfg.keymap(slot), others)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self.cfg.set_custom(slot, dlg.mapping())
            self.server.set_keymap(slot, self.cfg.keymap(slot))
            self.cards[slot].combo.setCurrentText("Custom")
        else:
            names = self.cfg["keymaps"]
            self.cards[slot].combo.setCurrentText("Custom" if str(slot) in self.cfg["custom_maps"] else names[slot])

    # ---------- window / tray ----------
    def closeEvent(self, e):
        if getattr(self, "tray", None) and self.tray.isVisible() and not getattr(self, "quitting", False):
            e.ignore()
            self.hide()
            if not getattr(self, "_told", False):
                self._told = True
                self.tray.showMessage("Pulsar is still running", "Open it from the tray icon. Quit from there too.",
                                      QtWidgets.QSystemTrayIcon.Information, 4000)
        else:
            e.accept()
