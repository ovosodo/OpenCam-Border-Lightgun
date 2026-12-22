"""Copia nostra di un emulatore che tiene le impostazioni accanto al suo exe: così quello dell'utente non viene toccato."""
import shutil

from core.config import ROOT


def own_copy(exe, folder, name):
    """Copia exe in ROOT/emulators/<folder>/<name> la prima volta e quando l'originale cambia. Restituisce la copia."""
    copy = ROOT / "emulators" / folder / name
    copy.parent.mkdir(parents=True, exist_ok=True)
    if not _same(exe, copy):
        shutil.copy2(exe, copy)
    return copy


def own_folder(exe, folder, subfolders):
    """Come own_copy, ma con le librerie accanto all'exe e le sottocartelle indicate. L'exe si copia per ultimo: se la copia
    si interrompe, la volta dopo ricomincia."""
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
