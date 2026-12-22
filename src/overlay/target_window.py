"""Finestra bersaglio a tutto schermo (PoC): bordo bianco, griglia inclinata,
mirino. NON è ancora l'overlay Win32 click-through della Fase 1: qui serve uno
schermo controllato per validare l'ottica.
Regola: tutto ciò che sta dentro il bordo resta scuro (< soglia minima del
rilevatore), così non viene scambiato per il bordo."""
import cv2
import numpy as np

from core.geometry import UNIT_SQUARE, draw_warped_grid
from overlay.zorder import focus, set_topmost
from detectors.corner_colors import draw_markers

NAME = "OpenCam Target"
DIM_GRID = (90, 90, 90)
DIM_FRAME = (55, 55, 55)
AIM_RED = (0, 0, 255)          # rosso: in scala di grigi vale ~76, sotto soglia
GUIDE_GRAY = (110, 110, 110)   # testo guida: sotto la soglia minima (140)
PIP_GAIN = 0.30                # luminosità massima del riquadro diagnostica
PIP_GAP = 60                   # distanza minima dal bordo: se si fonde col bordo rompe l'anello


class TargetWindow:
    def __init__(self, monitor):
        self.mon = monitor
        self.w, self.h = monitor["w"], monitor["h"]

    def open(self):
        cv2.namedWindow(NAME, cv2.WINDOW_NORMAL)
        cv2.moveWindow(NAME, self.mon["x"], self.mon["y"])
        cv2.resizeWindow(NAME, self.w, self.h)
        cv2.setWindowProperty(NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        self.topmost = True
        self.keep_on_top()

    def take_focus(self):
        return focus(NAME)

    def keep_on_top(self):
        """Richiamata a intervalli: riporta la finestra in primo piano senza rubare il focus."""
        try:
            cv2.setWindowProperty(NAME, cv2.WND_PROP_TOPMOST, 1 if self.topmost else 0)
        except cv2.error:
            pass
        return set_topmost(NAME, self.topmost)

    def render(self, st, cfg, status_text="", pip=None, guide_lines=None):
        W, H = self.w, self.h
        img = np.zeros((H, W, 3), np.uint8)
        b = cfg["border"]
        m, t = int(b["margin"]), int(b["thickness"])
        if b["enabled"]:
            img[m:H - m, m:W - m] = tuple(int(c) for c in b["color"][::-1])
            img[m + t:H - m - t, m + t:W - m - t] = 0
        corners_on = cfg["corners"]["enabled"] and b["enabled"]
        if corners_on:
            draw_markers(img, cfg)
        if cfg["display"]["grid"] and st.cam_shape is not None:
            self._tilted_grid(img, st, cfg["display"]["grid_divisions"])
        if pip is not None:
            pw = int(W * 0.25)
            ph = int(pip.shape[0] * pw / pip.shape[1])
            small = (cv2.resize(pip, (pw, ph)) * PIP_GAIN).astype(np.uint8)
            oy = m + t + PIP_GAP
            ox = oy
            if oy + ph < H and ox + pw < W:
                img[oy:oy + ph, ox:ox + pw] = small
        if guide_lines:
            self._guide(img, guide_lines)
        if st.ok and st.aim is not None and st.on_screen:
            x, y = int(round(st.aim[0])), int(round(st.aim[1]))
            cv2.drawMarker(img, (x, y), AIM_RED, cv2.MARKER_CROSS, 40, 2)
            cv2.circle(img, (x, y), 14, AIM_RED, 2)
        if status_text and cfg["display"].get("status"):
            sx = m + t + 12
            cv2.putText(img, status_text, (sx, H - m - t - 14),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 1, cv2.LINE_AA)
        cv2.imshow(NAME, img)
        return img

    def _guide(self, img, lines):
        font, gap = cv2.FONT_HERSHEY_SIMPLEX, 54
        y = self.h // 2 - gap * (len(lines) - 1) // 2
        for i, ln in enumerate(lines):
            scale, th = (1.3, 3) if i == 0 else (1.0, 2)
            (tw, _), _ = cv2.getTextSize(ln, font, scale, th)
            cv2.putText(img, ln, ((self.w - tw) // 2, y), font, scale, GUIDE_GRAY, th, cv2.LINE_AA)
            y += gap

    def _tilted_grid(self, img, st, n):
        """Lo schermo come lo vede la webcam: il riquadro è l'inquadratura,
        la griglia è il monitor rilevato. Si sposta e si inclina con la camera."""
        ch, cw = st.cam_shape
        box_h = int(self.h * 0.45)
        scale = box_h / ch
        box_w = int(cw * scale)
        ox, oy = (self.w - box_w) // 2, (self.h - box_h) // 2
        cv2.rectangle(img, (ox, oy), (ox + box_w, oy + box_h), DIM_FRAME, 1)
        if st.ok and st.outer is not None:
            quad = (st.outer * scale + np.array([ox, oy], np.float32)).astype(np.float32)
            Hu = cv2.getPerspectiveTransform(UNIT_SQUARE, quad)
            draw_warped_grid(img, Hu, n, DIM_GRID, 1)
            cv2.polylines(img, [np.round(quad).astype(np.int32)], True, (110, 110, 110), 2, cv2.LINE_AA)
        cv2.drawMarker(img, (ox + box_w // 2, oy + box_h // 2), AIM_RED, cv2.MARKER_CROSS, 18, 1)
