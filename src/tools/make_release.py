"""Prepares the archive to share: release/OpenCamLightgun_YYYY-MM-DD.zip. The personal Dist folder is only read.
Only what is listed here goes in: no logs, webcam images, settings, game lists, previews, emulators or ROMs.
Usage: make_release.bat (build_exe.bat first, because the exe comes from Dist)."""
import getpass
import importlib.metadata as metadata
import os
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST, OUT = ROOT / "Dist" / "OpenCamLightgun", ROOT / "release"
NAME = "OpenCamLightgun"
README = ROOT / "docs" / "MANUAL.md"
COPY = ((DIST / f"{NAME}.exe", f"{NAME}.exe"), (DIST / "_internal", "_internal"),
        (ROOT / "config" / "default.json", "config/default.json"), (README, "README.md"),
        (ROOT / "docs" / "THIRD_PARTY_NOTICES.md", "THIRD_PARTY_NOTICES.md"))
PACKAGES = ("opencv-python", "numpy", "pillow", "pystray", "six", "pyinstaller")
FORBIDDEN = re.compile(r"(local|games|giochi|games_cache)\.json$|\.log(\.1)?$|frame_latest|\.(zip|7z|chd|cdi|gdi|pbp|sfc|smc|nes)$|mame\.exe$|snes9x|mesen|flycast|duckstation|scph|dc_(boot|flash)", re.I)
ALLOWED_ZIP = {"_internal/base_library.zip"}             # Python library, not a ROM


def licenses(dest):
    """Licence texts of the components included in the exe."""
    for name in PACKAGES:
        dist = metadata.distribution(name)
        files = [f for f in dist.files if re.search(r"(licen[cs]e|copying)[^/\\]*$", str(f), re.I)]
        if not files:
            raise SystemExit(f"[ERROR] licence of {name} not found")
        for f in files:
            if name == "opencv-python" and f.parts[0] != "cv2":       # duplicates
                continue
            target = dest / f"{name}-{dist.version}" / "/".join(f.parts[1:])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dist.locate_file(f), target)
    base = Path(sys.base_prefix)
    for source, target in ((base / "LICENSE.txt", "python.txt"),
                           (next(base.glob("tcl/tk*/demos/license.terms"), None), "tcl-tk.txt")):
        if source is None or not source.is_file():
            raise SystemExit(f"[ERROR] licence for {target} not found")
        shutil.copy2(source, dest / target)


def check(folder):
    """List of problems: files that must not be there and user name or PC paths inside the files."""
    bad = []
    words = {getpass.getuser(), str(ROOT), str(Path.home())}
    needles = [w.encode(enc) for w in words if len(w) > 3 for enc in ("utf-8", "utf-16-le")]
    for p in folder.rglob("*"):
        rel = p.relative_to(folder).as_posix()
        if p.is_file():
            if FORBIDDEN.search(rel) and rel not in ALLOWED_ZIP:
                bad.append(f"file not to be distributed: {rel}")
            data = p.read_bytes().lower()
            if any(n.lower() in data for n in needles):
                bad.append(f"user name or PC path in: {rel}")
    return bad


def main():
    if not (DIST / f"{NAME}.exe").is_file():
        raise SystemExit("[ERROR] the exe is missing: run build_exe.bat first")
    folder = OUT / NAME
    if folder.exists():
        shutil.rmtree(folder)                              # folder created only by this program
    folder.mkdir(parents=True)
    for source, target in COPY:
        (folder / target).parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if source.is_dir() else shutil.copy2)(source, folder / target)
    licenses(folder / "licenze")
    bad = check(folder)
    if bad:
        raise SystemExit("[ERROR] archive not created:\n  " + "\n  ".join(bad))
    archive = OUT / f"{NAME}_{time.strftime('%Y-%m-%d')}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                z.write(p, Path(NAME) / p.relative_to(folder))
    files = sum(p.is_file() for p in folder.rglob("*"))
    print(f"Done: {archive}\n{files} files, {os.path.getsize(archive) / 1e6:.0f} MB")
    newest = max(p.stat().st_mtime for p in (ROOT / "src").rglob("*.py") if p.name != Path(__file__).name)
    if newest > (DIST / f"{NAME}.exe").stat().st_mtime:
        print("WARNING: the code is newer than the exe, run build_exe.bat first")
    todo = len(re.findall(r"\[[^\]]+\](?!\()", README.read_text(encoding="utf-8")))
    if todo:
        print(f"WARNING: the README still has {todo} points to complete in [square brackets]")


if __name__ == "__main__":
    main()
