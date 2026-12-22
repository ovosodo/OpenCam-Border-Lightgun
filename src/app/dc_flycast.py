"""Dreamcast with Flycast. As with Mesen we use a copy in ROOT/emulators/flycast with our settings; the saves (VMU)
stay there too. The picture is 4:3 at full height and Flycast computes the aim on it: no correction."""
from app.emu_copy import own_copy

LIGHT_GUN, VMU, NONE = 7, 1, 10                           # Dreamcast devices as Flycast numbers them
CROSSHAIR = 0xC00000FF                                    # red crosshair, slightly transparent (ABGR)
SETTINGS = {
    "config": {"rend.Resolution": 960, "rend.CrossHairColor1": CROSSHAIR, "Dreamcast.Language": 1,
               "Dreamcast.AutoLoadState": "no", "Dreamcast.AutoSaveState": "no",
               "FetchBoxart": "no", "DiscordPresence": "no", "UploadCrashLogs": "no"},
    "input": {"device1": LIGHT_GUN, "device1.1": VMU, "device1.2": NONE, "device2": NONE, "RawInput": "no"},
    "network": {"DCNet": "no", "EnableUPnP": "no"},
    "window": {"fullscreen": "yes"},
}
# SDL codes: V = reload (shot off screen), C = Start, X = B button, arrows = D-pad. The trigger is the left click.
KEYS = ("25:reload", "6:btn_start", "27:btn_b", "82:btn_dpad1_up", "81:btn_dpad1_down", "80:btn_dpad1_left", "79:btn_dpad1_right")


def find_bios(exe):
    """Folder with dc_boot.bin: next to Flycast, or in a BIOS folder there or one level up. None = Flycast built-in BIOS."""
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
        settings["config"]["Dreamcast.BiosPath"] = bios.as_posix()    # with "\\" Flycast would read escape codes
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
