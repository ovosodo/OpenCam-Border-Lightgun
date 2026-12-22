"""NES con Mesen. Mesen tiene le impostazioni accanto al suo exe: ne usiamo una copia in ROOT/emulatori/mesen, con le nostre,
così quello dell'utente non viene toccato. La pistola giusta (Zapper, Bandai, tavoletta) la sceglie Mesen dal suo archivio dei giochi;
per quelli che non conosce vale la Zapper impostata qui. La mira non va corretta: Mesen la calcola sulla sua immagine."""
import json

from app.emu_copy import own_copy
from app.game_keys import ACTION_VK, COIN_VK, START_VK

MENU_H = 50                           # in alto, sotto il puntatore, Mesen apre il suo menu: la mira si ferma prima (l'immagine è più giù)
PAD = {"Start": START_VK, "Select": COIN_VK, "A": ACTION_VK, "B": ACTION_VK}
SETTINGS = {
    "ConfigUpgrade": 5,                                   # impostazioni già complete: niente configurazione guidata
    # 4:3 a multipli interi: attorno all'immagine resta il nero dove va la cornice bianca
    "Video": {"AspectRatio": "Standard", "FullscreenForceIntegerScale": True, "UseExclusiveFullscreen": False},
    "Input": {"HidePointerForLightGuns": False},
    "Nes": {"AutoConfigureInput": True,
            # V vale A e B (granate) e anche Select, per scorrere i menu con la sola pistola
            "Port1": {"Type": "NesController", "Mapping1": PAD, "Mapping2": {"Select": ACTION_VK}},
            "Port2": {"Type": "NesZapper"}},
    "Preferences": {"SingleInstance": False, "AutomaticallyCheckForUpdates": False, "ConfirmExitResetPower": False,
                    "PauseWhenInBackground": True,
                    "ShortcutKeys": [{"Shortcut": "Pause", "KeyCombination": {}, "KeyCombination2": {}}]},      # Esc chiude il gioco
}


def command(exe, rom):
    copy = own_copy(exe, "mesen", "Mesen.exe")
    (copy.parent / "settings.json").write_text(json.dumps(SETTINGS, indent=2), encoding="utf-8")
    return [str(copy), str(rom), "--fullscreen", "--doNotSaveSettings"]


def aim(x, y, w, h):
    return x, max(y, MENU_H)


HELP = (("LEFT", "shoot"), ("RIGHT", "A + B + Select: grenade, next menu item"), ("MIDDLE", "Start / pause"), ("HOLD MIDDLE", "exit"))


SYSTEM = {
    "label": "NES", "program": "Mesen", "exe": "Mesen.exe", "ext": (".zip", ".nes"),
    "command": command, "buttons": lambda name: {}, "aim": aim, "pixel": None, "pointer": lambda proc, name: None, "help": lambda name: HELP,
    "covers": "https://raw.githubusercontent.com/libretro-thumbnails/Nintendo_-_Nintendo_Entertainment_System/master/",
}
