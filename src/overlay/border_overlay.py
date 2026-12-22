"""Border Overlay Engine (Fase 1, prima versione): finestra Tk a tutto monitor, sempre in primo
piano, centro trasparente, click-through (WS_EX_TRANSPARENT), senza focus (WS_EX_NOACTIVATE),
fuori dalla barra applicazioni e da Alt+Tab (WS_EX_TOOLWINDOW). Disegna solo il bordo bianco e,
se richiesto, un piccolo mirino rosso. Stessa interfaccia di TargetWindow.
Funziona sopra finestre e giochi in finestra/borderless; il fullscreen esclusivo può coprirla."""
import ctypes
import os
import tkinter as tk

from overlay.zorder import set_topmost

KEY = "#010101"          # colore reso trasparente
NAME = "OpenCam Border Overlay"
GWL_EXSTYLE = -20
WS_EX = 0x00000008 | 0x00000020 | 0x00000080 | 0x00080000 | 0x08000000   # TOPMOST TRANSPARENT TOOLWINDOW LAYERED NOACTIVATE


class BorderOverlay:
    def __init__(self, monitor, crosshair=True, draw_border=True):
        self.draw_border = draw_border      # False con ReShade: il bordo e' gia' nel gioco
        self.mon, self.w, self.h = monitor, monitor["w"], monitor["h"]
        self.crosshair = crosshair
        self.topmost = True
        self._last, self._help = None, ()

    def open(self, parent=None):
        """parent: finestra Tk gia' esistente (applicazione); senza, crea la propria (main.py)."""
        r = self.root = tk.Toplevel(parent) if parent is not None else tk.Tk()
        r.title(NAME)
        r.overrideredirect(True)
        r.geometry(f"{self.w}x{self.h}+{self.mon['x']}+{self.mon['y']}")
        r.configure(bg=KEY)
        r.attributes("-topmost", True)
        r.attributes("-transparentcolor", KEY)
        self.cv = tk.Canvas(r, width=self.w, height=self.h, bg=KEY, highlightthickness=0)
        self.cv.pack()
        self.sides = [self.cv.create_rectangle(0, 0, 0, 0, fill="white", outline="") for _ in range(4)]
        self.cross = [self.cv.create_line(0, 0, 0, 0, fill="red", width=2) for _ in range(2)]
        r.update_idletasks() if parent is not None else r.update()
        self.hwnd = None
        if os.name == "nt":
            u = ctypes.windll.user32
            self.hwnd = u.GetParent(r.winfo_id()) or r.winfo_id()
            u.SetWindowLongW(self.hwnd, GWL_EXSTYLE, u.GetWindowLongW(self.hwnd, GWL_EXSTYLE) | WS_EX)
        if parent is None:
            self.keep_on_top()

    def keep_on_top(self):
        self.root.update()
        return set_topmost(NAME, self.topmost)

    def take_focus(self):
        return False            # l'overlay non deve mai prendere il focus al gioco

    def pump(self):
        self.root.update()

    def draw_sides(self, cfg):
        """Disegna i quattro lati del bordo, solo se sono cambiati."""
        b = cfg["border"]
        m, t = int(b["margin"]), int(b["thickness"])
        W, H = self.w, self.h
        key = (b["enabled"], m, t)
        if key != self._last:
            self._last = key
            rects = [(m, m, W - m, m + t), (m, H - m - t, W - m, H - m),
                     (m, m, m + t, H - m), (W - m - t, m, W - m, H - m)] if (b["enabled"] and self.draw_border) \
                else [(0, 0, 0, 0)] * 4
            for item, r in zip(self.sides, rects):
                self.cv.coords(item, *r)

    def draw_help(self, lines, margin=24):
        """Comandi del gioco in alto a sinistra, nella fascia nera accanto all'immagine 4:3. lines: ((pulsante, azione), ...).
        Grigio scuro e staccato dal bordo: la webcam non deve confonderlo con la cornice bianca."""
        if lines == self._help:
            return
        self._help = lines
        self.cv.delete("help")
        x = y = (self._last[1] + self._last[2] if self._last else 30) + margin
        width = int((self.w - self.h * 4 / 3) / 2) - x - 6
        if width < 100:                                   # monitor 4:3: non c'è spazio libero
            return
        for title, text in lines:
            for value, font, color, gap in ((title, ("Segoe UI", -15, "bold"), "#9a9a9a", 0), (text, ("Segoe UI", -15), "#7c7c7c", 12)):
                item = self.cv.create_text(x, y, text=value, font=font, fill=color, width=width, anchor="nw", tags="help")
                y = self.cv.bbox(item)[3] + gap

    def render(self, st, cfg, status_text="", pip=None, guide_lines=None):
        self.draw_sides(cfg)
        if self.crosshair and st.ok and st.aim is not None and st.on_screen:
            x, y = float(st.aim[0]), float(st.aim[1])
            self.cv.coords(self.cross[0], x - 15, y, x + 15, y)
            self.cv.coords(self.cross[1], x, y - 15, x, y + 15)
        else:
            for c in self.cross:
                self.cv.coords(c, 0, 0, 0, 0)
        self.root.update()
        return None
