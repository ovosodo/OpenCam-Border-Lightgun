"""I tre semafori (webcam, sensor bar, monitor) e la scritta che dice chi comanda il mouse."""
import tkinter as tk
from tkinter import ttk

from ui.tooltip import ToolTip

COLORS = {"rosso": "#d32f2f", "giallo": "#f0b400", "verde": "#2e9e44", "spento": "#4a4a4a"}
LAMPS = (
    ("webcam", "Webcam", "Verde: webcam collegata e vede luce. Giallo: collegata ma vede nero (coperta o non puntata "
                         "verso lo schermo). Rosso: non collegata."),
    ("sensor", "Sensor bar", "Verde: vede i due gruppi di LED della sensor bar sopra il monitor. Rosso: non li vede "
                             "(barra spenta o fuori dall'inquadratura). Quando diventa verde si accende il bordo bianco."),
    ("monitor", "Monitor", "Verde: schermo riconosciuto dal bordo bianco, nella posizione giusta sotto la sensor bar (se in uso). "
                           "Giallo: vede qualcosa che gli somiglia, sta verificando. Rosso: schermo non trovato."))


class LightsView(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.lamps = {}
        for i, (key, text, tip) in enumerate(LAMPS):
            self.columnconfigure(i, weight=1, uniform="lamp")
            c = tk.Canvas(self, width=44, height=44, highlightthickness=0)
            item = c.create_oval(4, 4, 40, 40, fill=COLORS["spento"], outline="#606060", width=2)
            c.grid(row=0, column=i)
            label = ttk.Label(self, text=text, font=("Segoe UI", 10))
            label.grid(row=1, column=i)
            for w in (c, label):
                ToolTip(w, tip)
            self.lamps[key] = (c, item, label)
        self.owner = tk.Label(self, font=("Segoe UI", 11, "bold"), fg="white", bg="#808080", pady=6, wraplength=390)
        self.owner.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ToolTip(self.owner, "Con tre semafori verdi (due senza sensor bar) la pistola comanda il mouse in tutto il PC e la barra spaziatrice e' il "
                            "grilletto (clic sinistro). Se non vede piu' lo schermo per 1 secondo, il mouse torna libero. "
                            "Il tasto Pausa/Interr o il pulsante Pausa lo liberano subito; per riprendere punta lo schermo e tieni "
                            "premuto il grilletto per un secondo e mezzo.")

    def _show_sensor(self, on):
        """Semaforo della sensor bar: c'è solo se è in uso; gli altri due si dividono lo spazio."""
        for w in (self.lamps["sensor"][0], self.lamps["sensor"][2]):
            w.grid() if on else w.grid_remove()
        self.columnconfigure(1, weight=1 if on else 0, uniform="lamp" if on else "")

    def show(self, lights, control, paused):
        if (lights.get("sensor") != "spento") != bool(self.lamps["sensor"][0].winfo_manager()):
            self._show_sensor(lights.get("sensor") != "spento")
        for key, (c, item, _) in self.lamps.items():
            c.itemconfigure(item, fill=COLORS.get(lights.get(key), COLORS["spento"]))
        text, bg = (("IN PAUSA - tieni premuto il grilletto per riprendere", "#808080") if paused else
                    ("LA PISTOLA COMANDA IL MOUSE", "#2e9e44") if control else
                    ("Mouse libero - servono webcam e monitor verdi" if lights.get("sensor") == "spento" else
                     "Mouse libero - servono tre semafori verdi", "#5f6b76"))
        self.owner.configure(text=text, bg=bg)
