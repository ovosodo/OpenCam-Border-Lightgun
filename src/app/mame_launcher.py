"""Starts MAME with the OpenCam border drawn by MAME (artwork layout, -artpath) and the gun
following the Windows cursor. The MAME folder is not modified."""
import subprocess
from pathlib import Path

from app.game_keys import write_ctrlr
from core.config import ROOT
from tools.mame_layout import VIEW_NAME, write_layout


def list_games(cfg):
    """Names of the games in the MAME roms folder (.zip / .7z files / folders)."""
    exe = cfg["mame"].get("exe") or ""
    if not exe or not Path(exe).is_file():
        return []
    roms = next((p for p in Path(exe).parent.iterdir() if p.is_dir() and p.name.lower() == "roms"), None)
    if roms is None:
        return []
    names = {p.stem for p in roms.iterdir() if p.suffix.lower() in (".zip", ".7z") or p.is_dir()}
    return sorted(n for n in names if not n.endswith("-"))


def launch_mame(cfg, mon, game=None, log=print):
    mc = cfg["mame"]
    if not mc.get("exe") or not Path(mc["exe"]).is_file():
        log("MAME not set: choose the MAME folder in the application ('Folder' button)")
        return None
    exe = Path(mc["exe"])
    game = game or mc["game"]
    lay = write_layout(ROOT, game, mon["w"], mon["h"], cfg["border"]["thickness"], cfg["border"]["color"])
    cmd = [str(exe), game, "-rompath", str(exe.parent / "roms"),
           "-artpath", f"{ROOT / 'mame' / 'artwork'};{exe.parent / 'artwork'}",
           "-view", VIEW_NAME,
           # gun active, following the Windows cursor (SendInput moves the cursor)
           "-lightgun", "-lightgunprovider", "win32",
           # with the default input (rawinput) MAME ignores simulated keys, those of the gun buttons
           "-keyboardprovider", "win32"] + write_ctrlr() + list(mc.get("extra_args", []))
    log(f"Layout MAME: {lay}")
    log("Starting MAME: " + " ".join(cmd))
    try:
        (ROOT / "logs").mkdir(exist_ok=True)
        mlog = open(ROOT / "logs" / "mame.log", "w", encoding="utf-8", errors="replace")
        return subprocess.Popen(cmd, cwd=str(exe.parent), stdout=mlog, stderr=subprocess.STDOUT)
    except OSError as e:
        log(f"MAME not started: {e}")
        return None


def mame_error(game, title):
    """Briefly explains why MAME closed with an error (details in logs/mame.log)."""
    try:
        out = (ROOT / "logs" / "mame.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        out = ""
    why = "some ROM files are missing" if "Required files are missing" in out else \
          "MAME does not know this ROM" if "Unknown system" in out else "MAME closed with an error"
    return f"{title} ({game}): {why}. Details in logs\\mame.log"
