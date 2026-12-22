"""Procedura guidata mostrata al centro dello schermo bersaglio.
Avanza da sola quando la condizione del passo è soddisfatta, oppure con INVIO / n.
Il testo è grigio scuro (sotto la soglia del rilevatore) per non disturbare il tracking."""

STEPS = ["inquadra", "esposizione", "colori", "mira", "salva"]


class Guide:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.step = 0
        self.saved = False
        self._colors_streak = 0

    @property
    def name(self):
        return STEPS[self.step]

    def next(self):
        self.step = min(self.step + 1, len(STEPS) - 1)

    def goto(self, name):
        self.step = STEPS.index(name)

    def update(self, det, ring_streak, cam_auto_exposure, corners_enabled=True):
        """Avanzamento automatico; chiamata a ogni fotogramma elaborato."""
        if self.name == "colori" and not corners_enabled:
            self.next()              # angoli colorati spenti: passo saltato
        if self.name == "inquadra" and ring_streak >= 15 and not cam_auto_exposure:
            self.goto("colori")      # esposizione già manuale (config salvata): salta la ricerca
        if self.name == "colori":
            self._colors_streak = self._colors_streak + 1 if det.color_matches == 4 else 0
            if self._colors_streak >= 30:
                self.next()

    def lines(self, det, st, cfg, cam):
        out = self._lines(det, st, cfg, cam)
        if self.name != "salva":
            out.append("[ INVIO = salta questo passo ]")
        if self.name in ("colori", "mira", "salva") and not (det and det.ok):
            out.insert(1, "!! BORDO NON VISTO: inquadra tutto il monitor (premi X per rifare l'esposizione) !!")
        return out

    def _lines(self, det, st, cfg, cam):
        n = f"PASSO {self.step + 1}/{len(STEPS)}"
        ring = "anello completo" if (det and det.ok and det.inner is not None) else \
            ("solo contorno esterno" if (det and det.ok) else "non trovato")
        if self.name == "inquadra":
            return [f"{n} - INQUADRA IL MONITOR",
                    "Punta la webcam in modo che tutto il bordo bianco sia visibile.",
                    "Distanza consigliata 70-80 cm. Tienila ferma un momento.",
                    f"Bordo: {ring}"]
        if self.name == "esposizione":
            return [f"{n} - RICERCA ESPOSIZIONE",
                    "NON muovere la webcam: circa 15 secondi.",
                    "Lo schermo resta fermo durante la ricerca, e' normale."]
        if self.name == "colori":
            if not cfg["corners"]["enabled"]:
                return [f"{n} - ANGOLI COLORATI (spenti)",
                        "Premi C per accenderli, oppure INVIO per saltare."]
            return [f"{n} - ANGOLI COLORATI: {det.color_matches if det else 0}/4 riconosciuti",
                    f"Bordo attuale {cfg['border']['thickness']} px.",
                    "Premi ] per allargare il bordo, [ per stringerlo.",
                    "Cerca lo spessore minimo con 4/4 stabile (avanza da solo).",
                    "INVIO per saltare."]
        if self.name == "mira":
            aim = "PERSO" if not (st and st.ok) else f"{st.aim[0]:.0f}, {st.aim[1]:.0f}"
            return [f"{n} - PROVA LA MIRA",
                    "Muovi e inclina la webcam: il mirino rosso deve stare",
                    "dove punta il centro della webcam.",
                    f"Mira: {aim}   |   {cam.fps:.0f} fps",
                    "INVIO quando hai finito."]
        return [f"{n} - SALVA",
                "Salvato. Premi Q per uscire." if self.saved else
                "Premi W per salvare le impostazioni, poi Q per uscire.",
                "Al prossimo avvio la webcam partira' subito."]
