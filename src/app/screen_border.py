"""White border drawn by the app on the screen: on when the gun points at the monitor, off otherwise and when a program
that draws it by itself is in the foreground (MAME started by the app)."""
import ctypes
import os
import time

from overlay.border_overlay import NAME, BorderOverlay
from overlay.zorder import set_topmost

SW_HIDE, SW_SHOWNOACTIVATE = 0, 4


class ScreenBorder:
    def __init__(self, root, engine, cfg):
        self.root, self.engine, self.cfg = root, engine, cfg
        self.overlay, self.visible, self.t_top = None, False, 0.0

    def update(self):
        """Call often from the window thread."""
        state = self.engine.snapshot()[0]
        want = bool(state["show_border"])
        if want and self.overlay is None and getattr(self.engine, "mon", None):
            self.overlay = BorderOverlay(self.engine.mon, crosshair=False)
            self.overlay.open(self.root)
            self.overlay.draw_sides(self.cfg)
            self.visible = True
        if self.overlay is None:
            return
        self.overlay.draw_help(state["help"] if self.cfg["game"].get("hints", True) else ())
        if want != self.visible:
            self.visible = want
            self._show(want)
        if want and time.perf_counter() - self.t_top > 1.0:
            self.t_top = time.perf_counter()
            set_topmost(NAME, True)

    def _show(self, show):
        if os.name == "nt":
            ctypes.windll.user32.ShowWindow(ctypes.c_void_p(self.overlay.hwnd), SW_SHOWNOACTIVATE if show else SW_HIDE)
            self.t_top = 0.0
