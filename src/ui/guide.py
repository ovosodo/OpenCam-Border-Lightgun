"""Step-by-step guide shown in the middle of the target screen.
It advances by itself when the step condition is met, or with ENTER / n.
The text is dark grey (below the detector threshold) so as not to disturb tracking."""

STEPS = ["frame", "exposure", "colors", "aim", "save"]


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
        """Automatic progress; called for every processed frame."""
        if self.name == "colors" and not corners_enabled:
            self.next()              # coloured corners off: step skipped
        if self.name == "frame" and ring_streak >= 15 and not cam_auto_exposure:
            self.goto("colors")      # exposure already manual (saved config): skip the search
        if self.name == "colors":
            self._colors_streak = self._colors_streak + 1 if det.color_matches == 4 else 0
            if self._colors_streak >= 30:
                self.next()

    def lines(self, det, st, cfg, cam):
        out = self._lines(det, st, cfg, cam)
        if self.name != "save":
            out.append("[ ENTER = skip this step ]")
        if self.name in ("colors", "aim", "save") and not (det and det.ok):
            out.insert(1, "!! BORDER NOT SEEN: frame the whole monitor (press X to redo the exposure) !!")
        return out

    def _lines(self, det, st, cfg, cam):
        n = f"STEP {self.step + 1}/{len(STEPS)}"
        ring = "full ring" if (det and det.ok and det.inner is not None) else \
            ("outer contour only" if (det and det.ok) else "not found")
        if self.name == "frame":
            return [f"{n} - FRAME THE MONITOR",
                    "Point the webcam so that the whole white border is visible.",
                    "Recommended distance 70-80 cm. Hold it still for a moment.",
                    f"Border: {ring}"]
        if self.name == "exposure":
            return [f"{n} - EXPOSURE SEARCH",
                    "Do NOT move the webcam: about 15 seconds.",
                    "The screen stays still during the search, this is normal."]
        if self.name == "colors":
            if not cfg["corners"]["enabled"]:
                return [f"{n} - COLOURED CORNERS (off)",
                        "Press C to turn them on, or ENTER to skip."]
            return [f"{n} - COLOURED CORNERS: {det.color_matches if det else 0}/4 recognised",
                    f"Current border {cfg['border']['thickness']} px.",
                    "Press ] to widen the border, [ to narrow it.",
                    "Find the minimum thickness with a stable 4/4 (advances by itself).",
                    "ENTER to skip."]
        if self.name == "aim":
            aim = "LOST" if not (st and st.ok) else f"{st.aim[0]:.0f}, {st.aim[1]:.0f}"
            return [f"{n} - TEST THE AIM",
                    "Move and tilt the webcam: the red crosshair must stay",
                    "where the centre of the webcam points.",
                    f"Aim: {aim}   |   {cam.fps:.0f} fps",
                    "ENTER when you are done."]
        return [f"{n} - SAVE",
                "Saved. Press Q to quit." if self.saved else
                "Press W to save the settings, then Q to quit.",
                "At the next start the webcam will start right away."]
