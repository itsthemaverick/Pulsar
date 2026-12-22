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
