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



class Bridge(QtCore.QObject):
    """Thread-safe hop from the server thread / worker threads into Qt."""
    players = pyqtSignal(list)
    state = pyqtSignal(int, int, int, int)
    hotspot = pyqtSignal(str, bool, dict)

