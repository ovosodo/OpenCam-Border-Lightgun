"""Rilevatore del bordo bianco - algoritmi A (segmentazione luminosa) + C (quadrilatero).
Soglia -> contorni con gerarchia -> quadrilatero convesso; un anello (bordo con
buco interno quadrilatero) vale più di un rettangolo pieno, così menu e schermate
bianche del gioco non vengono scambiati per il bordo."""
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from core.geometry import order_corners, refine_quad


@dataclass
class Detection:
    ok: bool = False
    outer: Optional[np.ndarray] = None   # 4x2 TL,TR,BR,BL in pixel camera
    inner: Optional[np.ndarray] = None
    confidence: float = 0.0
    threshold: float = 0.0
    reason: str = ""
    color_labels: Optional[list] = None   # angoli colorati (detectors/corner_colors.py)
    color_matches: int = 0
    rotation: int = 0


class BorderDetector:
    def __init__(self, use_otsu=True, min_threshold=140, fixed_threshold=200,
                 min_area_frac=0.02, blur=3, color_mask=False, mask_min_sat=90, mask_min_val=110,
                 extra_thresholds=(190, 230), tophat=True, tophat_frac=0.05):
        self.use_otsu = use_otsu
        self.min_threshold = min_threshold
        self.fixed_threshold = fixed_threshold
        self.min_area_frac = min_area_frac
        self.blur = blur
        self.last_mask = None
        self.last_hsv = None
        self.color_mask = color_mask        # include i pixel molto saturi (angoli colorati)
        self.mask_min_sat, self.mask_min_val = mask_min_sat, mask_min_val
        # soglie aggiuntive provate in ogni fotogramma: se muro o cornice del monitor sono chiari,
        # con la soglia bassa si attaccano al bordo; con una più alta resta solo il bordo (saturo)
        self.extra_thresholds = tuple(extra_thresholds)
        # trasformazione in scala di grigi "top-hat": immagine - apertura morfologica. Restano solo
        # le strisce chiare piu' sottili del nucleo (il bordo); spariscono le grandi zone chiare
        # uniformi (muro, finestre, schermate bianche) che altrimenti si attaccano al bordo.
        self.tophat, self.tophat_frac = tophat, tophat_frac
        self.last_tophat = None
        # area attesa buco/esterno (impostata da main in base a monitor e spessore): un buco molto
        # piu' piccolo e' una finestra o un riquadro del gioco, non lo schermo
        self.expected_hole_ratio = None

    def detect(self, frame, gate=None):
        """gate: maschera opzionale; fuori dal gate (es. l'interno dello schermo) tutto viene ignorato."""
        # zona di confine interno della fascia: un buco che coincide con essa e' creato dalla fascia
        # stessa (contenuto chiaro attaccato al bordo), non e' il vero schermo
        self._gate_zone = None if gate is None else cv2.dilate(cv2.bitwise_not(gate), np.ones((7, 7), np.uint8))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
        if self.blur > 1:
            gray = cv2.GaussianBlur(gray, (self.blur, self.blur), 0)
        if self.use_otsu:
            t, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            t = max(t, self.min_threshold)
        else:
            t = self.fixed_threshold
        self.last_hsv, sat = None, None
        if self.color_mask and frame.ndim == 3:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            self.last_hsv = hsv
            sat = cv2.inRange(hsv, (0, self.mask_min_sat, self.mask_min_val), (180, 255, 255))
        thresholds = [t] + [x for x in self.extra_thresholds if x > t + 15] if self.use_otsu else [t]
        if self.use_otsu:
            # immagine scura (esposizione bassa): soglia relativa al 99,7 percentile
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()
            p997 = int(np.searchsorted(np.cumsum(hist), 0.997 * hist.sum()))
            dark = int(0.6 * p997)
            if 50 <= dark < t - 15:
                thresholds.insert(0, dark)
        best_det, best_score = None, -1.0
        for th in thresholds:
            d, score, mask = self._detect_at(gray, sat, th, gate)
            if score > best_score:
                best_det, best_score, self.last_mask = d, score, mask
        if best_det is not None and best_det.inner is not None and best_det.confidence >= 0.8:
            return best_det           # anello buono: il top-hat (~9 ms) non serve
        candidates = []
        if self.tophat:
            k = max(15, int(self.tophat_frac * min(gray.shape[:2])) | 1)
            th_img = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
            self.last_tophat = th_img
            t_th, _ = cv2.threshold(th_img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            # oltre che piu' chiaro dei vicini, il bordo deve essere chiaro in assoluto: cosi' linee
            # sottili grigie (testo, griglie, dettagli del gioco) non si attaccano al bordo
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()
            p997 = int(np.searchsorted(np.cumsum(hist), 0.997 * hist.sum()))
            _, abs_mask = cv2.threshold(gray, max(100, int(0.6 * p997)), 255, cv2.THRESH_BINARY)
            candidates.append((th_img, max(t_th, 40), "top-hat ", abs_mask))
        for img, th, tag, and_mask in candidates:
            d, score, mask = self._detect_at(img, sat, th, and_mask if gate is None else
                                             (gate if and_mask is None else cv2.bitwise_and(and_mask, gate)))
            d.reason = tag + d.reason
            if score > best_score:
                best_det, best_score, self.last_mask = d, score, mask
        return best_det

    def _detect_at(self, gray, sat, t, and_mask=None):
        _, mask = cv2.threshold(gray, t, 255, cv2.THRESH_BINARY)
        if and_mask is not None:
            mask = cv2.bitwise_and(mask, and_mask)
        if sat is not None:
            mask = cv2.bitwise_or(mask, sat)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        det = Detection(threshold=float(t))
        contours, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        if hier is None:
            det.reason = "nessuna area luminosa"
            return det, 0.0, mask
        hier = hier[0]
        min_area = self.min_area_frac * gray.shape[0] * gray.shape[1]
        best, best_score = None, 0.0
        for i, c in enumerate(contours):
            if hier[i][3] != -1:
                continue
            area = cv2.contourArea(c)
            if area < min_area:
                continue
            x, y, w, h = cv2.boundingRect(c)
            if x <= 1 or y <= 1 or x + w >= gray.shape[1] - 1 or y + h >= gray.shape[0] - 1:
                continue    # tocca i lati dell'immagine: muro/stanza, oppure bordo tagliato
            outer, fill = self._quad(c)
            if outer is None:
                continue
            hole, hole_area, ch = None, 0.0, hier[i][2]
            while ch != -1:
                a = cv2.contourArea(contours[ch])
                if a > hole_area:
                    hole, hole_area = contours[ch], a
                ch = hier[ch][0]
            inner = None
            min_ratio = 0.25 if self.expected_hole_ratio is None else self.expected_hole_ratio - 0.2   # tolleranza: sovraesposizione e cornice del monitor
            if hole is not None and hole_area > min_ratio * area and not self._artificial(hole):
                inner, _ = self._quad(hole)
            score = area * fill * (2.0 if inner is not None else 0.5)
            if score > best_score:
                best_score, best = score, (outer, inner, fill)
        if best is None:
            det.reason = "nessun quadrilatero valido (bordo tagliato o coperto?)"
            return det, 0.0, mask
        det.outer, det.inner, fill = best
        det.ok = True
        det.confidence = float(fill * (1.0 if det.inner is not None else 0.6))
        det.reason = "anello completo" if det.inner is not None else "solo contorno esterno"
        return det, best_score, mask

    def _artificial(self, hole):
        z = getattr(self, "_gate_zone", None)
        if z is None:
            return False
        p = hole.reshape(-1, 2)
        p = p[(p[:, 0] >= 0) & (p[:, 0] < z.shape[1]) & (p[:, 1] >= 0) & (p[:, 1] < z.shape[0])]
        return len(p) > 0 and float(np.mean(z[p[:, 1], p[:, 0]] > 0)) > 0.1

    @staticmethod
    def _quad(c):
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) != 4 or not cv2.isContourConvex(approx):
            return None, 0.0
        corners = order_corners(approx)
        quad_area = cv2.contourArea(corners)
        if quad_area <= 0:
            return None, 0.0
        fill = 1.0 - min(abs(cv2.contourArea(c) / quad_area - 1.0) * 5.0, 1.0)
        refined = refine_quad(c, corners)
        return (refined if refined is not None else corners), fill
