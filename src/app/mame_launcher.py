"""Avvio di MAME con il bordo OpenCam disegnato da MAME (layout artwork, -artpath) e la pistola
che segue il cursore di Windows. La cartella di MAME non viene modificata."""
import subprocess
from pathlib import Path

from app.game_keys import write_ctrlr
from core.config import ROOT
from tools.mame_layout import VIEW_NAME, write_layout


def list_games(cfg):
    """Nomi dei giochi nella cartella roms di MAME (file .zip / .7z / cartelle)."""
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
        log("MAME non impostato: scegli la cartella di MAME dall'applicazione (pulsante 'Cartella')")
        return None
    exe = Path(mc["exe"])
    game = game or mc["game"]
    lay = write_layout(ROOT, game, mon["w"], mon["h"], cfg["border"]["thickness"], cfg["border"]["color"])
    cmd = [str(exe), game, "-rompath", str(exe.parent / "roms"),
           "-artpath", f"{ROOT / 'mame' / 'artwork'};{exe.parent / 'artwork'}",
           "-view", VIEW_NAME,
           # pistola attiva che segue il cursore di Windows (SendInput muove il cursore)
           "-lightgun", "-lightgunprovider", "win32",
           # con la lettura predefinita (rawinput) MAME ignora i tasti simulati, quelli dei pulsanti della pistola
           "-keyboardprovider", "win32"] + write_ctrlr() + list(mc.get("extra_args", []))
    log(f"Layout MAME: {lay}")
    log("Avvio MAME: " + " ".join(cmd))
    try:
        (ROOT / "logs").mkdir(exist_ok=True)
        mlog = open(ROOT / "logs" / "mame.log", "w", encoding="utf-8", errors="replace")
        return subprocess.Popen(cmd, cwd=str(exe.parent), stdout=mlog, stderr=subprocess.STDOUT)
    except OSError as e:
        log(f"MAME non avviato: {e}")
        return None


def mame_error(game, title):
    """Spiega in breve perché MAME si è chiuso con un errore (dettagli in logs/mame.log)."""
    try:
        out = (ROOT / "logs" / "mame.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        out = ""
    why = "mancano dei file della ROM" if "Required files are missing" in out else \
          "MAME non conosce questa ROM" if "Unknown system" in out else "MAME si è chiuso con un errore"
    return f"{title} ({game}): {why}. Dettagli in logs\\mame.log"
