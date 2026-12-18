"""Persistent settings stored in %APPDATA%/Pulsar/config.json."""
import copy
import json
import os
import secrets
import sys

APP_NAME = "Pulsar"
BUTTONS = ["up", "down", "left", "right", "a", "b", "x", "y", "l", "r", "start", "select"]
BIT = {name: 1 << i for i, name in enumerate(BUTTONS)}

PRESETS = {
    "Arrows": {"up": "up", "down": "down", "left": "left", "right": "right",
               "a": "space", "b": "shift", "x": "z", "y": "x", "l": "c", "r": "v",
               "start": "enter", "select": "esc"},
    "WASD": {"up": "w", "down": "s", "left": "a", "right": "d",
             "a": "f", "b": "g", "x": "r", "y": "t", "l": "q", "r": "e",
             "start": "tab", "select": "backspace"},
    "IJKL": {"up": "i", "down": "k", "left": "j", "right": "l",
             "a": "n", "b": "m", "x": "u", "y": "o", "l": "7", "r": "9",
             "start": "8", "select": "0"},
}

DEFAULTS = {
    "port": 7878,
    "max_players": 2,          # raise later: slots, UI and keymaps are all sized from this
    "token": "",
    "keymaps": ["Arrows", "WASD"],      # preset name per slot, or a dict for custom maps
    "custom_maps": {},                  # slot index (str) -> full keymap dict
    "hotspot": {"ssid": "Pulsar", "password": ""},
    "reserve_seconds": 30,
}


def config_dir():
    base = os.environ.get("APPDATA") if sys.platform == "win32" else None
    base = base or os.path.expanduser("~/.config")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


class Config:
    def __init__(self, path=None):
        self.path = path or os.path.join(config_dir(), "config.json")
        self.data = copy.deepcopy(DEFAULTS)
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                self._merge(json.load(f))
        except (OSError, ValueError):
            pass
        if not self.data["token"]:
            self.data["token"] = secrets.token_urlsafe(6)
        if not self.data["hotspot"].get("password"):
            self.data["hotspot"]["password"] = secrets.token_hex(4)
        self.save()

    def _merge(self, incoming):
        for k, v in incoming.items():
            if k in self.data and isinstance(self.data[k], dict) and isinstance(v, dict):
                self.data[k].update(v)
            elif k in self.data:
                self.data[k] = v

    def save(self):
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def __getitem__(self, k):
        return self.data[k]

    def __setitem__(self, k, v):
        self.data[k] = v

    def keymap(self, slot):
        custom = self.data["custom_maps"].get(str(slot))
        if isinstance(custom, dict):
            return {**PRESETS["Arrows"], **custom}
        names = self.data["keymaps"]
        name = names[slot] if slot < len(names) else list(PRESETS)[slot % len(PRESETS)]
        return dict(PRESETS.get(name, PRESETS["Arrows"]))

    def set_preset(self, slot, name):
        self.data["custom_maps"].pop(str(slot), None)
        names = self.data["keymaps"]
        while len(names) <= slot:
            names.append("Arrows")
        names[slot] = name
        self.save()

    def set_custom(self, slot, mapping):
        self.data["custom_maps"][str(slot)] = dict(mapping)
        self.save()

    def reset_token(self):
        self.data["token"] = secrets.token_urlsafe(6)
        self.save()
