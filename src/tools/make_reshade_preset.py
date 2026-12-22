"""Generates reshade/OpenCamBorder.ini: a ReShade preset that enables Border.fx (SweetFX, MIT) with the same
border thickness and colour configured in OpenCam. It is for games/emulators in exclusive full
screen, where no window can stay on top: the border is drawn inside the game.
Usage: python tools/make_reshade_preset.py   (reads config/default.json + config/local.json)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_cfg():
    cfg = json.loads((ROOT / "config" / "default.json").read_text(encoding="utf-8"))
    local = ROOT / "config" / "local.json"
    if local.exists():
        cfg["border"].update(json.loads(local.read_text(encoding="utf-8")).get("border", {}))
    return cfg


def main():
    b = load_cfg()["border"]
    t = float(b["thickness"])
    r, g, bl = [c / 255.0 for c in b["color"]]
    text = (
        "Techniques=Border@Border.fx\n"
        "TechniqueSorting=Border@Border.fx\n\n"
        "[Border.fx]\n"
        f"border_color={r:.6f},{g:.6f},{bl:.6f}\n"
        "border_ratio=2.350000\n"
        f"border_width={t:.6f},{t:.6f}\n"
    )
    out = ROOT / "reshade" / "OpenCamBorder.ini"
    out.write_text(text, encoding="utf-8")
    print(f"Created {out} (border {t:.0f} px, colour {b['color']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
