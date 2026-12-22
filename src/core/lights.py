"""Tre semafori: webcam, sensor bar, monitor. Con tre verdi insieme la pistola prende il controllo del mouse.
Per prenderlo servono tutti e tre; per tenerlo basta continuare a vedere lo schermo (mirando in basso i LED escono
dall'inquadratura). Si perde dopo HOLD_S secondi senza mira.
Senza sensor bar (use_sensor falso) il suo semaforo è spento e bastano webcam e monitor."""
RED, YELLOW, GREEN, OFF = "rosso", "giallo", "verde", "spento"

ACQUIRE_S = 0.4          # tre verdi di fila per questo tempo: si prende il controllo
HOLD_S = 1.0             # senza mira per questo tempo: si lascia il controllo
LED_HOLD_S = 0.5         # piccoli buchi nel riconoscimento dei LED non spengono il semaforo
BORDER_HOLD_S = 3.0      # il bordo sullo schermo resta acceso per questo tempo dopo l'ultima volta che è servito


class Lights:
    def __init__(self, use_sensor=True):
        self.use_sensor = use_sensor
        self.webcam = self.monitor = RED
        self.sensor = RED if use_sensor else OFF
        self.control = False
        self.t_led = self.t_aim = self.t_border = -100.0
        self.t_green = None

    def update(self, t, sees_light, led_seen, monitor_ok, monitor_candidate, aim_ok):
        """sees_light: l'immagine non è buia; monitor_ok: schermo riconosciuto con certezza; monitor_candidate: c'è
        qualcosa che gli somiglia; aim_ok: punto mirato disponibile. Restituisce True se il controllo è cambiato."""
        if led_seen:
            self.t_led = t
        self.webcam = GREEN if sees_light else YELLOW
        self.sensor = OFF if not self.use_sensor else GREEN if t - self.t_led <= LED_HOLD_S else RED
        self.monitor = GREEN if monitor_ok or (self.control and aim_ok) else YELLOW if monitor_candidate else RED
        all_green = self.webcam == self.monitor == GREEN and self.sensor in (GREEN, OFF)
        self.t_green = (t if self.t_green is None else self.t_green) if all_green else None
        before = self.control
        if aim_ok:
            self.t_aim = t
        if self.control:
            self.control = t - self.t_aim <= HOLD_S
        else:
            self.control = self.t_green is not None and t - self.t_green >= ACQUIRE_S
        if self.control or self.sensor == GREEN or (not self.use_sensor and sees_light):
            self.t_border = t
        return self.control != before

    def webcam_lost(self):
        changed = self.control
        self.__init__(self.use_sensor)
        return changed

    def border_needed(self, t):
        """Il bordo bianco serve appena si vede la sensor bar: è lui che fa riconoscere il monitor.
        Senza sensor bar basta che la webcam veda luce (con la pistola posata vede nero e il bordo si spegne)."""
        return t - self.t_border <= BORDER_HOLD_S
