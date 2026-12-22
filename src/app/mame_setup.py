"""Choice of the MAME folder (at the first start or from the "Folder" button):
looks for mame.exe and the roms subfolder, saves the path in config/local.json."""
from pathlib import Path
from tkinter import filedialog, messagebox

from app import emulators
from core.config import save_local_keys


def find_roms_dir(mame_dir):
    """roms subfolder (case-insensitive)."""
    for p in Path(mame_dir).iterdir():
        if p.is_dir() and p.name.lower() == "roms":
            return p
    return None


def mame_ok(cfg):
    exe = cfg.get("mame", {}).get("exe") or ""
    return bool(exe) and Path(exe).is_file()


def choose_emulator_folder(parent, cfg, key):
    """Asks for the folder of another emulator (program + ROMS subfolder). True if set."""
    info = emulators.SYSTEMS[key]
    while True:
        d = filedialog.askdirectory(parent=parent, title=f"Select the {info['label']} folder (where {info['exe']} is)")
        if not d:
            return False
        exe = emulators.find_exe(d, key)
        if exe is not None and find_roms_dir(d) is not None:
            cfg.setdefault("emulators", {}).setdefault(key, {})["exe"] = str(exe)
            save_local_keys({"emulators": {key: {"exe": str(exe)}}})
            return True
        missing = info["exe"] if exe is None else "the roms subfolder"
        if not messagebox.askretrycancel("OpenCam Lightgun", f"{missing} not found in {d}.\nChoose another folder?",
                                         parent=parent):
            return False


def choose_mame_folder(parent, cfg):
    """Asks for the MAME folder. Returns True if set correctly."""
    while True:
        d = filedialog.askdirectory(parent=parent, title="Select the MAME folder (where mame.exe is)")
        if not d:
            return False
        exe = Path(d) / "mame.exe"
        if not exe.is_file():
            if not messagebox.askretrycancel("OpenCam Lightgun", f"mame.exe not found in {d}.\nChoose another folder?",
                                             parent=parent):
                return False
            continue
        if find_roms_dir(d) is None:
            messagebox.showwarning("OpenCam Lightgun", f"mame.exe found, but {d} has no roms subfolder:\n"
                                   "the game list will be empty.", parent=parent)
        cfg["mame"]["exe"] = str(exe)
        save_local_keys({"mame": {"exe": str(exe)}})
        return True
