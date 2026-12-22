"""Modalità D - angoli colorati a "L". In ogni angolo del bordo una L di blocchi colorati
(N blocchi per braccio, blocco = spessore del bordo, separati da sottili fessure bianche).
Identificano ogni angolo: risolvono la rotazione della camera (0-360 gradi) e confermano
che il quadrilatero è il bordo. La precisione viene comunque dai lati del bordo.
Il rilevatore include i pixel molto saturi nella maschera (BorderDetector.color_mask),
così le L colorate non interrompono l'anello."""
import cv2
import numpy as np

from core.geometry import rect_corners, transform_points
from core.tracking import screen_homography


def marker_blocks(W, H, margin, thickness, n_blocks):
    """4 gruppi (TL, TR, BR, BL) di rettangoli (x0, y0, x1, y1) in pixel schermo."""
    m, t = margin, thickness
    tl = [(m, m, m + t, m + t)]
    for i in range(1, n_blocks):
        tl.append((m + i * t, m, m + (i + 1) * t, m + t))      # braccio orizzontale
        tl.append((m, m + i * t, m + t, m + (i + 1) * t))      # braccio verticale

    def mx(r):
        return (W - r[2], r[1], W - r[0], r[3])

    def my(r):
        return (r[0], H - r[3], r[2], H - r[1])

    return [tl, [mx(r) for r in tl], [mx(my(r)) for r in tl], [my(r) for r in tl]]


def display_bgr(rgb):
    r, g, b = [int(c) for c in rgb]
    return (b, g, r)


def draw_markers(img, cfg):
    b, c = cfg["border"], cfg["corners"]
    H, W = img.shape[:2]
    t = int(b["thickness"])
    gap = max(1, t // 8)
    for group, rgb in zip(marker_blocks(W, H, int(b["margin"]), t, int(c["blocks"])), c["colors"]):
        for x0, y0, x1, y1 in group:
            img[y0 + gap:y1 - gap, x0 + gap:x1 - gap] = display_bgr(rgb)


def _hue(rgb):
    px = np.uint8([[list(display_bgr(rgb))]])
    return int(cv2.cvtColor(px, cv2.COLOR_BGR2HSV)[0, 0, 0])


class CornerColorClassifier:
    def __init__(self, colors_rgb, min_sat=60, min_val=35, max_hue_dist=22):
        self.hues = [_hue(c) for c in colors_rgb]
        self.min_sat, self.min_val, self.max_hue_dist = min_sat, min_val, max_hue_dist

    def _pixels(self, hsv, Hs2c, rect):
        x0, y0, x1, y1 = rect
        cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * 0.4, (y1 - y0) * 0.4
        poly = transform_points(Hs2c, rect_corners(cx - hw, cy - hh, cx + hw, cy + hh))
        if not np.all(np.isfinite(poly)):
            return None
        poly = np.round(poly).astype(np.int32)
        h_img, w_img = hsv.shape[:2]
        x, y, w, h = cv2.boundingRect(poly)
        xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + w, w_img), min(y + h, h_img)
        if xb - xa < 1 or yb - ya < 1:
            return None
        mask = np.zeros((yb - ya, xb - xa), np.uint8)
        cv2.fillConvexPoly(mask, poly - [xa, ya], 255)
        roi = hsv[ya:yb, xa:xb]
        sel = (mask > 0) & (roi[..., 1] >= self.min_sat) & (roi[..., 2] >= self.min_val)
        return roi[..., 0][sel]

    def classify(self, hsv, Hs2c, groups):
        """Indice del colore visto in ciascun gruppo di blocchi (-1 = non riconosciuto)."""
        labels = []
        for group in groups:
            hues = [p for p in (self._pixels(hsv, Hs2c, r) for r in group) if p is not None and len(p)]
            hues = np.concatenate(hues) if hues else np.array([])
            if len(hues) < 8:
                labels.append(-1)
                continue
            ang = hues.astype(np.float32) * (np.pi / 90.0)          # 0..180 -> 0..2pi
            mean = (np.degrees(np.arctan2(np.sin(ang).mean(), np.cos(ang).mean())) / 2.0) % 180.0
            d = [min(abs(mean - h), 180 - abs(mean - h)) for h in self.hues]
            k = int(np.argmin(d))
            labels.append(k if d[k] <= self.max_hue_dist else -1)
        return labels


def apply_corner_colors(frame, det, W, H, cfg, classifier, hsv=None):
    """Se i colori indicano che gli angoli sono ruotati, riordina det.outer/det.inner.
    Imposta det.color_labels, det.color_matches (0-4) e det.rotation (quarti di giro)."""
    det.color_labels, det.color_matches, det.rotation = None, 0, 0
    if not det.ok or not cfg["corners"]["enabled"]:
        return det
    b = cfg["border"]
    Hc2s = screen_homography(det, W, H, b["margin"], b["thickness"])
    if Hc2s is None:
        return det
    if hsv is None:
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    groups = marker_blocks(W, H, int(b["margin"]), int(b["thickness"]), int(cfg["corners"]["blocks"]))
    labels = classifier.classify(hsv, np.linalg.inv(Hc2s), groups)
    # il colore j visto nella posizione geometrica i  =>  rotazione s = (j - i) mod 4
    scores = [sum(1 for i, j in enumerate(labels) if j == (i + s) % 4) for s in range(4)]
    s = int(np.argmax(scores))
    det.color_labels, det.color_matches = labels, scores[s]
    if s != 0 and scores[s] >= 3:
        det.outer = np.roll(det.outer, s, axis=0)
        if det.inner is not None:
            det.inner = np.roll(det.inner, s, axis=0)
        det.rotation = s
    return det
