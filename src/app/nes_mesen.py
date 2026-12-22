"""NES with Mesen. Mesen keeps its settings next to its exe: we use a copy in ROOT/emulators/mesen, with ours,
so the user's own one is not touched. Mesen picks the right gun (Zapper, Bandai, tablet) from its game database;
for the games it does not know the Zapper set here applies. The aim needs no correction: Mesen computes it on its picture."""
import json

from app.emu_copy import own_copy
from app.game_keys import ACTION_VK, COIN_VK, START_VK

MENU_H = 50                           # at the top, under the pointer, Mesen opens its menu: the aim stops before it (the picture is lower)
PAD = {"Start": START_VK, "Select": COIN_VK, "A": ACTION_VK, "B": ACTION_VK}
SETTINGS = {
    "ConfigUpgrade": 5,                                   # settings already complete: no setup wizard
    # 4:3 at integer multiples: around the picture there is the black where the white border goes
    "Video": {"AspectRatio": "Standard", "FullscreenForceIntegerScale": True, "UseExclusiveFullscreen": False},
    "Input": {"HidePointerForLightGuns": False},
    "Nes": {"AutoConfigureInput": True,
            # V is A and B (grenades) and also Select, to scroll the menus with the gun alone
            "Port1": {"Type": "NesController", "Mapping1": PAD, "Mapping2": {"Select": ACTION_VK}},
            "Port2": {"Type": "NesZapper"}},
    "Preferences": {"SingleInstance": False, "AutomaticallyCheckForUpdates": False, "ConfirmExitResetPower": False,
                    "PauseWhenInBackground": True,
                    "ShortcutKeys": [{"Shortcut": "Pause", "KeyCombination": {}, "KeyCombination2": {}}]},      # Esc closes the game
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
