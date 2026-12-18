"""Builds multi-resolution icon.ico and icon.png for the app and installer.

Run once (also invoked by build.bat):
    py -3 make_icon.py
"""
import io
import struct
import sys

from PyQt5 import QtCore, QtGui, QtWidgets
from gui import draw_icon

ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def _encode_dib(pixmap: QtGui.QPixmap) -> bytes:
    """Encode a QPixmap as a 32-bit BGRA DIB + 1-bpp AND mask for ICO frames < 256px."""
    img = pixmap.toImage().convertToFormat(QtGui.QImage.Format_ARGB32)
    w, h = img.width(), img.height()

    header = struct.pack(
        "<IIIHHIIIIII",
        40,      # biSize
        w,       # biWidth
        h * 2,   # biHeight (XOR + AND mask)
        1,       # biPlanes
        32,      # biBitCount
        0,       # biCompression (BI_RGB)
        0,       # biSizeImage
        0, 0, 0, 0,
    )

    xor_rows = []
    and_rows = []
    and_stride = ((w + 31) // 32) * 4
    row_bytes = w * 4

    for y in range(h - 1, -1, -1):
        ptr = img.constScanLine(y)
        ptr.setsize(row_bytes)
        raw = bytes(ptr)
        xor_rows.append(raw)

        mask = bytearray(and_stride)
        for x in range(w):
            if raw[x * 4 + 3] == 0:
                mask[x >> 3] |= 0x80 >> (x & 7)
        and_rows.append(bytes(mask))

    return header + b"".join(xor_rows) + b"".join(and_rows)


def _encode_png(pixmap: QtGui.QPixmap) -> bytes:
    buf = QtCore.QBuffer()
    buf.open(QtCore.QIODevice.WriteOnly)
    pixmap.save(buf, "PNG")
    data = bytes(buf.data())
    buf.close()
    return data


def build_ico(sizes=ICO_SIZES) -> bytes:
    frames = []
    for sz in sizes:
        pm = draw_icon(sz)
        payload = _encode_png(pm) if sz >= 256 else _encode_dib(pm)
        frames.append((sz, payload))

    out = io.BytesIO()
    out.write(struct.pack("<HHH", 0, 1, len(frames)))
    offset = 6 + 16 * len(frames)
    for sz, payload in frames:
        dim = 0 if sz >= 256 else sz
        out.write(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(payload), offset))
        offset += len(payload)
    for _, payload in frames:
        out.write(payload)
    return out.getvalue()


def main():
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    _app = QtWidgets.QApplication(sys.argv)

    ok_png = draw_icon(256).save("icon.png", "PNG")
    ico_bytes = build_ico()
    with open("icon.ico", "wb") as f:
        f.write(ico_bytes)

    print(f"icon.png {'written' if ok_png else 'FAILED'}; "
          f"icon.ico written ({len(ICO_SIZES)} sizes: {ICO_SIZES}, {len(ico_bytes)} bytes)")


if __name__ == "__main__":
    main()
