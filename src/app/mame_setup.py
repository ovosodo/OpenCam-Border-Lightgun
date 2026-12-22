"""Scelta della cartella di MAME (al primo avvio o dal pulsante "Cartella"):
cerca mame.exe e la sottocartella roms, salva il percorso in config/local.json."""
from pathlib import Path
from tkinter import filedialog, messagebox

from app import emulators
from core.config import save_local_keys


def find_roms_dir(mame_dir):
    """Sottocartella roms (maiuscole/minuscole indifferenti)."""
    for p in Path(mame_dir).iterdir():
        if p.is_dir() and p.name.lower() == "roms":
            return p
    return None


def mame_ok(cfg):
    exe = cfg.get("mame", {}).get("exe") or ""
    return bool(exe) and Path(exe).is_file()


def choose_emulator_folder(parent, cfg, key):
    """Chiede la cartella di un altro emulatore (programma + sottocartella ROMS). True se impostata."""
    info = emulators.SYSTEMS[key]
    while True:
        d = filedialog.askdirectory(parent=parent, title=f"Seleziona la cartella {info['label']} (dove si trova {info['exe']})")
        if not d:
            return False
        exe = emulators.find_exe(d, key)
        if exe is not None and find_roms_dir(d) is not None:
            cfg.setdefault("emulators", {}).setdefault(key, {})["exe"] = str(exe)
            save_local_keys({"emulators": {key: {"exe": str(exe)}}})
            return True
        missing = info["exe"] if exe is None else "la sottocartella roms"
        if not messagebox.askretrycancel("OpenCam Lightgun", f"In {d} non c'e' {missing}.\nScegliere un'altra cartella?",
                                         parent=parent):
            return False


def choose_mame_folder(parent, cfg):
    """Chiede la cartella di MAME. Restituisce True se impostata correttamente."""
    while True:
        d = filedialog.askdirectory(parent=parent, title="Seleziona la cartella di MAME (dove si trova mame.exe)")
        if not d:
            return False
        exe = Path(d) / "mame.exe"
        if not exe.is_file():
            if not messagebox.askretrycancel("OpenCam Lightgun", f"In {d} non c'e' mame.exe.\nScegliere un'altra cartella?",
                                             parent=parent):
                return False
            continue
        if find_roms_dir(d) is None:
            messagebox.showwarning("OpenCam Lightgun", f"Trovato mame.exe, ma in {d} non c'e' la sottocartella roms:\n"
                                   "l'elenco dei giochi sara' vuoto.", parent=parent)
        cfg["mame"]["exe"] = str(exe)
        save_local_keys({"mame": {"exe": str(exe)}})
        return True
