"""Test panel for the three buttons of the mouse mounted in the gun: they light up while pressed, without starting a game."""
import ctypes
import os
import time
import tkinter as tk
from tkinter import ttk

from app.gun_buttons import LONG_S
from ui import theme
from ui.tooltip import ToolTip

BUTTONS = ((0x01, "Left", "shoot"), (0x04, "Middle", "coin and Start"), (0x02, "Right", "reload / action"))
MIDDLE = 0x04
POLL_MS = 30
MIN_LIT_S = 0.2                       # a very short click stays lit at least this long
ON = "#2e9e44"


class ButtonTest(ttk.LabelFrame):
    def __init__(self, parent):
        super().__init__(parent, text=" Gun button test ", padding=(10, 4, 10, 8))
        self.read = ctypes.windll.user32.GetAsyncKeyState if os.name == "nt" else (lambda _vk: 0)
        self.boxes, self.since, self.lit = {}, {}, {}
        for col, (vk, name, _what) in enumerate(BUTTONS):
            box = tk.Label(self, text=name, font=("Segoe UI", 11, "bold"), bg=theme.KEY, relief="groove", pady=6)
            box.grid(row=0, column=col, sticky="ew", padx=2)
            self.columnconfigure(col, weight=1, uniform="b")
            self.boxes[vk] = box
        self.off = self.boxes[MIDDLE].cget("bg")
        self.result = ttk.Label(self, text="Press a button", font=("Segoe UI", 11))
        self.result.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))
        for w in (*self.boxes.values(), self.result):
            ToolTip(w, "Press the gun buttons: the matching box turns green and below it appears what it does in "
                       "games. Use it to check the wiring. It works with any connected mouse and only with this window "
                       "in the foreground. Keep the pointer over here, so the clicks do not press anything else.")
        self._poll()

    def _poll(self):
        now = time.perf_counter()
        front = self.winfo_toplevel().focus_displayof() is not None
        for vk, name, what in BUTTONS:
            state = self.read(vk)                          # high bit = pressed now, low bit = pressed since the last read
            down = front and bool(state & 0x8000)
            if down or front and state & 1:
                self.lit[vk] = now + MIN_LIT_S
                self.since.setdefault(vk, now)
                long = vk == MIDDLE and now - self.since[vk] >= LONG_S
                self.result.config(text=f"{name}: {'quit the game' if long else what}")
            if not down:
                self.since.pop(vk, None)
            color = ON if down or now < self.lit.get(vk, 0) else self.off
            if self.boxes[vk].cget("bg") != color:
                self.boxes[vk].config(bg=color)
        self.after(POLL_MS, self._poll)
