# Pulsar

Your phone becomes a game controller for your PC. Scan, play.

## Run from source (Windows 10/11)
    py -3 -m pip install -r requirements.txt
    py -3 main.py            # add --dry-run to log keys instead of pressing them

## Build the installer
Install Inno Setup, then run `build.bat`. Output: `installer\Output\Pulsar-Setup.exe`.

## How it works
- One port (default 7878, auto-skips busy ones) serves the controller page and a WebSocket.
- Phone -> PC: a 5-byte binary frame holding the whole button state. Because every frame is the full state, a lost or repeated frame can never leave a key stuck. The phone also sends one every 400 ms as a heartbeat.
- The PC decides which keys to press (Keys menu per player), so two phones never fight over the same keys.
- Keys are injected with SendInput scancodes, so games, emulators and browsers all see them.
- The QR code carries a private token. Strangers on the same Wi-Fi cannot take a slot without it. "Reset pairing" makes a new one.
- A phone that drops keeps its slot for 30 s and rejoins automatically.

## More players later
`max_players` in `%APPDATA%\Pulsar\config.json` (default 2). Slots, cards, colours and key maps are sized from it; only the GUI layout (two stacked cards) and the keyboard-key supply need work past 4.
"# Pulsar" 
