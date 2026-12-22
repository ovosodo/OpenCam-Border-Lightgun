"""List of the MAME games in the ROM folder, with the full name read from MAME (-listxml).
BIOS and hardware boards (not playable as games) are hidden.
The scan is saved in config/games_cache.json: {short name: {"desc": ..., "game": true/false}}. On opening that
is used, and MAME is queried only if files were added to or removed from the folder."""
import json
import logging
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from app.mame_launcher import list_games
from core.config import ROOT

CACHE = ROOT / "config" / "games_cache.json"
CHUNK = 400                                               # ROMs per request: the Windows command line has a limit


def _load_cache():
    try:
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in cache.items() if isinstance(v, dict)}     # drops the old format (name only)


def _query_mame(exe, names):
    """Asks MAME for the full name and type of the given ROMs. Names unknown to MAME stay as games."""
    info = {n: {"desc": n, "game": True} for n in names}
    for i in range(0, len(names), CHUNK):
        # MAME exits with an error code if even one name is unknown, but lists the others anyway
        out = subprocess.run([str(exe), "-listxml"] + names[i:i + CHUNK], cwd=str(exe.parent), capture_output=True,
                             timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        for m in ET.fromstring(out).iter("machine") if out else ():
            if m.get("name") in info:                                  # MAME also lists the devices used by the games
                info[m.get("name")] = {
                    "desc": m.findtext("description") or m.get("name"),
                    "game": m.get("isbios") != "yes" and m.get("isdevice") != "yes" and m.get("runnable") != "no"}
    return info


def _playable(names, cache):
    return [(n, cache[n]["desc"] if n in cache else n) for n in names if n not in cache or cache[n]["game"]]


def saved_games(cfg):
    """Saved list [(short name, title)], or None if the ROM folder changed and a scan is needed."""
    names, cache = list_games(cfg), _load_cache()
    return _playable(names, cache) if set(names) == set(cache) else None


def scan_games(cfg, full=False):
    """Reads the ROM folder and saves the list. Asks MAME only about new files, or all of them with full=True."""
    names = list_games(cfg)
    old = _load_cache()
    cache = {} if full else {n: old[n] for n in names if n in old}
    missing = [n for n in names if n not in cache]
    try:
        if missing:
            cache.update(_query_mame(Path(cfg["mame"]["exe"]), missing))
        CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    except (OSError, subprocess.SubprocessError, ET.ParseError) as e:
        logging.getLogger("opencam").warning("Game scan not completed: %s", e)
        cache = {**old, **cache}
    return _playable(names, cache)
