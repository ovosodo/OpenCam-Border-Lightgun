"""Sensor bar Wii (2 gruppi di LED infrarossi sopra il monitor).
- Rilevamento: piccole macchie molto luminose; i 3 LED di ogni estremità vengono uniti
  (dilatazione) in un'unica macchia; si sceglie la coppia più plausibile (quasi orizzontale,
  dimensioni simili).
- Calibrazione automatica: quando il bordo è tracciato (omografia nota) le due macchie vengono
  riportate in coordinate schermo (stanno sopra lo schermo: y negativa) e mediate nel tempo.
- Puntamento "stile Wiimote": senza bordo, dai 2 punti si ricava una similitudine
  (traslazione, rotazione, scala) camera -> schermo. Non corregge la prospettiva: l'errore
  cresce mirando lontano dal centro o di sbieco, come sul Wii.
Le webcam normali filtrano l'infrarosso: i LED possono risultare deboli o invisibili."""
import cv2
import numpy as np


class SensorBar:
    def __init__(self, threshold="auto", merge_px=35, min_area=2, max_area=600, calib_alpha=0.1):
        self.threshold, self.merge_px = threshold, merge_px
        self.min_area, self.max_area, self.calib_alpha = min_area, max_area, calib_alpha
        self.calib = None            # np.array([[xL, yL], [xR, yR]]) in pixel schermo
        self.calib_samples = 0
        self.moved, self.moved_n = None, 0   # nuova posizione possibile e campioni che la confermano
        self.last = None             # dict di diagnostica dell'ultimo fotogramma

    # ---------- rilevamento
    def _blobs(self, gray, exclude_poly=None):
        if exclude_poly is not None:              # lo schermo non conta né per la soglia né per i LED
            gray = gray.copy()
            cv2.fillConvexPoly(gray, np.round(exclude_poly).astype(np.int32), 0)
        else:
            gray = self._hide_bright_areas(gray)
        if self.threshold == "auto":
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()
            p999 = int(np.searchsorted(np.cumsum(hist), 0.999 * hist.sum()))
            thr = max(50, int(0.7 * p999))
        else:
            thr = int(self.threshold)
        _, mask = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
        if exclude_poly is not None:                      # niente schermo/bordo
            cv2.fillConvexPoly(mask, np.round(exclude_poly).astype(np.int32), 0)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (self.merge_px, self.merge_px))
        merged = cv2.dilate(mask, k)
        n, labels, stats, _ = cv2.connectedComponentsWithStats(merged)
        out = []
        max_box = (self.max_area + self.merge_px * 40) * 4
        for i in range(1, min(n, 200)):
            x, y, w, h, a = stats[i]
            if w * h > max_box:               # zona troppo grande: non è un gruppo di LED
                continue
            sel = (labels[y:y + h, x:x + w] == i) & (mask[y:y + h, x:x + w] > 0)
            area = int(sel.sum())
            if area < self.min_area or area > self.max_area:
                continue
            ys, xs = np.nonzero(sel)
            wt = gray[y:y + h, x:x + w][ys, xs].astype(np.float32)
            out.append({"pt": np.array([x + np.average(xs, weights=wt), y + np.average(ys, weights=wt)], np.float32),
                        "area": area, "lum": float(wt.mean())})
        return out, thr

    def _hide_bright_areas(self, gray):
        """Schermo non ancora riconosciuto: annerisce le grandi zone luminose (schermo, finestre, lampade), che altrimenti
        si fondono con i LED, vicinissimi al bordo del monitor."""
        _, mask = cv2.threshold(gray, max(100, int(0.6 * float(gray.max()))), 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hulls = [h for h in (cv2.convexHull(c) for c in contours if len(c) > 2) if cv2.contourArea(h) > 2 * self.max_area]
        if not hulls:
            return gray
        hide = np.zeros_like(gray)
        for h in hulls:
            cv2.fillConvexPoly(hide, h, 255)
        gray = gray.copy()
        gray[cv2.dilate(hide, np.ones((7, 7), np.uint8)) > 0] = 0
        return gray

    def find_pair(self, gray, exclude_poly=None):
        blobs, thr = self._blobs(gray, exclude_poly)
        best, best_s = None, 0.0
        W = gray.shape[1]
        for i in range(len(blobs)):
            for j in range(i + 1, len(blobs)):
                a, b = blobs[i], blobs[j]
                d = b["pt"] - a["pt"]
                dx, dy = abs(float(d[0])), abs(float(d[1]))
                if dx < 0.03 * W or dx > 0.8 * W or dy > 0.35 * dx:
                    continue
                size_ratio = min(a["area"], b["area"]) / max(a["area"], b["area"])
                if size_ratio < 0.25:
                    continue
                s = (a["lum"] + b["lum"]) * size_ratio
                if s > best_s:
                    best_s, best = s, (a, b)
        self.last = {"blobs": len(blobs), "thr": thr, "pair": None}
        if best is None:
            return None
        pair = sorted([best[0]["pt"], best[1]["pt"]], key=lambda p: p[0])   # sinistra, destra
        self.last["pair"] = np.array(pair, np.float32)
        return self.last["pair"]

    # ---------- calibrazione e puntamento
    @staticmethod
    def to_screen(pair_cam, H_cam2screen):
        return cv2.perspectiveTransform(pair_cam.reshape(-1, 1, 2), H_cam2screen).reshape(-1, 2)

    def matches(self, pair_cam, H_cam2screen, screen_w, tol=60):
        """True se i LED cadono dove devono stare rispetto allo schermo trovato: conferma che è davvero il monitor."""
        s = self.to_screen(pair_cam, H_cam2screen)
        if self.calib is None:
            return bool((s[:, 1] < 0).all() and (s[:, 0] > 0).all() and (s[:, 0] < screen_w).all())
        return float(np.max(np.linalg.norm(s - self.calib, axis=1))) <= tol

    def calibrate(self, pair_cam, H_cam2screen):
        s = self.to_screen(pair_cam, H_cam2screen)
        if not (s[:, 1] < 0).all():          # la barra deve stare sopra lo schermo
            return False
        if self.calib is not None and self.calib_samples >= 10 and \
                np.max(np.linalg.norm(s - self.calib, axis=1)) > 20:
            self.calib_rejected = getattr(self, "calib_rejected", 0) + 1     # campione anomalo (riflesso, luce)
            if self.moved is not None and np.max(np.linalg.norm(s - self.moved, axis=1)) <= 20:
                self.moved_n += 1
            else:
                self.moved, self.moved_n = s, 1
            if self.moved_n < 45:
                return False
            self.calib = None                # anomalo ma sempre uguale (~1,5 s): la barra è stata spostata davvero
        self.moved, self.moved_n = None, 0
        self.calib = s if self.calib is None else (1 - self.calib_alpha) * self.calib + self.calib_alpha * s
        self.calib_samples += 1
        return True

    def aim(self, pair_cam, cam_pt):
        """Similitudine camera->schermo dai 2 punti (numeri complessi)."""
        if self.calib is None:
            return None
        pL, pR = complex(*pair_cam[0]), complex(*pair_cam[1])
        sL, sR = complex(*self.calib[0]), complex(*self.calib[1])
        if abs(pR - pL) < 1e-6:
            return None
        z = (sR - sL) / (pR - pL)
        a = sL + z * (complex(*cam_pt) - pL)
        return np.array([a.real, a.imag], np.float32)


class PairTracker:
    """Accetta la coppia IR solo se coerente nel tempo: dopo una perdita servono `acquire`
    fotogrammi consecutivi coerenti; poi ogni nuova coppia deve essere vicina alla precedente
    (spostamento < `move_frac` della distanza tra i LED, distanza tra i LED che cambia < 30%).
    Evita che lampade, cornici o contenuto dello schermo vengano presi per la sensor bar."""
    def __init__(self, acquire=5, move_frac=0.35, timeout=0.3):
        self.acquire, self.move_frac, self.timeout = acquire, move_frac, timeout
        self.last, self.last_t, self.streak = None, -1.0, 0

    def reset(self):
        self.last, self.streak = None, 0

    def _coherent(self, a, b):
        sa, sb = float(np.linalg.norm(a[1] - a[0])), float(np.linalg.norm(b[1] - b[0]))
        if sa < 1 or not (0.7 < sb / sa < 1.43):
            return False
        return float(np.max(np.linalg.norm(b - a, axis=1))) < self.move_frac * sa

    def update(self, pair, t):
        """Restituisce la coppia se affidabile, altrimenti None."""
        if self.last is not None and t - self.last_t > self.timeout:
            self.reset()
        if pair is None:
            return None
        if self.last is not None and not self._coherent(self.last, pair):
            self.bad = getattr(self, "bad", 0) + 1
            if self.bad < 3:
                return None               # riflesso o luce isolata: ignorato, si tiene la coppia buona
            self.reset()                  # 3 di fila: la barra si è davvero spostata, si riaggancia
        self.bad = 0
        self.streak += 1
        self.last, self.last_t = pair, t
        return pair if self.streak >= self.acquire else None
