# Pulsar

Turn any phone into a low-latency game controller for your PC. Scan a QR code and play — no mobile app install required.

![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D4?style=flat-square)
![Python](https://img.shields.io/badge/python-3.12%20(3.9%2B)-3776AB?style=flat-square)
![UI](https://img.shields.io/badge/GUI-PyQt5-41CD52?style=flat-square)
![Transport](https://img.shields.io/badge/transport-WebSocket%20binary-111116?style=flat-square)
![License](https://img.shields.io/badge/license-not%20yet%20specified-lightgrey?style=flat-square)

![Pulsar desktop window showing two connected phones sending live D-pad, analog stick, and button input](docs/screenshots/desktop-live.gif)

*Two simulated phones streaming live 5-byte binary input frames to Pulsar's desktop visualizer (captured in `--dry-run` mode with sample data).*

---

## Overview

Playing local multiplayer games on a PC usually requires spare hardware controllers or crowding around one keyboard. Installing companion apps on friends' phones adds friction and rarely works when there is no Wi-Fi router nearby. Pulsar solves this by running a lightweight desktop app on Windows that hosts a browser-based controller over a single local port and translates phone input into hardware keyboard scancodes. Friends scan a QR code with their phone camera and start playing in seconds, whether on shared Wi-Fi or a Windows Mobile Hotspot hosted directly by Pulsar.

## Key features

- **Join in seconds with a QR code:** Scan the pairing code on the desktop window to open the controller directly in Safari or Chrome — no app store download needed.
- **Play without a router:** Start a Windows 10/11 Mobile Hotspot from the app, scan the **Join Wi-Fi** QR code to connect the phone, then switch to **Open controller**.
- **Keep sessions private:** Every pairing link includes a random token; unauthorized devices on the same Wi-Fi are rejected with HTTP `403`. Click **Reset pairing** to rotate the token.
- **Use with games, emulators, and browsers:** Inject Windows `SendInput` hardware scancodes rather than high-level key events, so DirectInput/RawInput games, emulators, and web games receive input reliably.
- **Map keys per player:** Switch each player between **Arrows**, **WASD**, and **IJKL** presets or bind custom keys with live duplicate and cross-player conflict warnings.
- **Monitor connections live:** Watch each player's live D-pad/analog visualizer, round-trip latency (ms), and device name from the desktop window; send a haptic **Buzz phone** ping or **Disconnect** a slot.
- **Recover cleanly from drops:** Disconnected phones keep their player slot reserved for 30 seconds (configurable) and rejoin automatically.
- **Customize the phone controller:** Choose from 6 visual themes, switch between Slide D-pad, Analog stick, or Tap D-pad, enable L/R shoulder buttons, flip to left-handed mode, drag pads to reposition them, swap ABXY order (Xbox or Nintendo layout), toggle Turbo A/B, adjust pad size and dead zone, and tune haptic strength.
- **Run quietly in the tray:** Closing the window hides Pulsar to the Windows system tray and guarantees all held keys are released on exit or disconnect.

## Screenshots

### Desktop app

![Pulsar desktop Home view with two connected players using D-pad and analog stick controls](docs/screenshots/desktop-home.png)

*Home screen showing two connected devices with live latency, active button/stick visualizers, and the dimmed QR overlay once all player slots are filled.*

![Pulsar desktop Home view in Mobile Hotspot mode showing the Join Wi-Fi QR code](docs/screenshots/desktop-hotspot.png)

*Built-in Windows Mobile Hotspot mode with the segmented toggle to share Wi-Fi credentials via QR before opening the controller.*

![Pulsar custom key mapping dialog showing all 12 buttons bound to keyboard keys](docs/screenshots/desktop-keymap.png)

*Per-player key mapping editor supporting all 12 controller buttons with real-time duplicate and player-clash warnings.*

![Pulsar Settings page for hotspot SSID, password, and pairing reset](docs/screenshots/desktop-settings.png)

*Settings page for configuring hotspot credentials and resetting the pairing token.*

### Mobile web controller

![Pulsar mobile web controller in default Pulsar theme with D-pad, shoulders, Select, Start, and ABXY buttons](docs/screenshots/mobile-controller.png)

*Mobile web controller (landscape) in the default **Pulsar** theme with optional L/R shoulder buttons enabled.*

![Pulsar mobile web controller in Cyber Neon theme using the analog stick](docs/screenshots/mobile-analog-cyber.png)

***Cyber Neon** theme switched to **Analog stick** mode — preferences persist per device in `localStorage`.*

![Pulsar mobile Customize modal showing themes, direction control modes, and layout options](docs/screenshots/mobile-customize.png)

*In-browser **Customize** menu for themes, stick mode, layout controls, pad size, dead zone, ABXY swap, turbo, and haptics.*

## Tech stack

| Layer | Technology | Why it was chosen |
| --- | --- | --- |
| Desktop UI | **PyQt5** (`>=5.15`) | Enables custom-painted glassmorphic cards, HiDPI vector icons, live 60Hz+ controller replicas, frameless Windows snap/resize via `nativeEvent`, and system tray integration in a single toolkit. |
| HTTP + WebSocket server | **aiohttp** (`>=3.9`) | Serves the controller HTML page, web manifest, and low-overhead binary WebSocket (`/ws`) from a single `asyncio` thread and single port (default `7878`). |
| QR generation | **segno** (`>=1.6`) | Pure-Python QR generator with zero Pillow/imaging dependencies; returns a boolean matrix painted straight onto the PyQt5 canvas for razor-sharp rendering at any DPI. |
| Key injection | **Windows `SendInput`** (`ctypes`) | Standard Win32 API sending set-1 hardware scancodes with no extra drivers or third-party packages; works across DirectInput, RawInput, emulators, and browsers. |
| Hotspot bridge | **WinRT via PowerShell 5.1** | Controls `NetworkOperatorTetheringManager` built into Windows 10/11 without extra Python packages or native C++ extensions. |
| Mobile controller | **Single-file HTML/CSS/JS** (`web/controller.html`) | Zero build step, zero external assets, instant loading over local Wi-Fi, Pointer Events with `setPointerCapture`, CSS variable themes, and `localStorage` persistence. |
| Packaging | **PyInstaller** + **Inno Setup 6/7** | Bundles Python, PyQt5, aiohttp, segno, and `web/` into a standalone Windows executable and a modern x64 per-user/system installer (`Pulsar-Setup.exe`). |

## Architecture

Pulsar splits cleanly into a **Qt desktop main thread** and an **`asyncio` server daemon thread**, bridged by Qt signals (`Bridge`). Incoming WebSocket input frames update each player's state and immediately recompute the union of all desired OS keys via a thread-safe `Injector`. Windows Mobile Hotspot operations run on short-lived background threads so PowerShell never blocks the UI.

```mermaid
flowchart LR
    Phone["Phone Browser (web/controller.html)"]
    subgraph PC["Pulsar Desktop (Windows 10/11)"]
        Server["PulsarServer (aiohttp :7878)"]
        Config["Config (%APPDATA%/Pulsar/config.json)"]
        Inject["Injector (Win32 SendInput scancodes)"]
        Bridge["Bridge (Qt pyqtSignal)"]
        GUI["PulsarWindow (PyQt5 main thread)"]
        Hotspot["hotspot.py (PowerShell WinRT)"]
    end
    Game["Active Game / Emulator / Browser"]

    Phone -- "HTTP GET / and /manifest.webmanifest" --> Server
    Phone -- "5-byte binary WS frames (400 ms heartbeat)" --> Server
    Server -- "JSON: welcome, pong, hap, kick, full" --> Phone
    Server -- "Union of pressed keys" --> Inject
    Inject -- "Set-1 hardware scancodes" --> Game
    Server -- "players and state signals" --> Bridge
    Bridge --> GUI
    GUI -- "Start / stop / status thread" --> Hotspot
    Config <--> Server
    Config <--> GUI
```

### Project layout

```text
Pulsar/
├── main.py                # Entry point: AppUserModelID, QLockFile single instance, tray, shutdown cleanup
├── config.py              # Persistent JSON config in %APPDATA%/Pulsar (presets, custom maps, token)
├── server.py              # aiohttp HTTP + WebSocket server, binary protocol, watchdog, slot reservations
├── inject.py              # Win32 SendInput hardware scancode injector (no-op logger on non-Windows)
├── hotspot.py             # Windows 10/11 Mobile Hotspot control via built-in WinRT PowerShell API
├── gui.py                 # PyQt5 frameless UI, vector icons, QR widget, ControllerView, KeyMapDialog
├── make_icon.py           # Generates multi-resolution icon.ico (16–256 px) and icon.png from gui.draw_icon
├── web/
│   └── controller.html    # Self-contained mobile controller (6 themes, D-pad/stick, haptics, wake lock)
├── installer/
│   └── pulsar.iss         # Inno Setup 7 script for Pulsar-Setup.exe (optional autostart, icon refresh)
├── build.bat              # Builds icon assets, PyInstaller dist/, and Inno Setup installer
├── clear_icon_cache.bat   # Utility to rebuild Windows Explorer's icon cache after icon updates
├── Pulsar.spec            # PyInstaller build specification
├── requirements.txt       # Runtime Python dependencies (PyQt5, aiohttp, segno)
├── icon.ico / icon.png    # Generated application icons
└── docs/
    └── screenshots/       # Real desktop and mobile screenshots plus live input GIF
```

## Engineering highlights

### 1. Idempotent 5-byte binary input protocol (no stuck keys)
Event-based protocols (`keydown` / `keyup`) break down on Wi-Fi: a single dropped release packet leaves a character running off a cliff. Instead, `web/controller.html` packs the **entire** controller state into a 5-byte little-endian binary frame (`<u8 0x01><u16 buttons><i8 lx><i8 ly>`) and sends it on state changes plus a 400 ms heartbeat. On the server (`server.py`), `struct.unpack("<BHbb", msg.data)` parses each frame, a background watchdog clears buttons after `2.5 s` of silence, and `Injector.set_keys()` diffs the union of all connected players' desired keys — releasing keys before pressing new ones. A late, dropped, or duplicate packet can never leave a key stuck.

### 2. Win32 `SendInput` with hardware scancodes
Many games and emulators read DirectInput or RawInput and ignore virtual-key events (`wVk`). `inject.py` maps supported keys (`a–z`, `0–9`, arrows, `space`, `shift`, `ctrl`, `alt`, `enter`, `esc`, `tab`, `backspace`) to IBM set-1 hardware scancodes with extended-key flags (`0x0001` for arrow keys), sets `KEYEVENTF_SCANCODE` (`0x0008`), and calls `ctypes.windll.user32.SendInput` directly with zero extra packages. On non-Windows platforms, or with `--dry-run`, `Injector` transparently logs key transitions instead of calling Win32 APIs.

### 3. Dependency-free Windows Mobile Hotspot control
When no Wi-Fi router is available, `hotspot.py` invokes the built-in WinRT `NetworkOperatorTetheringManager` API through Windows PowerShell 5.1 (`CREATE_NO_WINDOW`) to query status, configure SSID/passphrase, and toggle the hotspot. It avoids bundling WinRT Python wheels or C++ bindings, executes off the Qt main thread via `Bridge.hotspot`, maps cryptic WinRT errors (such as `START_WiFiDeviceOff` or `NO_PROFILE`) to plain-language guidance, and switches the QR widget between **Join Wi-Fi** (`WIFI:T:WPA;...`) and **Open controller** automatically.

### 4. Browser-side responsiveness, wake lock, and iOS haptics over plain HTTP
Mobile browsers restrict several APIs on insecure `http://` LAN origins and hijack rapid thumb gestures. `web/controller.html` handles these constraints without requiring local TLS certificates:
- **Rolling-thumb controls:** Uses Pointer Events with `setPointerCapture` and reference-counted button presses (`counts[name]`) so sliding a thumb across ABXY or lifting one of two fingers never drops an active input.
- **Screen wake lock fallback:** Requests `navigator.wakeLock` when available and falls back to playing a tiny silent `2×2` looping `<canvas>` video stream so the screen stays awake over plain HTTP.
- **iOS 17.4+ haptics:** Uses `navigator.vibrate` on supporting browsers and triggers a hidden `<input type="checkbox" switch>` element on iOS Safari to produce a native tactile tick.
- **Single-port auto-fallback:** `server.py` serves both HTTP and `/ws` on one port and automatically scans `port..port+19` (default `7878–7897`) if another app holds the port.
