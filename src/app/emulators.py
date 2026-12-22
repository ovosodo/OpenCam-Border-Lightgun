"""Emulatori oltre a MAME. Ogni sistema ha una scheda in SYSTEMS; un suo gioco si chiama "chiave/nome file" (es. "snes/Tin Star (USA)"),
quelli di MAME solo con il nome della ROM. Per aggiungere un sistema: una nuova scheda con la sua funzione di avvio."""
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
# 16 = quadratino bianco con croce rossa: si vede su sfondi chiari e scuri
CROSSHAIR = "16 Red/White"
SNES_CONF = {
    "Config": {"Lock": "TRUE"},                           # così Snes9x non riscrive né questo file né quello dell'utente
    "Controls": {"SuperscopeCrosshair": CROSSHAIR, "Justifier1Crosshair": CROSSHAIR, "MacsRifleCrosshair": CROSSHAIR},
    # proporzioni 4:3 e altezza a multipli interi: attorno all'immagine resta il nero dove va la cornice bianca
    "Display\\Win": {"Stretch:Enabled": "TRUE", "Stretch:MaintainAspectRatio": "TRUE", "Stretch:IntegerScaling": "TRUE",
                     "Stretch:AspectRatioBaseWidth": "299", "Fullscreen:EmulateFullscreen": "TRUE"},
    # la barra spaziatrice è il grilletto: non deve essere anche un tasto del controller
    "Controls\\Win": {"Joypad1:Start": "C", "Joypad1:Select": "X", "Joypad1:A": "Unassigned", "Joypad1:B": "Unassigned",
                      "Joypad1:X": "Unassigned", "Joypad1:Y": "Unassigned", "Joypad1:L": "Unassigned", "Joypad1:R": "Unassigned"},
    "Controls\\Win\\Hotkeys": {"Key:ScopePause": "C", "Mods:ScopePause": "none"},
}


# Justifier (Lethal Enforcers): per Snes9x X del controller 1 = mira fuori schermo e A = sparo. Insieme, su V, sono la ricarica.
# Start del controller vale anche come "fuori schermo": va tolto, lo Start della pistola è il pulsante destro (_snes_buttons).
SNES_JUSTIFIER_PAD = {**SNES_CONF["Controls\\Win"], "Joypad1:X": "V", "Joypad1:A": "V", "Joypad1:Start": "Unassigned"}
# giochi da mouse: non hanno la pausa, C ferma l'emulatore
SNES_MOUSE_KEYS = {"Key:Pause": "C", "Mods:Pause": "none", "Key:ScopePause": "Unassigned", "Mods:ScopePause": "none"}


def _snes_gun(name):
    """Pistola originale del gioco: quasi tutti usano il Super Scope; alcuni hanno solo il mouse."""
    if snes_pointer.writer(name):
        return "mouse1"
    n = re.sub(r"[^a-z0-9]", "", name.casefold())
    return "justifier" if "lethalenforcers" in n else "macsrifle" if "macs" in n else "superscope"


def _merge_conf(text, changes):
    """Cambia le voci indicate in un file .conf a sezioni, lasciando il resto com'è; aggiunge quelle mancanti."""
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
    """Parte dalle impostazioni dell'utente (audio, filtri...) e ci mette sopra quelle della pistola, in un file nostro."""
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
    """Tasti della tastiera -> pulsanti del mouse: per Snes9x il destro è Cursor (Super Scope) o Start (Justifier)."""
    return {"superscope": {VK_V: "right"}, "mouse1": {VK_V: "right"},
            "justifier": {VK_C: "right"}}.get(_snes_gun(name), {})


def _snes_help(name):
    """Solo per i giochi da mouse: lì lo Start della pistola è la pausa dell'emulatore."""
    if _snes_gun(name) != "mouse1":
        return ()
    return (("LEFT", "shoot"), ("RIGHT", "right mouse button: grenade / special"), ("MIDDLE", "pause"), ("HOLD MIDDLE", "exit"))


def _snes_pixel(x, y, w, h):
    """Punto mirato -> pixel dell'immagine SNES 256x224, disegnata come dice SNES_CONF."""
    k = max(int(h) // 224, 1)
    return (x - w / 2) / (299 * k) * 256 + 128, (y - h / 2) / k + 112


def _snes_pointer(proc, name):
    """Per i giochi da mouse: collegamento che sposta il puntatore del gioco. None per quelli da pistola."""
    return snes_pointer.Pointer(proc, name) if snes_pointer.writer(name) else None


def _snes_aim(x, y, w, h):
    """Punto mirato -> dove mettere il mouse. Snes9x calcola la mira come se l'immagine fosse larga 8:7 e alta tutto lo schermo,
    mentre con SNES_CONF è 4:3 e alta un multiplo intero di 224 righe: senza questa correzione il colpo si sposta in verticale."""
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


# ---------- comune a tutti i sistemi
def split(game):
    """"snes/Tin Star (USA)" -> ("snes", "Tin Star (USA)"); gioco di MAME -> (None, nome)."""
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
    """[(gioco, titolo)] di tutti i sistemi impostati. Il titolo è senza "(USA)" e simili, se non crea doppioni."""
    games = []
    for key in SYSTEMS:
        exe = exe_path(cfg, key)
        names = [p.stem for p in _roms(exe, key)] if exe else []
        short = {n: re.sub(r"\s*[(\[][^)\]]*[)\]]", "", n).strip() or n for n in names}
        count = list(short.values())
        games += [(f"{key}/{n}", short[n] if count.count(short[n]) == 1 else n) for n in dict.fromkeys(names)]
    return games


def launch(cfg, game, log):
    """Avvia il gioco a schermo intero. None se non riesce."""
    key, name = split(game)
    exe = exe_path(cfg, key)
    rom = next((p for p in _roms(exe, key) if p.stem == name), None) if exe else None
    if rom is None:
        log(f"{name}: file non trovato nella cartella {SYSTEMS[key]['label']}")
        return None
    try:
        cmd = SYSTEMS[key]["command"](exe, rom)
        log(f"Avvio {SYSTEMS[key]['program']}: " + " ".join(cmd))
        return subprocess.Popen(cmd, cwd=str(exe.parent))
    except OSError as e:
        log(f"{SYSTEMS[key]['program']} non avviato: {e}")
        return None


def buttons(game):
    key, name = split(game)
    return SYSTEMS[key]["buttons"](name) if key else {}


def action_key(game, fx):
    """Tasto da mandare con il pulsante destro della pistola; alcuni giochi lo cambiano secondo il punto mirato (fx da 0 a 1)."""
    key, name = split(game)
    return SYSTEMS[key]["action_key"](name, fx) if key and "action_key" in SYSTEMS[key] else ACTION_VK


def help_lines(game):
    """Comandi della pistola da mostrare accanto all'immagine, in inglese, per i giochi che ne hanno di particolari: ((pulsante, azione), ...)."""
    key, name = split(game)
    return SYSTEMS[key]["help"](name) if key and "help" in SYSTEMS[key] else ()


class Aimer:
    """Porta la mira nel gioco in esecuzione: sposta il mouse oppure, nei giochi da mouse, direttamente il loro puntatore."""

    def __init__(self, game, proc, mon, log):
        key, name = split(game)
        self.pid, self.size, self.sys = proc.pid, (mon["w"], mon["h"]), SYSTEMS[key]
        self.pointer = self.sys["pointer"](proc, name)
        if self.pointer:
            log(f"{name}: gioco da mouse, " + (f"mira non disponibile: {self.pointer.error}" if self.pointer.error else
                                                "la mira sposta il puntatore del gioco"))

    def move(self, x, y, mouse):
        """x, y = punto mirato in pixel del monitor."""
        if self.pointer:
            self.pointer.move(*self.sys["pixel"](x, y, *self.size))
        else:
            mouse.move(*self.sys["aim"](x, y, *self.size))

    def close(self):
        if self.pointer:
            self.pointer.close()


def close(proc):
    """Chiude il programma come con la X della finestra, così salva i progressi del gioco."""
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
