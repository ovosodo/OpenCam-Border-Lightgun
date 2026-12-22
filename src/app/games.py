"""Elenco dei giochi MAME presenti nella cartella ROM, con il nome completo letto da MAME (-listxml).
BIOS e schede hardware (non avviabili come giochi) vengono nascosti.
La scansione è salvata in config/games_cache.json: {nome breve: {"desc": ..., "game": true/false}}. All'apertura si usa
quella, e MAME viene interrogato solo se nella cartella ci sono file in più o in meno."""
import json
import logging
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from app.mame_launcher import list_games
from core.config import ROOT

CACHE = ROOT / "config" / "games_cache.json"
CHUNK = 400                                               # ROM per richiesta: la riga di comando di Windows ha un limite


def _load_cache():
    try:
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in cache.items() if isinstance(v, dict)}     # scarta il vecchio formato (solo nome)


def _query_mame(exe, names):
    """Chiede a MAME nome completo e tipo delle ROM indicate. I nomi sconosciuti a MAME restano come giochi."""
    info = {n: {"desc": n, "game": True} for n in names}
    for i in range(0, len(names), CHUNK):
        # MAME esce con un codice di errore se anche un solo nome è sconosciuto, ma elenca comunque gli altri
        out = subprocess.run([str(exe), "-listxml"] + names[i:i + CHUNK], cwd=str(exe.parent), capture_output=True,
                             timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        for m in ET.fromstring(out).iter("machine") if out else ():
            if m.get("name") in info:                                  # MAME elenca anche i dispositivi usati dai giochi
                info[m.get("name")] = {
                    "desc": m.findtext("description") or m.get("name"),
                    "game": m.get("isbios") != "yes" and m.get("isdevice") != "yes" and m.get("runnable") != "no"}
    return info


def _playable(names, cache):
    return [(n, cache[n]["desc"] if n in cache else n) for n in names if n not in cache or cache[n]["game"]]


def saved_games(cfg):
    """Elenco salvato [(nome breve, titolo)], oppure None se la cartella ROM è cambiata e serve una scansione."""
    names, cache = list_games(cfg), _load_cache()
    return _playable(names, cache) if set(names) == set(cache) else None


def scan_games(cfg, full=False):
    """Legge la cartella ROM e salva l'elenco. Chiede a MAME solo i file nuovi, o tutti con full=True."""
    names = list_games(cfg)
    old = _load_cache()
    cache = {} if full else {n: old[n] for n in names if n in old}
    missing = [n for n in names if n not in cache]
    try:
        if missing:
            cache.update(_query_mame(Path(cfg["mame"]["exe"]), missing))
        CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    except (OSError, subprocess.SubprocessError, ET.ParseError) as e:
        logging.getLogger("opencam").warning("Scansione giochi non completata: %s", e)
        cache = {**old, **cache}
    return _playable(names, cache)
