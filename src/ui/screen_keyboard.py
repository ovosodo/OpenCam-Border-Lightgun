"""On-screen keyboard for the search: large keys, to be hit with the gun."""
import tkinter as tk

from ui.theme import HOVER, KEY, LINE, TEXT
from ui.tooltip import ToolTip

ROWS = ("ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "0123456789")


class ScreenKeyboard(tk.Frame):
    def __init__(self, parent, variable, on_close):
        super().__init__(parent, bg=LINE)
        self.variable = variable
        for c in range(26):
            self.columnconfigure(c, weight=1, uniform="keys")
        for r, keys in enumerate(ROWS):
            for i, k in enumerate(keys):
                self._key(k, f"Types {k} in the search.", lambda k=k: self._add(k.lower()), r, i * 2, 2)
        self._key("Space", "Adds a space: search for several words together.", lambda: self._add(" "), 2, 20, 2)
        self._key("⌫", "Deletes the last letter.", lambda: variable.set(variable.get()[:-1]), 2, 22, 2)
        self._key("Close", "Closes the keyboard; the search stays active.", on_close, 2, 24, 2)

    def _key(self, text, tip, command, row, column, span):
        b = tk.Label(self, text=text, bg=KEY, fg=TEXT, font=("Segoe UI", 15), cursor="hand2", pady=12)
        b.grid(row=row, column=column, columnspan=span, sticky="nsew", padx=1, pady=1)
        b.bind("<Enter>", lambda e: b.configure(bg=HOVER))
        b.bind("<Leave>", lambda e: b.configure(bg=KEY))
        b.bind("<ButtonPress-1>", lambda e: command())
        ToolTip(b, tip, delay_ms=1200)

    def _add(self, text):
        self.variable.set(self.variable.get() + text)
