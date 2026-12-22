"""OpenCam Lightgun - application (tray icon + control window + MAME game list).
Tracking runs in the background; the gun controls the mouse when webcam, sensor bar and monitor are green."""
import sys
import tkinter as tk

from app.engine import Engine
from app.screen_border import ScreenBorder
from app.single_instance import SingleInstance
from app.tray import Tray
from app.window import ControlWindow
from core.config import ROOT, load_config
from core.session_log import setup_logging
from overlay.monitor_manager import set_dpi_awareness


def main():
    instance = SingleInstance()
    if not instance.is_first:                  # already open: show that window, without touching log and webcam
        instance.show_existing()
        return 0
    log = setup_logging(ROOT / "logs")
    cfg = load_config()
    log.info("Starting OpenCam Lightgun application | Python %s", sys.version.split()[0])
    set_dpi_awareness()                        # before creating windows: real pixel coordinates
    engine = Engine(cfg, log)
    engine.start()
    root = tk.Tk()
    win = ControlWindow(root, engine, cfg)
    border = ScreenBorder(root, engine, cfg)
    quitting = {"flag": False}

    def quit_all():
        quitting["flag"] = True

    tray = Tray(engine, win, quit_all)
    tray.start()

    def poll():
        if instance.show_requested():
            win.want_show = True
        tray.update()
        border.update()
        if quitting["flag"]:
            engine.send("quit")
            engine.join(timeout=3)
            tray.stop()
            root.destroy()
            return
        root.after(100, poll)

    win.on_quit = quit_all
    poll()
    root.mainloop()
    log.info("Application closed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
