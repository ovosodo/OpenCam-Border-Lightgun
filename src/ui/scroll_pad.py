"""Due pulsanti alti, su e giù, per scorrere l'elenco con la pistola: un colpo = una pagina, tenendo premuto continua."""
import tkinter as tk

from ui.theme import BG, HOVER, ICON, LINE
from ui.toolbar import ICON_FAMILY, ICONS, button_side
from ui.tooltip import ToolTip

REPEAT_MS = 350


class ScrollPad(tk.Frame):
    def __init__(self, parent, on_page):
        super().__init__(parent, bg=LINE)
        self.on_page, self.job = on_page, None
        self.columnconfigure(0, weight=1)
        for row, (icon, direction, tip) in enumerate((("up", -1, "Pagina precedente. Tieni premuto per continuare."),
                                                      ("down", 1, "Pagina successiva. Tieni premuto per continuare."))):
            b = tk.Label(self, text=ICONS[icon], font=(ICON_FAMILY, 26), bg=BG, fg=ICON, cursor="hand2")
            b.grid(row=row, column=0, sticky="nsew", padx=(1, 0), pady=(0, 1))
            self.rowconfigure(row, weight=1, uniform="pad")
            b.bind("<Enter>", lambda e, w=b: w.configure(bg=HOVER))
            b.bind("<Leave>", lambda e, w=b: (w.configure(bg=BG), self._stop()))
            b.bind("<ButtonPress-1>", lambda e, d=direction: self._page(d))
            b.bind("<ButtonRelease-1>", lambda e: self._stop())
            ToolTip(b, tip)
        self.configure(width=button_side(self))
        self.grid_propagate(False)

    def _page(self, direction):
        self._stop()
        self.on_page(direction)
        self.job = self.after(REPEAT_MS, lambda: self._page(direction))

    def _stop(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
