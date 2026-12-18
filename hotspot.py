"""Windows 10/11 Mobile Hotspot control through the built-in WinRT tethering API.

No extra Python packages: it shells out to Windows PowerShell 5.1 (present on every
Win10/11 install). Everything here is best-effort and reports a plain-language error.
"""
import json
import subprocess
import sys

IS_WIN = sys.platform == "win32"
HOTSPOT_IP = "192.168.137.1"      # Windows' fixed address for the hotspot adapter

_PS_HEAD = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Networking.Connectivity.NetworkInformation,Windows.Networking.Connectivity,ContentType=WindowsRuntime]
$null = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager,Windows.Networking.NetworkOperators,ContentType=WindowsRuntime]
$null = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringAccessPointConfiguration,Windows.Networking.NetworkOperators,ContentType=WindowsRuntime]
$asTaskOp = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asTaskAct = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function AwaitOp($op, $type) { $t = $asTaskOp.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
function AwaitAct($act) { $t = $asTaskAct.Invoke($null, @($act)); $t.Wait(-1) | Out-Null }
$prof = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile()
if (-not $prof) {
  $prof = [Windows.Networking.Connectivity.NetworkInformation]::GetConnectionProfiles() | Select-Object -First 1
}
if (-not $prof) { throw 'NO_PROFILE' }
$mgr = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($prof)
"""

_PS_STATUS = _PS_HEAD + r"""
$c = $mgr.GetCurrentAccessPointConfiguration()
@{ on = ($mgr.TetheringOperationalState -eq 'On'); ssid = $c.Ssid; password = $c.Passphrase } | ConvertTo-Json -Compress
"""

_PS_START = _PS_HEAD + r"""
if ($mgr.TetheringOperationalState -ne 'On') {
  $cfg = New-Object Windows.Networking.NetworkOperators.NetworkOperatorTetheringAccessPointConfiguration
  $cfg.Ssid = '__SSID__'
  $cfg.Passphrase = '__PASS__'
  AwaitAct ($mgr.ConfigureAccessPointAsync($cfg))
  $r = AwaitOp ($mgr.StartTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
  if ($r.Status -ne 'Success') { throw ('START_' + $r.Status) }
}
$c = $mgr.GetCurrentAccessPointConfiguration()
@{ on = $true; ssid = $c.Ssid; password = $c.Passphrase } | ConvertTo-Json -Compress
"""

_PS_STOP = _PS_HEAD + r"""
if ($mgr.TetheringOperationalState -eq 'On') {
  $r = AwaitOp ($mgr.StopTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
}
@{ on = $false } | ConvertTo-Json -Compress
"""

FRIENDLY = {
    "NO_PROFILE": "Windows needs an active network connection (Wi-Fi or Ethernet) before it can share one. "
                  "Connect to any network once, then try again.",
    "START_WiFiDeviceOff": "Turn Wi-Fi on first (Settings > Network > Wi-Fi), then try again.",
    "START_EntitlementCheckTimeout": "Windows could not verify hotspot permission. Try again in a moment.",
    "START_NoCellularConnectionOrOtherNetwork": "Connect the PC to a network first.",
}


def _clean(s):
    return "".join(ch for ch in s if ch.isalnum() or ch in "-_ ")[:32]


def _run(script, timeout=45):
    if not IS_WIN:
        return False, {"error": "Hotspot control works on Windows 10/11 only."}
    flags = 0x08000000  # CREATE_NO_WINDOW
    try:
        p = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-Command", script],
            capture_output=True, text=True, timeout=timeout, creationflags=flags)
    except subprocess.TimeoutExpired:
        return False, {"error": "Windows took too long to answer. Try again."}
    except OSError as e:
        return False, {"error": f"PowerShell is not available: {e}"}
    if p.returncode != 0:
        err = (p.stderr or p.stdout or "").strip()
        for key, msg in FRIENDLY.items():
            if key in err:
                return False, {"error": msg}
        return False, {"error": "Windows could not start the hotspot. Your Wi-Fi adapter may not support "
                                "sharing, or Mobile Hotspot is blocked by policy.\n" + err[-300:]}
    try:
        return True, json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return False, {"error": "Unexpected answer from Windows."}


def status():
    return _run(_PS_STATUS)


def start(ssid, password):
    ssid, password = _clean(ssid) or "Pulsar", password
    if len(password) < 8:
        return False, {"error": "Hotspot password needs at least 8 characters."}
    password = "".join(ch for ch in password if ch.isalnum())
    return _run(_PS_START.replace("__SSID__", ssid).replace("__PASS__", password))


def stop():
    return _run(_PS_STOP)


def wifi_qr_payload(ssid, password):
    esc = lambda s: "".join("\\" + c if c in '\\;,:"' else c for c in s)
    return f"WIFI:T:WPA;S:{esc(ssid)};P:{esc(password)};;"
