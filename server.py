"""Pulsar server: one aiohttp port serves the controller page and a WebSocket.

Wire protocol (phone -> PC)
  binary, 5 bytes : <u8 0x01><u16 buttons LE><i8 lx><i8 ly>   full state, idempotent
  text JSON       : hello / cfg / ping / bye
Wire protocol (PC -> phone), text JSON: welcome / full / pong / hap / kick
Because every frame is the complete state, a late or repeated frame can never
leave a key stuck, and the server may drop frames under load.
"""
import asyncio
import json
import os
import secrets
import socket
import struct
import threading
import time

from aiohttp import web, WSMsgType

from config import BIT, BUTTONS

import sys
_BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(_BASE, "web")
SLOT_COLORS = ["#ff4fa3", "#39e5ff", "#ffd23f", "#8cff6b", "#c58bff", "#ff9a3d", "#5b8cff", "#ffffff"]
WATCHDOG_SEC = 2.5


def local_ips():
    """Likely LAN addresses, best first (hotspot 192.168.137.1 is ranked up by the GUI)."""
    found = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("10.255.255.255", 1))
        found.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            found.append(ip)
    except OSError:
        pass
    out = []
    for ip in found:
        if ip.startswith(("127.", "169.254.", "0.")) or ip in out:
            continue
        out.append(ip)
    return out or ["127.0.0.1"]


class Player:
    __slots__ = ("slot", "cid", "name", "ws", "buttons", "lx", "ly", "last_seen",
                 "rtt", "cfg", "reserved_until", "connected")

    def __init__(self, slot):
        self.slot = slot
        self.cid = None
        self.name = ""
        self.ws = None
        self.buttons = 0
        self.lx = self.ly = 0
        self.last_seen = 0.0
        self.rtt = None
        self.cfg = {}
        self.reserved_until = 0.0
        self.connected = False

    def snapshot(self):
        return {"slot": self.slot, "connected": self.connected, "name": self.name,
                "rtt": self.rtt, "cfg": self.cfg,
                "reserved": (not self.connected) and self.cid is not None
                            and time.monotonic() < self.reserved_until}


class PulsarServer:
    """on_players(list[dict]) fires on join/leave/latency; on_state(slot, buttons, lx, ly)
    fires per input frame. Both may be called from the server thread (Qt signals are fine)."""

    def __init__(self, config, injector, on_players=None, on_state=None):
        self.cfg = config
        self.inj = injector
        self.on_players = on_players or (lambda snap: None)
        self.on_state = on_state or (lambda *a: None)
        self.players = [Player(i) for i in range(int(config["max_players"]))]
        self.port = None
        self._loop = None
        self._runner = None
        self._thread = None
        self._ready = threading.Event()
        self._keymaps = [config.keymap(i) for i in range(len(self.players))]
        self._apply_lock = threading.Lock()

    # ---------- lifecycle ----------
    def start(self):
        self._thread = threading.Thread(target=self._run, name="pulsar-server", daemon=True)
        self._thread.start()
        self._ready.wait(5)
        return self.port

    def stop(self):
        if self._loop and self._loop.is_running():
            fut = asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop)
            try:
                fut.result(3)
            except Exception:
                pass
        self.inj.release_all()

    def _run(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._serve())
        self._ready.set()
        self._wd = self._loop.create_task(self._watchdog())
        self._loop.run_forever()

    async def _serve(self):
        app = web.Application()
        app.router.add_get("/", self._index)
        app.router.add_get("/ws", self._ws)
        app.router.add_get("/manifest.webmanifest", self._manifest)
        self._runner = web.AppRunner(app, access_log=None)
        await self._runner.setup()
        port = int(self.cfg["port"])
        for p in range(port, port + 20):          # auto-skip busy ports
            try:
                await web.TCPSite(self._runner, "0.0.0.0", p).start()
                self.port = p
                return
            except OSError:
                continue
        raise RuntimeError("No free port found")

    async def _shutdown(self):
        self._wd.cancel()
        for p in self.players:
            if p.ws is not None:
                await p.ws.close()
        await self._runner.cleanup()
        self._loop.stop()

    # ---------- HTTP ----------
    async def _index(self, request):
        return web.FileResponse(os.path.join(WEB_DIR, "controller.html"),
                                headers={"Cache-Control": "no-cache"})

    async def _manifest(self, request):
        return web.json_response({
            "name": "Pulsar", "short_name": "Pulsar", "display": "fullscreen",
            "orientation": "landscape", "background_color": "#0b0818", "theme_color": "#0b0818",
            "start_url": "/"})

    # ---------- slots ----------
    def _assign(self, cid):
        now = time.monotonic()
        for p in self.players:                      # same phone coming back keeps its slot
            if p.cid == cid:
                return p
        for p in self.players:                      # free, or reservation expired
            if not p.connected and now >= p.reserved_until:
                return p
        return None

    def set_keymap(self, slot, mapping):
        self._keymaps[slot] = dict(mapping)
        self._apply()

    def _apply(self):
        with self._apply_lock:
            desired = set()
            for p in self.players:
                if not p.connected or not p.buttons:
                    continue
                km = self._keymaps[p.slot]
                for name in BUTTONS:
                    if p.buttons & BIT[name] and km.get(name):
                        desired.add(km[name])
            self.inj.set_keys(desired)

    def _emit_players(self):
        self.on_players([p.snapshot() for p in self.players])

    def kick(self, slot):
        p = self.players[slot]
        if p.ws is not None and self._loop:
            p.cid = None
            asyncio.run_coroutine_threadsafe(self._send(p, {"t": "kick"}), self._loop)
            asyncio.run_coroutine_threadsafe(p.ws.close(), self._loop)

    def buzz(self, slot, pattern=(30, 40, 30)):
        p = self.players[slot]
        if p.connected and self._loop:
            asyncio.run_coroutine_threadsafe(self._send(p, {"t": "hap", "p": list(pattern)}), self._loop)

    @staticmethod
    async def _send(p, obj):
        try:
            if p.ws is not None and not p.ws.closed:
                await p.ws.send_str(json.dumps(obj, separators=(",", ":")))
        except ConnectionError:
            pass

    # ---------- WebSocket ----------
    async def _ws(self, request):
        if not secrets.compare_digest(request.query.get("k", ""), self.cfg["token"]):
            return web.Response(status=403, text="Scan the QR code in Pulsar on your PC.")
        ws = web.WebSocketResponse(heartbeat=3.0, max_msg_size=2048, compress=False)
        await ws.prepare(request)
        player = None
        try:
            async for msg in ws:
                if msg.type == WSMsgType.BINARY:
                    if player is None or len(msg.data) != 5 or msg.data[0] != 1:
                        continue
                    _, btn, lx, ly = struct.unpack("<BHbb", msg.data)
                    player.buttons = btn & 0x0FFF
                    player.lx, player.ly = lx, ly
                    player.last_seen = time.monotonic()
                    self._apply()
                    self.on_state(player.slot, player.buttons, lx, ly)
                elif msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                    except ValueError:
                        continue
                    t = data.get("t")
                    if t == "hello" and player is None:
                        player = await self._on_hello(ws, data)
                        if player is None:
                            break
                    elif player is None:
                        continue
                    elif t == "ping":
                        player.last_seen = time.monotonic()
                        if isinstance(data.get("rtt"), (int, float)):
                            player.rtt = int(data["rtt"])
                            self._emit_players()
                        await ws.send_str(json.dumps({"t": "pong", "n": data.get("n")}))
                    elif t == "cfg" and isinstance(data.get("cfg"), dict):
                        player.cfg = {k: data["cfg"][k] for k in ("stick", "lefty", "shoulders")
                                      if k in data["cfg"]}
                        self._emit_players()
                    elif t == "bye":
                        player.reserved_until = 0.0
                        player.cid = None
                elif msg.type == WSMsgType.ERROR:
                    break
        finally:
            if player is not None and player.ws is ws:
                player.connected = False
                player.ws = None
                player.buttons = 0
                player.rtt = None
                if player.cid:
                    player.reserved_until = time.monotonic() + float(self.cfg["reserve_seconds"])
                self._apply()
                self.on_state(player.slot, 0, 0, 0)
                self._emit_players()
        return ws

    async def _on_hello(self, ws, data):
        cid = str(data.get("id", ""))[:64] or secrets.token_hex(8)
        p = self._assign(cid)
        if p is None:
            await ws.send_str(json.dumps({"t": "full", "max": len(self.players)}))
            await ws.close()
            return None
        if p.ws is not None and p.ws is not ws:      # zombie socket of the same phone
            old = p.ws
            p.ws = None
            await old.close()
        p.cid, p.ws, p.connected = cid, ws, True
        p.name = str(data.get("name", "Phone"))[:32]
        p.cfg = {}
        p.buttons = p.lx = p.ly = 0
        p.last_seen = time.monotonic()
        await ws.send_str(json.dumps({
            "t": "welcome", "slot": p.slot, "max": len(self.players),
            "color": SLOT_COLORS[p.slot % len(SLOT_COLORS)]}))
        self._emit_players()
        return p

    async def _watchdog(self):
        """Releases keys if a phone goes silent (client heartbeats every 400 ms)."""
        while True:
            await asyncio.sleep(0.5)
            now = time.monotonic()
            changed = False
            for p in self.players:
                if p.connected and p.buttons and now - p.last_seen > WATCHDOG_SEC:
                    p.buttons = 0
                    changed = True
                    self.on_state(p.slot, 0, 0, 0)
            if changed:
                self._apply()
