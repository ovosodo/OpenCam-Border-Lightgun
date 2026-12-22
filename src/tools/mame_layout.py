"""Genera un layout MAME (artwork) con il bordo bianco OpenCam disegnato da MAME stesso.
La vista è grande quanto il monitor (es. 1920x1080): il bordo sta sui lati del monitor, come si aspetta il
tracking, e lo schermo del gioco (4:3) è centrato dentro il bordo senza esserne coperto. Essendo parte
dell'immagine di MAME, il bordo si vede anche in schermo intero esclusivo, senza agganci al rendering.
Uscita: mame/artwork/<gioco>/default.lay (passata a MAME con -artpath, la cartella di MAME non viene toccata)."""
from pathlib import Path

VIEW_NAME = "OpenCam Border"


def black_gap(thickness):
    """Fascia nera tra il bordo bianco e il contenuto (gioco o finestra dell'app): il contenuto chiaro non tocca il
    bordo e il bordo interno, il più preciso, resta sempre visibile alla webcam."""
    return max(int(thickness), 20)


def write_layout(root, game, mon_w, mon_h, thickness, color=(255, 255, 255), aspect=4 / 3):
    t = int(thickness)
    r, g, b = [c / 255.0 for c in color]
    gap = black_gap(t)
    inner_w, inner_h = mon_w - 2 * (t + gap), mon_h - 2 * (t + gap)
    sh = inner_h
    sw = sh * aspect
    if sw > inner_w:                       # monitor più stretto del gioco
        sw = inner_w
        sh = sw / aspect
    sx, sy = (mon_w - sw) / 2.0, (mon_h - sh) / 2.0
    xml = f"""<?xml version="1.0"?>
<!-- Generato da OpenCam Border Lightgun (tools/mame_layout.py): bordo {t} px su {mon_w}x{mon_h} -->
<mamelayout version="2">
    <element name="opencam_bordo"><rect><color red="{r:.3f}" green="{g:.3f}" blue="{b:.3f}" /></rect></element>
    <view name="{VIEW_NAME}">
        <bounds x="0" y="0" width="{mon_w}" height="{mon_h}" />
        <element ref="opencam_bordo"><bounds x="0" y="0" width="{mon_w}" height="{t}" /></element>
        <element ref="opencam_bordo"><bounds x="0" y="{mon_h - t}" width="{mon_w}" height="{t}" /></element>
        <element ref="opencam_bordo"><bounds x="0" y="0" width="{t}" height="{mon_h}" /></element>
        <element ref="opencam_bordo"><bounds x="{mon_w - t}" y="0" width="{t}" height="{mon_h}" /></element>
        <screen index="0"><bounds x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sh:.1f}" /></screen>
    </view>
</mamelayout>
"""
    out = Path(root) / "mame" / "artwork" / game / "default.lay"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(xml, encoding="utf-8")
    return out
