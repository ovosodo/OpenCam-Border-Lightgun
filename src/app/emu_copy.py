"""Our copy of an emulator that keeps its settings next to its exe: so the user's own one is not touched."""
import shutil

from core.config import ROOT


def own_copy(exe, folder, name):
    """Copies exe to ROOT/emulators/<folder>/<name> the first time and when the original changes. Returns the copy."""
    copy = ROOT / "emulators" / folder / name
    copy.parent.mkdir(parents=True, exist_ok=True)
    if not _same(exe, copy):
        shutil.copy2(exe, copy)
    return copy


def own_folder(exe, folder, subfolders):
    """Like own_copy, but with the libraries next to the exe and the given subfolders. The exe is copied last: if the copy
    is interrupted, it starts again the next time."""
    copy = ROOT / "emulators" / folder / exe.name
    copy.parent.mkdir(parents=True, exist_ok=True)
    if not _same(exe, copy):
        for p in exe.parent.iterdir():
            if p.is_dir() and p.name in subfolders:
                shutil.copytree(p, copy.parent / p.name, dirs_exist_ok=True)
            elif p.is_file() and p.suffix.lower() in (".dll", ".conf"):
                shutil.copy2(p, copy.parent / p.name)
        shutil.copy2(exe, copy)
    return copy


def _same(a, b):
    return b.is_file() and (a.stat().st_size, int(a.stat().st_mtime)) == (b.stat().st_size, int(b.stat().st_mtime))
