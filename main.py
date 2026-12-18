"""Pulsar entry point."""
import os
import sys
import tempfile

# Run from any working directory, also when frozen by PyInstaller.
if getattr(sys, "frozen", False):
    sys.path.insert(0, sys._MEIPASS)
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5 import QtCore, QtGui, QtWidgets  # noqa: E402

from config import Config  # noqa: E402
from inject import Injector  # noqa: E402
from server import PulsarServer  # noqa: E402
from gui import Bridge, PulsarWindow, build_app_icon  # noqa: E402


def _set_win_app_id():
    """Bind a stable Windows AppUserModelID so taskbar icons don't cache under generic Python."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Pulsar.Controller.App")
    except Exception:
        pass


def main():
    _set_win_app_id()
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("Pulsar")
    app_icon = build_app_icon()
    app.setWindowIcon(app_icon)
    app.setQuitOnLastWindowClosed(False)

    lock = QtCore.QLockFile(os.path.join(tempfile.gettempdir(), "pulsar.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QtWidgets.QMessageBox.information(None, "Pulsar", "Pulsar is already running. Look for its icon in the system tray.")
        return 0

    cfg = Config()
    bridge = Bridge()
    inj = Injector(dry_run="--dry-run" in sys.argv)
    server = PulsarServer(cfg, inj, on_players=bridge.players.emit, on_state=bridge.state.emit)
    if not server.start():
        QtWidgets.QMessageBox.critical(None, "Pulsar", "Could not open a network port. Close other apps using ports 7878-7897.")
        return 1

    win = PulsarWindow(cfg, server, bridge)
    tray = QtWidgets.QSystemTrayIcon(app_icon, app)
    menu = QtWidgets.QMenu()
    menu.addAction("Open Pulsar", lambda: (win.showNormal(), win.activateWindow()))

    def quit_app():
        win.quitting = True
        server.stop()
        tray.hide()
        app.quit()

    menu.addAction("Quit", quit_app)
    tray.setContextMenu(menu)
    tray.setToolTip("Pulsar")
    tray.activated.connect(lambda r: win.showNormal() if r == QtWidgets.QSystemTrayIcon.Trigger else None)
    tray.show()
    win.tray = tray
    app.aboutToQuit.connect(server.stop)        # keys never stay stuck, however we exit
    if "--minimized" not in sys.argv:
        win.show()
    code = app.exec_()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
