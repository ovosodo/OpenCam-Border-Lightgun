"""Square buttons with an icon (Windows "Segoe MDL2 Assets" font) and text, large enough to hit with the gun."""
import tkinter as tk
from tkinter import ttk

from ui.theme import ACCENT, BG, DIM, FIELD, HOVER, ICON, LINE, OFF, ON, TEXT
from ui.tooltip import ToolTip

ICON_FAMILY = "Segoe MDL2 Assets"
ICONS = {"folder": "", "refresh": "", "play": "", "pause": "", "sensor": "",
         "exposure": "", "save": "", "log": "", "list": "", "grid": "",
         "picture": "", "minimize": "", "close": "", "smaller": "", "bigger": "",
         "dot": "", "recent": "", "hide": "", "show": "",
         "all": "", "games": "", "up": "", "down": "", "back": ""}

ICONS["system"] = "\uE7F4"
ICONS["hint"] = "\uE897"                                   # question mark


def button_side(widget):
    """Button side in pixels: 84 on a 1920-wide screen, less on smaller ones."""
    return max(58, min(84, widget.winfo_screenwidth() * 84 // 1920))


class ToolButton(tk.Canvas):
    """Square button. With `variable` (BooleanVar) it is a toggle; `set_on` highlights it; `set_badge` shows a number."""
    def __init__(self, parent, icon, text, tip, command, variable=None):
        s = self.side = button_side(parent)
        super().__init__(parent, width=s, height=s, bg=BG, highlightthickness=0, cursor="hand2")
        self.command, self.variable, self.hover, self.is_on, self.enabled = command, variable, False, False, True
        self.icon = self.create_text(s // 2, s * 33 // 100, text=ICONS[icon], font=(ICON_FAMILY, s * 24 // 84),
                                     fill=ICON)
        self.slash = self.create_line(s * 36 // 100, s * 47 // 100, s * 64 // 100, s * 19 // 100, width=2, fill=ICON)
        self._show_slash(icon)
        self.label = self.create_text(s // 2, s * 76 // 100, text=text, font=("Segoe UI", 9), fill=TEXT,
                                      width=s - 4, justify="center")
        self.badge = self.create_text(s - 5, 4, text="", anchor="ne", font=("Segoe UI", 9, "bold"), fill=ACCENT)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", self._click)
        if variable is not None:
            variable.trace_add("write", lambda *_: self.refresh())
            self.refresh()                               # already on at start-up
        ToolTip(self, tip)

    def set_on(self, on):
        self.is_on = on
        self.refresh()

    def set_badge(self, value):
        self.itemconfigure(self.badge, text=str(value))

    def _show_slash(self, icon):
        """Crossed-out icon: "Hide" is the eye of "Show" (the ready-made one is missing in Windows 10)."""
        self.itemconfigure(self.slash, state="normal" if icon == "hide" else "hidden")

    def set_face(self, icon, text):
        self._show_slash(icon)
        self.itemconfigure(self.icon, text=ICONS[icon])
        self.itemconfigure(self.label, text=text)

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.itemconfigure(self.icon, fill=ICON if enabled else OFF)
        self.itemconfigure(self.label, fill=TEXT if enabled else OFF)
        self.refresh()

    def refresh(self):
        on = self.is_on or (self.variable is not None and self.variable.get())
        color = ON if on else HOVER if self.hover and self.enabled else BG
        if self["bg"] != color:
            self.configure(bg=color)

    def _set_hover(self, hover):
        self.hover = hover
        self.refresh()

    def _click(self, event):
        if not self.enabled or not (0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height()):
            return                                       # disabled, or released outside the button: cancelled
        if self.variable is not None:
            self.variable.set(not self.variable.get())
        self.command()


class Toolbar(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)

    def button(self, icon, text, tip, command, variable=None, side="left"):
        b = ToolButton(self, icon, text, tip, command, variable)
        b.pack(side=side, padx=1, pady=2)
        return b

    def separator(self):
        ttk.Separator(self, orient="vertical").pack(side="left", fill="y", padx=4, pady=8)

    def search(self, variable, hint, tip, on_open, ignore_space):
        """Search box; the grey hint disappears when typing. A click opens the on-screen keyboard.
        ignore_space() true = the space bar is the gun trigger and does not type."""
        box = tk.Frame(self, bg=FIELD, highlightthickness=1, highlightbackground=LINE)
        box.pack(side="left", padx=8, pady=10, fill="both", expand=True)
        e = tk.Entry(box, textvariable=variable, relief="flat", font=("Segoe UI", 14), width=6)
        e.pack(fill="both", expand=True, padx=10)
        label = tk.Label(box, text=hint, bg=FIELD, fg=DIM, font=("Segoe UI", 14), cursor="xterm")

        def open_(_e=None):
            e.focus_set()
            on_open()

        def update(*_):
            if variable.get():
                label.place_forget()
            else:
                label.place(x=12, rely=0.5, anchor="w")
        variable.trace_add("write", update)
        update()
        e.bind("<ButtonRelease-1>", open_)
        label.bind("<ButtonRelease-1>", open_)
        e.bind("<space>", lambda _e: "break" if ignore_space() else None)
        e.bind("<Escape>", lambda _e: variable.set(""))
        ToolTip(e, tip)
        ToolTip(label, tip)
        return e
