"""PlayStation with DuckStation. As for Mesen and Flycast we use a copy in ROOT/emulators/duckstation with our settings; the saves
(memory cards) stay there too. The picture is 4:3 at full height and DuckStation computes the aim on it: no correction."""
import re

from app.emu_copy import own_folder
from app.game_keys import ACTION_VK

PROGRAM = ("QtPlugins", "resources", "translations")      # program subfolders: the rest (ROMS, saves) is not copied
# gun of the game according to the DuckStation database (resources/gamedb.yaml); for all others it is the GunCon
JUSTIFIER = ("cryptkiller", "lethalenforcers", "hornedowl", "diehardtrilogyusa", "diehardtrilogyeurope", "diehardtrilogyjapan")
NO_GUN = ("galaxian3", "moorhen3")                        # mouse or controller only
PEDAL = ("timecrisis",)                                   # reload by leaving cover, with the GunCon buttons
WALK = ("residentevilsurvivor", "biohazardgunsurvivor")   # A and B turn, the off-screen shot walks (two quick ones: back)
LEFT_VK, RIGHT_VK, SIDE = 0x5A, 0x58, 0.3                  # Z and X; part of the screen, on each side, that turns
AIM = {"Pointer": "Pointer-0", "Trigger": "Pointer-0/LeftButton", "CrosshairColor": "ff3030"}
ARROWS = {d: f"Keyboard/{d}Arrow" for d in ("Up", "Down", "Left", "Right")}
SETTINGS = {
    "Main": {"SettingsVersion": 3, "SetupWizardIncomplete": "false", "ConfirmPowerOff": "false", "SaveStateOnExit": "false",
             "PauseOnFocusLoss": "true", "DoubleClickTogglesFullscreen": "false"},      # two quick shots are a double click
    "AutoUpdater": {"CheckAtStartup": "false"},
    "GPU": {"ResolutionScale": 4},
    "Display": {"AspectRatio": "4:3"},
}


def pads(name):
    """Settings of ports 1 and 2: V = reload or pedal, C = Start, Z and X = the two gun buttons.
    The GunCon has no Start: many games use A and B together, others a controller in port 2. C does both."""
    n = _plain(name)
    if any(g in n for g in NO_GUN):
        return {"Pad1": {"Type": "DigitalController", "Cross": "Keyboard/V", "Circle": "Keyboard/X", "Start": "Keyboard/C", **ARROWS}}
    if any(g in n for g in JUSTIFIER):
        return {"Pad1": {"Type": "Justifier", **AIM, "ShootOffscreen": "Keyboard/V", "Start": "Keyboard/C", "Back": "Keyboard/X"}}
    keys = {"A": ["Keyboard/Z", "Keyboard/C"], "B": ["Keyboard/X", "Keyboard/C"]}
    if any(g in n for g in PEDAL):
        keys["A"].append("Keyboard/V")
    else:
        keys["ShootOffscreen"] = "Keyboard/V"
    return {"Pad1": {"Type": "GunCon", **AIM, **keys}, "Pad2": {"Type": "DigitalController", "Start": "Keyboard/C", **ARROWS}}


def _plain(name):
    return re.sub(r"[^a-z0-9]", "", name.casefold())


def action_key(name, fx):
    """Key for the right button. In games where you walk the aim decides it (fx: 0 = left, 1 = right, None = not seen):
    at the sides it turns that way, otherwise it moves forward."""
    if fx is None or not any(g in _plain(name) for g in WALK):
        return ACTION_VK
    return LEFT_VK if fx < SIDE else RIGHT_VK if fx > 1 - SIDE else ACTION_VK


def help_lines(name):
    """Controls to show next to the picture: only with the GunCon, which has A and B instead of Start."""
    if pads(name)["Pad1"]["Type"] != "GunCon":
        return ()
    n = _plain(name)
    if any(g in n for g in WALK):
        right = (("HOLD RIGHT", "aim center: walk\naim left / right: turn"), ("RIGHT x2", "step back"))
    elif any(g in n for g in PEDAL):
        right = (("HOLD RIGHT", "pedal (button A)"),)
    else:
        right = (("RIGHT", "reload (off-screen shot)"),)
    return (("LEFT", "shoot"), *right, ("MIDDLE", "A + B together / Start"), ("HOLD MIDDLE", "exit"))


def _lines(values):
    """Lines "key = value"; with several values the key is repeated, and DuckStation accepts them all."""
    return "".join(f"{k} = {x}\n" for k, v in values.items() for x in (v if isinstance(v, list) else [v]))


def find_bios(exe):
    """Folder with the PlayStation BIOS files (scph*.bin): next to DuckStation or in a BIOS folder there or one level up."""
    for base in (exe.parent, exe.parent.parent):
        for sub in ("bios", "bios/psx", ""):
            if any((base / sub).glob("scph*.bin")):
                return (base / sub).resolve()
    return None


def command(exe, rom):
    copy = own_folder(exe, "duckstation", PROGRAM)
    settings, bios = {**SETTINGS, **pads(rom.stem)}, find_bios(exe)
    if bios:
        settings["BIOS"] = {"SearchDirectory": bios}
    (copy.parent / "portable.txt").touch()
    text = "\n".join(f"[{s}]\n" + _lines(values) for s, values in settings.items())
    (copy.parent / "settings.ini").write_text(text, encoding="utf-8")
    return [str(copy), "-batch", "-nogui", "-fullscreen", "-fastboot", "--", str(rom)]


SYSTEM = {
    "label": "PlayStation", "program": "DuckStation", "exe": "duckstation*.exe", "ext": (".chd", ".cue", ".pbp"),
    "command": command, "buttons": lambda name: {}, "aim": lambda x, y, w, h: (x, y), "pixel": None, "pointer": lambda proc, name: None,
    "action_key": action_key, "help": help_lines,
    "covers": "https://raw.githubusercontent.com/libretro-thumbnails/Sony_-_PlayStation/master/",
}
