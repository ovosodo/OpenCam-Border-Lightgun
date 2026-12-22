"""Three lights: webcam, sensor bar, monitor. With all three green the gun takes control of the mouse.
All three are needed to take it; to keep it, seeing the screen is enough (aiming low, the LEDs leave the frame).
It is lost after HOLD_S seconds without aim.
Without the sensor bar (use_sensor false) its light is off and webcam and monitor are enough."""
RED, YELLOW, GREEN, OFF = "red", "yellow", "green", "off"

ACQUIRE_S = 0.4          # three greens in a row for this long: control is taken
HOLD_S = 1.0             # no aim for this long: control is released
LED_HOLD_S = 0.5         # short gaps in LED detection do not turn the light off
BORDER_HOLD_S = 3.0      # the on-screen border stays on for this long after it was last needed


class Lights:
    def __init__(self, use_sensor=True):
        self.use_sensor = use_sensor
        self.webcam = self.monitor = RED
        self.sensor = RED if use_sensor else OFF
        self.control = False
        self.t_led = self.t_aim = self.t_border = -100.0
        self.t_green = None

    def update(self, t, sees_light, led_seen, monitor_ok, monitor_candidate, aim_ok):
        """sees_light: the image is not dark; monitor_ok: screen recognised for sure; monitor_candidate: something
        resembles it; aim_ok: aim point available. Returns True if control changed."""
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
        """The white border is needed as soon as the sensor bar is seen: it is what lets the monitor be recognised.
        Without the sensor bar it is enough that the webcam sees light (with the gun put down it sees black and the border turns off)."""
        return t - self.t_border <= BORDER_HOLD_S
