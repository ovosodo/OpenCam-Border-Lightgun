"""Pulsanti quadrati con icona (font "Segoe MDL2 Assets" di Windows) e testo, grandi abbastanza da colpirli con la pistola."""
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
ICONS["hint"] = "\uE897"                                   # punto interrogativo


def button_side(widget):
    """Lato dei pulsanti in pixel: 84 su uno schermo largo 1920, meno su quelli più piccoli."""
    return max(58, min(84, widget.winfo_screenwidth() * 84 // 1920))


class ToolButton(tk.Canvas):
    """Pulsante quadrato. Con `variable` (BooleanVar) è un interruttore; `set_on` lo evidenzia; `set_badge` mostra un numero."""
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
            self.refresh()                               # già acceso all'avvio
        ToolTip(self, tip)

    def set_on(self, on):
        self.is_on = on
        self.refresh()

    def set_badge(self, value):
        self.itemconfigure(self.badge, text=str(value))

    def _show_slash(self, icon):
        """Icona barrata: "Nascondi" è l'occhio di "Mostra" (quella pronta manca in Windows 10)."""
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
            return                                       # spento, o rilasciato fuori dal pulsante: annullato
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
        """Casella di ricerca; il suggerimento grigio sparisce quando si scrive. Un clic apre la tastiera a schermo.
        ignore_space() vero = la barra spaziatrice è il grilletto della pistola e non scrive."""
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
