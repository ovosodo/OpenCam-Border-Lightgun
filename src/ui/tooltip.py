"""Tooltip per i widget Tk: compare dopo mezzo secondo con il mouse sopra l'elemento."""
import tkinter as tk

from ui.theme import TEXT, TIP


class ToolTip:
    def __init__(self, widget, text, delay_ms=500):
        self.widget, self.text, self.delay = widget, text, delay_ms
        self.tip, self.job = None, None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _e=None):
        self._cancel()
        self.job = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self.job:
            self.widget.after_cancel(self.job)
            self.job = None

    def _show(self):
        w = self.widget
        x, y = w.winfo_rootx() + 12, w.winfo_rooty() + w.winfo_height() + 4
        if w.winfo_height() > 120:                # elementi grandi (elenchi, anteprima): vicino al puntatore
            x, y = w.winfo_pointerx() + 14, w.winfo_pointery() + 20
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tk.Label(tw, text=self.text, justify="left", background=TIP, foreground=TEXT, relief="solid", borderwidth=1,
                 wraplength=360, padx=6, pady=3).pack()
        tw.update_idletasks()                     # resta sempre dentro lo schermo
        x = max(0, min(x, tw.winfo_screenwidth() - tw.winfo_reqwidth() - 4))
        y = max(0, min(y, tw.winfo_screenheight() - tw.winfo_reqheight() - 4))
        tw.wm_geometry(f"+{x}+{y}")

    def _hide(self, _e=None):
        self._cancel()
        if self.tip:
            self.tip.destroy()
            self.tip = None
