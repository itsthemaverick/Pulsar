"""Pulsar key injector.

Windows: SendInput with hardware scancodes (works in DirectInput/RawInput games,
emulators and browsers). Other platforms: no-op logger so the rest of the app
can be developed and tested anywhere.
"""
import sys
import threading

IS_WIN = sys.platform == "win32"

# name -> (set-1 scancode, extended?)
KEYS = {}
for _row, _start in (("qwertyuiop", 0x10), ("asdfghjkl", 0x1E), ("zxcvbnm", 0x2C)):
    for _i, _c in enumerate(_row):
        KEYS[_c] = (_start + _i, False)
for _i, _c in enumerate("1234567890"):
    KEYS[_c] = (0x02 + _i, False)
KEYS.update({
    "esc": (0x01, False), "tab": (0x0F, False), "enter": (0x1C, False),
    "space": (0x39, False), "backspace": (0x0E, False),
    "shift": (0x2A, False), "ctrl": (0x1D, False), "alt": (0x38, False),
    "up": (0x48, True), "down": (0x50, True),
    "left": (0x4B, True), "right": (0x4D, True),
})
KEY_NAMES = sorted(KEYS, key=lambda k: (len(k) > 1, k))

if IS_WIN:
    import ctypes
    from ctypes import wintypes  # noqa: F401

    ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ULONG_PTR)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long),
                    ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
                    ("time", ctypes.c_ulong), ("dwExtraInfo", ULONG_PTR)]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", ctypes.c_ulong), ("wParamL", ctypes.c_ushort),
                    ("wParamH", ctypes.c_ushort)]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("u", _INPUT_UNION)]

    _EXT, _UP, _SCAN = 0x0001, 0x0002, 0x0008
    _SendInput = ctypes.windll.user32.SendInput


class Injector:
    """Holds keys down/up. Safe to call from any thread."""

    def __init__(self, dry_run=False):
        self.dry_run = dry_run or not IS_WIN
        self.held = set()
        self._lock = threading.Lock()

    def _send(self, events):
        """events: list of (key_name, is_down)."""
        if not events:
            return
        if self.dry_run:
            for k, d in events:
                print(f"[inject] {'down' if d else 'up  '} {k}")
            return
        arr = (INPUT * len(events))()
        for i, (name, down) in enumerate(events):
            scan, ext = KEYS[name]
            flags = _SCAN | (_EXT if ext else 0) | (0 if down else _UP)
            arr[i].type = 1
            arr[i].u.ki = KEYBDINPUT(0, scan, flags, 0, 0)
        _SendInput(len(events), arr, ctypes.sizeof(INPUT))

    def set_keys(self, desired):
        """Make the OS-held key set equal `desired` (releases first, then presses)."""
        desired = {k for k in desired if k in KEYS}
        with self._lock:
            ups = [(k, False) for k in self.held - desired]
            downs = [(k, True) for k in desired - self.held]
            if ups or downs:
                self._send(ups + downs)
                self.held = desired

    def release_all(self):
        self.set_keys(set())
