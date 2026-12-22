"""Riquadro di prova dei tre pulsanti del mouse montato nella pistola: si accendono mentre sono premuti, senza avviare un gioco."""
import ctypes
import os
import time
import tkinter as tk
from tkinter import ttk

from app.gun_buttons import LONG_S
from ui import theme
from ui.tooltip import ToolTip

BUTTONS = ((0x01, "Sinistro", "sparo"), (0x04, "Centrale", "moneta e Start"), (0x02, "Destro", "ricarica / azione"))
MIDDLE = 0x04
POLL_MS = 30
MIN_LIT_S = 0.2                       # un clic brevissimo resta acceso almeno così
ON = "#2e9e44"


class ButtonTest(ttk.LabelFrame):
    def __init__(self, parent):
        super().__init__(parent, text=" Prova pulsanti pistola ", padding=(10, 4, 10, 8))
        self.read = ctypes.windll.user32.GetAsyncKeyState if os.name == "nt" else (lambda _vk: 0)
        self.boxes, self.since, self.lit = {}, {}, {}
        for col, (vk, name, _what) in enumerate(BUTTONS):
            box = tk.Label(self, text=name, font=("Segoe UI", 11, "bold"), bg=theme.KEY, relief="groove", pady=6)
            box.grid(row=0, column=col, sticky="ew", padx=2)
            self.columnconfigure(col, weight=1, uniform="b")
            self.boxes[vk] = box
        self.off = self.boxes[MIDDLE].cget("bg")
        self.result = ttk.Label(self, text="Premi un pulsante", font=("Segoe UI", 11))
        self.result.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))
        for w in (*self.boxes.values(), self.result):
            ToolTip(w, "Premi i pulsanti della pistola: il riquadro corrispondente diventa verde e sotto compare che cosa fa nei "
                       "giochi. Serve a controllare i collegamenti. Vale per qualsiasi mouse collegato e solo con questa finestra "
                       "in primo piano. Tieni il puntatore qui sopra, cosi' i clic non premono altro.")
        self._poll()

    def _poll(self):
        now = time.perf_counter()
        front = self.winfo_toplevel().focus_displayof() is not None
        for vk, name, what in BUTTONS:
            state = self.read(vk)                          # bit alto = premuto adesso, bit basso = premuto dall'ultima lettura
            down = front and bool(state & 0x8000)
            if down or front and state & 1:
                self.lit[vk] = now + MIN_LIT_S
                self.since.setdefault(vk, now)
                long = vk == MIDDLE and now - self.since[vk] >= LONG_S
                self.result.config(text=f"{name}: {'esci dal gioco' if long else what}")
            if not down:
                self.since.pop(vk, None)
            color = ON if down or now < self.lit.get(vk, 0) else self.off
            if self.boxes[vk].cget("bg") != color:
                self.boxes[vk].config(bg=color)
        self.after(POLL_MS, self._poll)
