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

## Installation

### Prerequisites

- **OS:** Windows 10 or Windows 11 (64-bit) for key injection and Mobile Hotspot control.
- **Python:** Python 3 (verified in a clean virtual environment with **Python 3.12.4**).
- **Runtime packages** (installed from `requirements.txt`):
  - `PyQt5>=5.15` (verified with `5.15.11`)
  - `aiohttp>=3.9` (verified with `3.14.5`)
  - `segno>=1.6` (verified with `1.6.6`)
- **Optional (for building the Windows installer):** [PyInstaller](https://pyinstaller.org/) (`pyinstaller`) and [Inno Setup 6 or 7](https://jrsoftware.org/isinfo.php).

### Run from source

```powershell
git clone https://github.com/itsthemaverick/Pulsar.git
cd Pulsar

# Recommended: isolate dependencies in a virtual environment
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
py -3 main.py
```

Pass `--dry-run` to log key events to the console instead of pressing real OS keys, or `--minimized` to start directly in the system tray:

```powershell
py -3 main.py --dry-run
py -3 main.py --minimized
```

### Build the Windows installer

1. Install **Inno Setup 6 or 7**.
2. From the repository root, run:

```bat
build.bat
```

`build.bat` installs `requirements.txt` and `pyinstaller`, regenerates `icon.ico` and `icon.png` via `make_icon.py`, bundles `dist\Pulsar\` with PyInstaller, and compiles `installer\Output\Pulsar-Setup.exe`.

<details>
<summary><strong>Configuration file and CLI options</strong></summary>

Pulsar requires **no environment variables or API keys**. It creates and maintains a JSON configuration file automatically at:

- **Windows:** `%APPDATA%\Pulsar\config.json`
- **macOS / Linux:** `~/.config/Pulsar/config.json`

| Key | Default | Description |
| --- | --- | --- |
| `port` | `7878` | Starting TCP port for HTTP + WebSocket (auto-scans `port` to `port + 19` if busy). |
| `max_players` | `2` | Maximum simultaneous controller slots (see Known limitations below before raising past 4). |
| `token` | *(random)* | Private URL token included in the pairing QR code; rotate via **Reset pairing**. |
| `keymaps` | `["Arrows", "WASD"]` | Default preset name per player slot. |
| `custom_maps` | `{}` | Per-slot custom keymap overrides (keys are string slot indices, e.g. `"0"`). |
| `hotspot.ssid` | `"Pulsar"` | Windows Mobile Hotspot network name. |
| `hotspot.password` | *(random hex)* | Hotspot WPA passphrase (minimum 8 alphanumeric characters). |
| `reserve_seconds` | `30` | Seconds a dropped phone keeps its slot before another device can claim it. |

| CLI flag | Effect |
| --- | --- |
| `--dry-run` | Prints `[inject] down/up <key>` to stdout instead of sending Win32 `SendInput` events. |
| `--minimized` | Launches straight to the system tray without showing the main window. |

</details>

<details>
<summary><strong>OS differences and common errors</strong></summary>

**OS differences**

- **Windows 10/11:** Full support (hardware scancode injection, Mobile Hotspot control, frameless Aero snap/resize, system tray).
- **macOS / Linux:** The UI, HTTP/WebSocket server, and QR code run for development and testing, but `inject.py` falls back to a dry-run console logger and `hotspot.py` reports that hotspot control is Windows-only.

**Common errors**

| Symptom | Cause and fix |
| --- | --- |
| `Could not open a network port` | Ports `7878–7897` are all busy. Close the app using them or set a different `port` in `config.json`. |
| Phone cannot load the QR URL | Ensure PC and phone are on the same Wi-Fi (or connected to Pulsar's hotspot), check that Windows Firewall allows Python/`Pulsar.exe` on private networks, and pick the right IP from the dropdown next to the URL. |
| `403: Scan the QR code in Pulsar on your PC.` | The link is missing the current pairing token (for example after clicking **Reset pairing**). Re-scan the QR code. |
| `Turn Wi-Fi on first` / `NO_PROFILE` on Hotspot | Windows Mobile Hotspot requires the Wi-Fi adapter to be enabled and an active network profile (Wi-Fi or Ethernet) to exist before tethering can start. |
| Keys do not register in a game | Click the game window to focus it. Pulsar injects keys into whichever window is currently in front. Elevated (admin) games may require running Pulsar as administrator. |
| Old icon shown in Explorer after rebuilding | Run `clear_icon_cache.bat` or refresh via `ie4uinit.exe -show`. |

</details>

## Usage and controls

### Quick start

1. Launch **Pulsar** on your PC.
2. Scan the QR code on the **Home** tab with your phone camera (Android or iPhone). If you have no router, click **Start hotspot**, scan **Join Wi-Fi**, then switch to **Open controller**.
3. Rotate your phone to **landscape** and tap **Full screen** if desired.
4. Click your game, emulator, or browser window on the PC so it has focus, then play.
5. Closing the Pulsar window hides it to the system tray. Right-click the tray icon and choose **Quit** to exit cleanly.

### Default keyboard presets

| Button | Arrows (P1) | WASD (P2) | IJKL (P3) |
| --- | --- | --- | --- |
| D-pad (Up / Down / Left / Right) | `up` / `down` / `left` / `right` | `w` / `s` / `a` / `d` | `i` / `k` / `j` / `l` |
| **A** / **B** | `space` / `shift` | `f` / `g` | `n` / `m` |
| **X** / **Y** | `z` / `x` | `r` / `t` | `u` / `o` |
| **L** / **R** shoulders | `c` / `v` | `q` / `e` | `7` / `9` |
| **Start** / **Select** | `enter` / `esc` | `tab` / `backspace` | `8` / `0` |

Click **Edit keys** on any player card to customize all 12 buttons. Pulsar warns immediately if a key is assigned twice on the same pad or overlaps another player's keymap.

### Phone controller customization

Tap **Customize** in the top-right corner of the mobile controller to configure:

- **Theme:** Pulsar, SNES Dark, Game Boy, Cyber Neon, Famicom, or Stealth OLED.
- **Direction control:** Slide D-pad (drag smoothly across directions), Analog stick (8-way + axis vector), or Tap D-pad (individual buttons).
- **Layout:** Left-handed mirror mode, L/R shoulder buttons, **Move pads** drag-to-reposition mode, **Reset layout**, pad size (`70%–130%`), and direction dead zone (`5%–30%`).
- **Buttons:** Tap two slots in the swap diamond or pick **Xbox order** / **Nintendo order**; toggle **Turbo A** or **Turbo B** (`~8 Hz` pulse).
- **Haptics:** Off, Light, Medium, Strong, or **Test**.
- **Session:** **Leave game** sends a clean `bye` frame so your slot frees immediately instead of waiting for the 30-second reservation timeout.

## Roadmap and known limitations

### Known limitations
- **Windows-only input and hotspot control:** Key injection (`SendInput`) and Mobile Hotspot tethering (WinRT) only work on Windows 10/11. Other OSes run in dry-run logging mode without hotspot support.
- **Keyboard emulation only:** Pulsar injects keyboard scancodes rather than virtual XInput/Xbox controllers, so analog stick tilt (`lx`, `ly`) is visualized on the desktop and quantized to 8-way directional keys in games.
- **UI layout past 2–4 players:** `max_players` in `config.json` dynamically scales server slots, colors, and keymaps, but the desktop window stacks player cards vertically (designed for 2 players) and the mobile "full" message still reads `"Both player slots are taken"`.
- **Minor QR toggle clipping at minimum card width:** When Windows Mobile Hotspot is active, the **Open controller** segmented button in the pairing card header slightly truncates its final letter (`"Open controlle"`) at the default window width.
- **Plain HTTP LAN transport:** Traffic stays on the local Wi-Fi network and is authenticated by the pairing token, but HTTP/WebSocket frames are not TLS-encrypted.
- **No continuous vibration API on iOS Safari:** iOS browsers lack `navigator.vibrate`, so haptics fall back to a single native tick per press on iOS 17.4+ via a hidden switch input.

### Potential next steps (from code comments and observed gaps)
- Adapt the desktop player grid layout and keyboard-key supply for `max_players > 2` (and generalize the `"Both player slots are taken"` message in `web/controller.html`).
- Widen the **Scan to play** segmented toggle or shorten its label so **Open controller** never clips during hotspot mode.
- Add a repository `LICENSE` file compatible with bundled dependencies (see below).

## References, inspiration and credits

All icons and controller graphics are drawn programmatically in code (`gui.py` and `make_icon.py`), and typography uses built-in system fonts (`Segoe UI Variable` / `Segoe UI` / platform rounded fonts). No external image, icon, font, or audio files are bundled.

| Name | Link | What was used | License |
| --- | --- | --- | --- |
| **PyQt5** | [riverbankcomputing.com](https://www.riverbankcomputing.com/software/pyqt/) | Desktop GUI, vector painter, HiDPI icons, system tray, and Qt signal bridge | **GPL v3** (see licensing note below) |
| **aiohttp** | [docs.aiohttp.org](https://docs.aiohttp.org/) | Embedded async HTTP server and binary WebSocket endpoint | Apache-2.0 AND MIT |
| **segno** | [segno.readthedocs.io](https://segno.readthedocs.io/) | Pure-Python QR code matrix generator for pairing and Wi-Fi QR codes | BSD License |
| **PyInstaller** | [pyinstaller.org](https://pyinstaller.org/) | Packaging `main.py` and `web/` into `dist/Pulsar/` | GPLv2-or-later with bootloader exception |
| **Inno Setup** | [jrsoftware.org](https://jrsoftware.org/isinfo.php) | Compiling `installer/pulsar.iss` into `Pulsar-Setup.exe` (build-time tool) | Inno Setup License (freeware, BSD-style; commercial users asked to buy a license) |
| **Windows Win32 `SendInput` & WinRT Tethering API** | [Microsoft Learn](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput) | Hardware scancode injection and built-in Mobile Hotspot control | Windows OS system APIs |
| **Retro WiFi Pad** *(legacy local reference)* | *(no link in repo)* | Comment in `web/controller.html` line 396 migrates older `localStorage` preferences from `retroPadPrefs` | Internal / prior iteration reference |

## License and contact

> **Licensing notice:** This repository does not currently contain a `LICENSE` file, so all rights default to the author until one is added. Because Pulsar imports **PyQt5** (distributed under **GPL v3**), publishing or redistributing compiled binaries (such as `Pulsar-Setup.exe`) requires complying with GPL v3 obligations (or purchasing a commercial PyQt5 license).

- **Author:** [itsthemaverick](https://github.com/itsthemaverick)
- **Repository:** [github.com/itsthemaverick/Pulsar](https://github.com/itsthemaverick/Pulsar)
- **Issues & feedback:** Open an issue on [GitHub Issues](https://github.com/itsthemaverick/Pulsar/issues)
