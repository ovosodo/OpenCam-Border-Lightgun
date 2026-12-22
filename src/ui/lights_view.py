"""The three lights (webcam, sensor bar, monitor) and the message saying who controls the mouse."""
import tkinter as tk
from tkinter import ttk

from ui.tooltip import ToolTip

COLORS = {"red": "#d32f2f", "yellow": "#f0b400", "green": "#2e9e44", "off": "#4a4a4a"}
LAMPS = (
    ("webcam", "Webcam", "Green: webcam connected and seeing light. Yellow: connected but seeing black (covered or not pointed "
                         "at the screen). Red: not connected."),
    ("sensor", "Sensor bar", "Green: sees both LED groups of the sensor bar above the monitor. Red: does not see them "
                             "(bar off or out of the frame). When it turns green the white border turns on."),
    ("monitor", "Monitor", "Green: screen recognised from the white border, in the right place below the sensor bar (if used). "
                           "Yellow: sees something resembling it, checking. Red: screen not found."))


class LightsView(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.lamps = {}
        for i, (key, text, tip) in enumerate(LAMPS):
            self.columnconfigure(i, weight=1, uniform="lamp")
            c = tk.Canvas(self, width=44, height=44, highlightthickness=0)
            item = c.create_oval(4, 4, 40, 40, fill=COLORS["off"], outline="#606060", width=2)
            c.grid(row=0, column=i)
            label = ttk.Label(self, text=text, font=("Segoe UI", 10))
            label.grid(row=1, column=i)
            for w in (c, label):
                ToolTip(w, tip)
            self.lamps[key] = (c, item, label)
        self.owner = tk.Label(self, font=("Segoe UI", 11, "bold"), fg="white", bg="#808080", pady=6, wraplength=390)
        self.owner.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ToolTip(self.owner, "With three green lights (two without the sensor bar) the gun controls the mouse across the PC and the space bar is the "
                            "trigger (left click). If it does not see the screen for 1 second, the mouse is released. "
                            "The Pause/Break key or the Pause button release it immediately; to resume point at the screen and hold "
                            "the trigger for a second and a half.")

    def _show_sensor(self, on):
        """Sensor bar light: present only when in use; the other two share the space."""
        for w in (self.lamps["sensor"][0], self.lamps["sensor"][2]):
            w.grid() if on else w.grid_remove()
        self.columnconfigure(1, weight=1 if on else 0, uniform="lamp" if on else "")

    def show(self, lights, control, paused):
        if (lights.get("sensor") != "off") != bool(self.lamps["sensor"][0].winfo_manager()):
            self._show_sensor(lights.get("sensor") != "off")
        for key, (c, item, _) in self.lamps.items():
            c.itemconfigure(item, fill=COLORS.get(lights.get(key), COLORS["off"]))
        text, bg = (("PAUSED - hold the trigger to resume", "#808080") if paused else
                    ("THE GUN CONTROLS THE MOUSE", "#2e9e44") if control else
                    ("Mouse free - webcam and monitor must be green" if lights.get("sensor") == "off" else
                     "Mouse free - all three lights must be green", "#5f6b76"))
        self.owner.configure(text=text, bg=bg)
