"""Icona nella tray di Windows (pystray): colore = stato, menu con i comandi principali.
Nota: i menu della tray di Windows non supportano tooltip; il tooltip dell'icona mostra lo stato."""
import pystray
from PIL import Image, ImageDraw

from app.window import COLORS, STATUS_TEXT


def make_icon_image(color):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, 60, 60), fill=color, outline="white", width=3)
    d.line((32, 12, 32, 52), fill="white", width=4)
    d.line((12, 32, 52, 32), fill="white", width=4)
    return img


class Tray:
    def __init__(self, engine, window, on_quit):
        self.engine, self.window = engine, window
        self.last = None
        menu = pystray.Menu(
            pystray.MenuItem("Mostra finestra", self._show, default=True),
            pystray.MenuItem("Pausa", self._pause, checked=lambda i: self.engine.snapshot()[0]["paused"]),
            pystray.MenuItem("Solo sensor bar", self._sensor,
                             checked=lambda i: self.engine.snapshot()[0]["sensor_only"]),
            pystray.MenuItem("Ricerca esposizione", lambda: self.engine.send("sweep")),
            pystray.MenuItem("Esci", lambda: on_quit()),
        )
        self.icon = pystray.Icon("OpenCamLightgun", make_icon_image("#808080"), "OpenCam Lightgun", menu)

    def _show(self):
        self.window.want_show = True

    def _pause(self):
        self.engine.send("pause", not self.engine.snapshot()[0]["paused"])

    def _sensor(self):
        self.engine.send("sensor_only", not self.engine.snapshot()[0]["sensor_only"])

    def start(self):
        self.icon.run_detached()

    def update(self):
        st = self.engine.snapshot()[0]["status"]
        if st != self.last:
            self.last = st
            self.icon.icon = make_icon_image(COLORS.get(st, "#808080"))
            self.icon.title = "OpenCam Lightgun - " + STATUS_TEXT.get(st, st)

    def stop(self):
        self.icon.stop()
