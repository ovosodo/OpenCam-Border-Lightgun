"""Copertine dei giochi: cartella copertine\\<nome rom>.png (o .jpg, .jpeg, .webp) accanto al programma."""
from PIL import Image, ImageTk

from core.config import ROOT

COVERS = ROOT / "copertine"
EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


def find_cover(rom):
    """Percorso della copertina, oppure None."""
    return next((p for p in (COVERS / (rom + ext) for ext in EXTENSIONS) if p.is_file()), None)


class CoverCache:
    """Carica le copertine ridimensionate solo quando servono. None = copertina assente."""
    def __init__(self):
        self.images = {}

    def clear(self):
        self.images.clear()

    def forget(self, rom):
        for key in [k for k in self.images if k[0] == rom]:
            del self.images[key]

    def get(self, rom, size):
        key = (rom, size)
        if key not in self.images:
            if len(self.images) > 400:                    # limita la memoria con raccolte molto grandi
                self.images.clear()
            self.images[key] = self._load(rom, size)
        return self.images[key]

    @staticmethod
    def _load(rom, size):
        path = find_cover(rom)
        if path is None:
            return None
        try:
            with Image.open(path) as im:
                im = im.convert("RGBA")
        except (OSError, ValueError):
            return None
        scale = min(size[0] / im.width, size[1] / im.height)
        return ImageTk.PhotoImage(im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale)))))
