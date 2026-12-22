"""Emulators besides MAME. Every system has an entry in SYSTEMS; one of its games is called "key/file name" (e.g. "snes/Tin Star (USA)"),
MAME ones only by the ROM name. To add a system: a new entry with its start function."""
import ctypes
import os
import re
import subprocess
from ctypes import wintypes
from pathlib import Path

from app.game_keys import ACTION_VK
from app import dc_flycast, nes_mesen, psx_duckstation, snes_pointer
from core.config import ROOT

VK_C, VK_V = 0x43, 0x56
WM_CLOSE = 0x0010
MAME = "MAME"


# ---------- SNES (Snes9x)
# 16 = small white square with a red cross: visible on light and dark backgrounds
CROSSHAIR = "16 Red/White"
SNES_CONF = {
    "Config": {"Lock": "TRUE"},                           # so Snes9x rewrites neither this file nor the user's one
    "Controls": {"SuperscopeCrosshair": CROSSHAIR, "Justifier1Crosshair": CROSSHAIR, "MacsRifleCrosshair": CROSSHAIR},
    # 4:3 aspect and height at integer multiples: around the picture there is the black where the white border goes
    "Display\\Win": {"Stretch:Enabled": "TRUE", "Stretch:MaintainAspectRatio": "TRUE", "Stretch:IntegerScaling": "TRUE",
                     "Stretch:AspectRatioBaseWidth": "299", "Fullscreen:EmulateFullscreen": "TRUE"},
    # the space bar is the trigger: it must not also be a controller key
    "Controls\\Win": {"Joypad1:Start": "C", "Joypad1:Select": "X", "Joypad1:A": "Unassigned", "Joypad1:B": "Unassigned",
                      "Joypad1:X": "Unassigned", "Joypad1:Y": "Unassigned", "Joypad1:L": "Unassigned", "Joypad1:R": "Unassigned"},
    "Controls\\Win\\Hotkeys": {"Key:ScopePause": "C", "Mods:ScopePause": "none"},
}


# Justifier (Lethal Enforcers): for Snes9x, X of controller 1 = aim off screen and A = shoot. Together, on V, they are the reload.
# Controller Start also counts as "off screen": it must be removed, the gun Start is the right button (_snes_buttons).
SNES_JUSTIFIER_PAD = {**SNES_CONF["Controls\\Win"], "Joypad1:X": "V", "Joypad1:A": "V", "Joypad1:Start": "Unassigned"}
# mouse games: they have no pause, C pauses the emulator
SNES_MOUSE_KEYS = {"Key:Pause": "C", "Mods:Pause": "none", "Key:ScopePause": "Unassigned", "Mods:ScopePause": "none"}


def _snes_gun(name):
    """Original gun of the game: almost all use the Super Scope; some have only the mouse."""
    if snes_pointer.writer(name):
        return "mouse1"
    n = re.sub(r"[^a-z0-9]", "", name.casefold())
    return "justifier" if "lethalenforcers" in n else "macsrifle" if "macs" in n else "superscope"


def _merge_conf(text, changes):
    """Changes the given entries in a sectioned .conf file, leaving the rest as it is; adds the missing ones."""
    left, out, section = {s: dict(v) for s, v in changes.items()}, [], None

    def flush():
        out.extend(f"{k} = {v}" for k, v in left.pop(section, {}).items())
    for line in text.splitlines():
        head = re.match(r"\[(.+)\]\s*$", line)
        if head:
            flush()
            section = head.group(1)
        else:
            key = line.split("=", 1)[0].strip()
            if "=" in line and key in left.get(section, {}):
                line = f"{key} = {left[section].pop(key)}"
        out.append(line)
    flush()
    for section in list(left):
        out.append(f"[{section}]")
        flush()
    return "\n".join(out) + "\n"


def _snes_command(exe, rom):
    """Starts from the user's settings (audio, filters...) and puts the gun ones on top, in a file of ours."""
    mine, conf = exe.parent / "snes9x.conf", ROOT / "emulators" / "snes9x.conf"
    base = mine.read_text(encoding="utf-8", errors="replace") if mine.is_file() else ""
    conf.parent.mkdir(exist_ok=True)
    gun = _snes_gun(rom.stem)
    keys = dict(SNES_CONF)
    if gun == "mouse1":
        keys["Controls\\Win\\Hotkeys"] = SNES_MOUSE_KEYS
    elif gun == "justifier":
        keys["Controls\\Win"] = SNES_JUSTIFIER_PAD
    conf.write_text(_merge_conf(base, keys), encoding="utf-8")
    ports = ["-port1", gun, "-port2", "pad2"] if gun == "mouse1" else ["-port2", gun]
    return [str(exe), "-conf", str(conf), "-fullscreen", "-hidemenu", *ports, str(rom)]


def _snes_buttons(name):
    """Keyboard keys -> mouse buttons: for Snes9x the right one is Cursor (Super Scope) or Start (Justifier)."""
    return {"superscope": {VK_V: "right"}, "mouse1": {VK_V: "right"},
            "justifier": {VK_C: "right"}}.get(_snes_gun(name), {})


def _snes_help(name):
    """Only for mouse games: there the gun Start is the emulator pause."""
    if _snes_gun(name) != "mouse1":
        return ()
    return (("LEFT", "shoot"), ("RIGHT", "right mouse button: grenade / special"), ("MIDDLE", "pause"), ("HOLD MIDDLE", "exit"))


def _snes_pixel(x, y, w, h):
    """Aim point -> pixel of the SNES 256x224 picture, drawn as SNES_CONF says."""
    k = max(int(h) // 224, 1)
    return (x - w / 2) / (299 * k) * 256 + 128, (y - h / 2) / k + 112


def _snes_pointer(proc, name):
    """For mouse games: link that moves the game pointer. None for gun games."""
    return snes_pointer.Pointer(proc, name) if snes_pointer.writer(name) else None


def _snes_aim(x, y, w, h):
    """Aim point -> where to put the mouse. Snes9x computes the aim as if the picture were 8:7 wide and as tall as the screen,
    while with SNES_CONF it is 4:3 and an integer multiple of 224 lines tall: without this correction the shot drifts vertically."""
    k = max(int(h) // 224, 1)
    mx = w / 2 + (x - w / 2) * (h * 256 / 224) / (299 * k)
    my = h / 2 + (y - h / 2) * h / (224 * k)
    return min(max(mx, 0), w - 1), min(max(my, 0), h - 1)


SYSTEMS = {
    "snes": {"label": "SNES", "program": "Snes9x", "exe": "snes9x*.exe", "ext": (".zip", ".sfc", ".smc"),
             "command": _snes_command, "buttons": _snes_buttons, "aim": _snes_aim,
             "pixel": _snes_pixel, "pointer": _snes_pointer, "help": _snes_help,
             "covers": "https://raw.githubusercontent.com/libretro-thumbnails/Nintendo_-_Super_Nintendo_Entertainment_System/master/"},
    "nes": nes_mesen.SYSTEM,
    "dc": dc_flycast.SYSTEM,
    "psx": psx_duckstation.SYSTEM,
}


# ---------- common to all systems
def split(game):
    """"snes/Tin Star (USA)" -> ("snes", "Tin Star (USA)"); MAME game -> (None, name)."""
    key, sep, name = game.partition("/")
    return (key, name) if sep and key in SYSTEMS else (None, game)


def label(game):
    key = split(game)[0]
    return SYSTEMS[key]["label"] if key else MAME


def exe_path(cfg, key):
    exe = cfg.get("emulators", {}).get(key, {}).get("exe") or ""
    return Path(exe) if exe and Path(exe).is_file() else None


def find_exe(folder, key):
    return next(iter(sorted(Path(folder).glob(SYSTEMS[key]["exe"]))), None)


def _roms(exe, key):
    folder = next((p for p in exe.parent.iterdir() if p.is_dir() and p.name.lower() == "roms"), None)
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in SYSTEMS[key]["ext"]) if folder else []


def list_games(cfg):
    """[(game, title)] of all configured systems. The title is without "(USA)" and the like, unless that creates duplicates."""
    games = []
    for key in SYSTEMS:
        exe = exe_path(cfg, key)
        names = [p.stem for p in _roms(exe, key)] if exe else []
        short = {n: re.sub(r"\s*[(\[][^)\]]*[)\]]", "", n).strip() or n for n in names}
        count = list(short.values())
        games += [(f"{key}/{n}", short[n] if count.count(short[n]) == 1 else n) for n in dict.fromkeys(names)]
    return games


def launch(cfg, game, log):
    """Starts the game in full screen. None if it fails."""
    key, name = split(game)
    exe = exe_path(cfg, key)
    rom = next((p for p in _roms(exe, key) if p.stem == name), None) if exe else None
    if rom is None:
        log(f"{name}: file not found in the {SYSTEMS[key]['label']} folder")
        return None
    try:
        cmd = SYSTEMS[key]["command"](exe, rom)
        log(f"Starting {SYSTEMS[key]['program']}: " + " ".join(cmd))
        return subprocess.Popen(cmd, cwd=str(exe.parent))
    except OSError as e:
        log(f"{SYSTEMS[key]['program']} not started: {e}")
        return None


def buttons(game):
    key, name = split(game)
    return SYSTEMS[key]["buttons"](name) if key else {}


def action_key(game, fx):
    """Key to send with the gun right button; some games change it depending on the aim point (fx from 0 to 1)."""
    key, name = split(game)
    return SYSTEMS[key]["action_key"](name, fx) if key and "action_key" in SYSTEMS[key] else ACTION_VK


def help_lines(game):
    """Gun controls to show next to the picture, in English, for games that have special ones: ((button, action), ...)."""
    key, name = split(game)
    return SYSTEMS[key]["help"](name) if key and "help" in SYSTEMS[key] else ()


class Aimer:
    """Brings the aim into the running game: moves the mouse or, in mouse games, their pointer directly."""

    def __init__(self, game, proc, mon, log):
        key, name = split(game)
        self.pid, self.size, self.sys = proc.pid, (mon["w"], mon["h"]), SYSTEMS[key]
        self.pointer = self.sys["pointer"](proc, name)
        if self.pointer:
            log(f"{name}: mouse game, " + (f"aim not available: {self.pointer.error}" if self.pointer.error else
                                                "the aim moves the game pointer"))

    def move(self, x, y, mouse):
        """x, y = aim point in monitor pixels."""
        if self.pointer:
            self.pointer.move(*self.sys["pixel"](x, y, *self.size))
        else:
            mouse.move(*self.sys["aim"](x, y, *self.size))

    def close(self):
        if self.pointer:
            self.pointer.close()


def close(proc):
    """Closes the program as with the window X, so it saves the game progress."""
    if os.name != "nt":
        return
    u = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        if pid.value == proc.pid and u.IsWindowVisible(wintypes.HWND(hwnd)):
            u.PostMessageW(wintypes.HWND(hwnd), WM_CLOSE, 0, 0)
        return True
    u.EnumWindows(each, 0)
