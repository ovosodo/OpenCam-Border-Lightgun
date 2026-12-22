"""Dreamcast con Flycast. Come per Mesen usiamo una copia in ROOT/emulatori/flycast con le nostre impostazioni; lì restano anche
i salvataggi (VMU). L'immagine è 4:3 a tutta altezza e Flycast calcola la mira su quella: nessuna correzione."""
from app.emu_copy import own_copy

LIGHT_GUN, VMU, NONE = 7, 1, 10                           # dispositivi Dreamcast secondo Flycast
CROSSHAIR = 0xC00000FF                                    # mirino rosso un po' trasparente (ABGR)
SETTINGS = {
    "config": {"rend.Resolution": 960, "rend.CrossHairColor1": CROSSHAIR, "Dreamcast.Language": 1,
               "Dreamcast.AutoLoadState": "no", "Dreamcast.AutoSaveState": "no",
               "FetchBoxart": "no", "DiscordPresence": "no", "UploadCrashLogs": "no"},
    "input": {"device1": LIGHT_GUN, "device1.1": VMU, "device1.2": NONE, "device2": NONE, "RawInput": "no"},
    "network": {"DCNet": "no", "EnableUPnP": "no"},
    "window": {"fullscreen": "yes"},
}
# codici SDL: V = ricarica (sparo fuori schermo), C = Start, X = pulsante B, frecce = croce direzionale. Il grilletto è il clic sinistro.
KEYS = ("25:reload", "6:btn_start", "27:btn_b", "82:btn_dpad1_up", "81:btn_dpad1_down", "80:btn_dpad1_left", "79:btn_dpad1_right")


def find_bios(exe):
    """Cartella con dc_boot.bin: accanto a Flycast, o in una cartella BIOS lì o un livello sopra. None = BIOS interno di Flycast."""
    for base in (exe.parent, exe.parent.parent):
        for sub in ("", "data", "bios", "bios/dc", "dc"):
            if (base / sub / "dc_boot.bin").is_file():
                return base / sub
    return None


def _ini(sections):
    return "\n".join(f"[{s}]\n" + "".join(f"{k} = {v}\n" for k, v in values.items()) for s, values in sections.items())


def command(exe, rom):
    copy = own_copy(exe, "flycast", "flycast.exe")
    settings, bios = {k: dict(v) for k, v in SETTINGS.items()}, find_bios(exe)
    if bios:
        settings["config"]["Dreamcast.BiosPath"] = bios.as_posix()    # con "\\" Flycast leggerebbe dei codici speciali
    (copy.parent / "emu.cfg").write_text(_ini(settings), encoding="utf-8", newline="\n")
    keys = {"digital": {f"bind{i}": k for i, k in enumerate(KEYS)}, "emulator": {"mapping_name": "Keyboard", "version": 3}}
    (copy.parent / "mappings").mkdir(exist_ok=True)
    (copy.parent / "mappings" / "SDL_Keyboard.cfg").write_text(_ini(keys), encoding="utf-8", newline="\n")
    return [str(copy), str(rom)]


SYSTEM = {
    "label": "Dreamcast", "program": "Flycast", "exe": "flycast*.exe", "ext": (".chd", ".gdi", ".cdi"),
    "command": command, "buttons": lambda name: {}, "aim": lambda x, y, w, h: (x, y), "pixel": None, "pointer": lambda proc, name: None,
    "covers": "https://raw.githubusercontent.com/libretro-thumbnails/Sega_-_Dreamcast/master/",
}
