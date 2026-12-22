"""PlayStation con DuckStation. Come per Mesen e Flycast usiamo una copia in ROOT/emulatori/duckstation con le nostre impostazioni; lì
restano anche i salvataggi (memory card). L'immagine è 4:3 a tutta altezza e DuckStation calcola la mira su quella: nessuna correzione."""
import re

from app.emu_copy import own_folder
from app.game_keys import ACTION_VK

PROGRAM = ("QtPlugins", "resources", "translations")      # sottocartelle del programma: il resto (ROMS, salvataggi) non si copia
# pistola del gioco secondo l'archivio di DuckStation (resources/gamedb.yaml); per tutti gli altri è la GunCon
JUSTIFIER = ("cryptkiller", "lethalenforcers", "hornedowl", "diehardtrilogyusa", "diehardtrilogyeurope", "diehardtrilogyjapan")
NO_GUN = ("galaxian3", "moorhen3")                        # solo mouse o controller
PEDAL = ("timecrisis",)                                   # si ricarica uscendo dal riparo, con i pulsanti della GunCon
WALK = ("residentevilsurvivor", "biohazardgunsurvivor")   # A e B girano, lo sparo fuori schermo cammina (due rapidi: indietro)
LEFT_VK, RIGHT_VK, SIDE = 0x5A, 0x58, 0.3                  # Z e X; parte dello schermo, a ogni lato, che fa girare
AIM = {"Pointer": "Pointer-0", "Trigger": "Pointer-0/LeftButton", "CrosshairColor": "ff3030"}
ARROWS = {d: f"Keyboard/{d}Arrow" for d in ("Up", "Down", "Left", "Right")}
SETTINGS = {
    "Main": {"SettingsVersion": 3, "SetupWizardIncomplete": "false", "ConfirmPowerOff": "false", "SaveStateOnExit": "false",
             "PauseOnFocusLoss": "true", "DoubleClickTogglesFullscreen": "false"},      # due colpi rapidi sono un doppio clic
    "AutoUpdater": {"CheckAtStartup": "false"},
    "GPU": {"ResolutionScale": 4},
    "Display": {"AspectRatio": "4:3"},
}


def pads(name):
    """Impostazioni delle porte 1 e 2: V = ricarica o pedale, C = Start, Z e X = i due pulsanti della pistola.
    La GunCon non ha Start: molti giochi usano A e B insieme, altri un controller nella porta 2. C fa entrambe le cose."""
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
    """Tasto del pulsante destro. Nei giochi in cui si cammina lo decide la mira (fx: 0 = sinistra, 1 = destra, None = non vista):
    ai lati gira da quella parte, altrimenti avanza."""
    if fx is None or not any(g in _plain(name) for g in WALK):
        return ACTION_VK
    return LEFT_VK if fx < SIDE else RIGHT_VK if fx > 1 - SIDE else ACTION_VK


def help_lines(name):
    """Comandi da mostrare accanto all'immagine: solo con la GunCon, che ha A e B invece di Start."""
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
    """Righe "voce = valore"; con più valori la voce si ripete, e DuckStation li accetta tutti."""
    return "".join(f"{k} = {x}\n" for k, v in values.items() for x in (v if isinstance(v, list) else [v]))


def find_bios(exe):
    """Cartella con i BIOS della PlayStation (scph*.bin): accanto a DuckStation o in una cartella BIOS lì o un livello sopra."""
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
