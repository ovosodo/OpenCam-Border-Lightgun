"""Question in the middle of the window with large square buttons, instead of small Windows dialogs."""
import tkinter as tk

from ui.theme import ACCENT, BG
from ui.toolbar import ToolButton


class BigDialog(tk.Frame):
    """options: (icon, text, tooltip, function or None). Closes with any choice or with Esc."""
    current = None

    def __init__(self, root, text, options):
        super().__init__(root, bg=BG, highlightthickness=3, highlightbackground=ACCENT, highlightcolor=ACCENT)
        if BigDialog.current is not None:
            BigDialog.current.close()
        BigDialog.current = self
        tk.Label(self, text=text, bg=BG, font=("Segoe UI", 15), padx=40, pady=24).pack()
        row = tk.Frame(self, bg=BG)
        row.pack(pady=(0, 28))
        for icon, label, tip, command in options:
            ToolButton(row, icon, label, tip, lambda c=command: self._choose(c)).pack(side="left", padx=22)
        self.place(relx=0.5, rely=0.5, anchor="center")
        self.lift()
        self.grab_set()                                  # while open only this can be hit
        self.focus_set()
        self.bind("<Escape>", lambda e: self.close())

    def _choose(self, command):
        self.close()
        if command:
            command()

    def close(self):
        if BigDialog.current is self:
            BigDialog.current = None
        self.grab_release()
        self.destroy()
