"""Bordo bianco disegnato dall'app sullo schermo: acceso quando la pistola punta il monitor, spento altrimenti e quando è in
primo piano un programma che lo disegna già da sé (MAME avviato dall'app)."""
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
        """Da chiamare spesso dal thread della finestra."""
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
