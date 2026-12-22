"""Wii sensor bar (2 groups of infrared LEDs above the monitor).
- Detection: small very bright spots; the 3 LEDs at each end are merged
  (dilation) into a single spot; the most plausible pair is chosen (almost horizontal,
  similar size).
- Automatic calibration: when the border is tracked (homography known) the two spots are
  mapped to screen coordinates (they are above the screen: negative y) and averaged over time.
- "Wiimote-style" pointing: without the border, a similarity transform (translation, rotation,
  scale) camera -> screen is derived from the 2 points. It does not correct perspective: the error
  grows when aiming far from the centre or at an angle, as on the Wii.
Normal webcams filter infrared: the LEDs may look faint or invisible."""
import cv2
import numpy as np


class SensorBar:
    def __init__(self, threshold="auto", merge_px=35, min_area=2, max_area=600, calib_alpha=0.1):
        self.threshold, self.merge_px = threshold, merge_px
        self.min_area, self.max_area, self.calib_alpha = min_area, max_area, calib_alpha
        self.calib = None            # np.array([[xL, yL], [xR, yR]]) in screen pixels
        self.calib_samples = 0
        self.moved, self.moved_n = None, 0   # possible new position and samples confirming it
        self.last = None             # diagnostic dict of the last frame

    # ---------- detection
    def _blobs(self, gray, exclude_poly=None):
        if exclude_poly is not None:              # the screen counts neither for the threshold nor for the LEDs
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
        if exclude_poly is not None:                      # no screen/border
            cv2.fillConvexPoly(mask, np.round(exclude_poly).astype(np.int32), 0)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (self.merge_px, self.merge_px))
        merged = cv2.dilate(mask, k)
        n, labels, stats, _ = cv2.connectedComponentsWithStats(merged)
        out = []
        max_box = (self.max_area + self.merge_px * 40) * 4
        for i in range(1, min(n, 200)):
            x, y, w, h, a = stats[i]
            if w * h > max_box:               # area too large: not a group of LEDs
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
        """Screen not recognised yet: blackens large bright areas (screen, windows, lamps), which would otherwise
        merge with the LEDs, very close to the monitor edge."""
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
        pair = sorted([best[0]["pt"], best[1]["pt"]], key=lambda p: p[0])   # left, right
        self.last["pair"] = np.array(pair, np.float32)
        return self.last["pair"]

    # ---------- calibration and pointing
    @staticmethod
    def to_screen(pair_cam, H_cam2screen):
        return cv2.perspectiveTransform(pair_cam.reshape(-1, 1, 2), H_cam2screen).reshape(-1, 2)

    def matches(self, pair_cam, H_cam2screen, screen_w, tol=60):
        """True if the LEDs fall where they should relative to the screen found: confirms it really is the monitor."""
        s = self.to_screen(pair_cam, H_cam2screen)
        if self.calib is None:
            return bool((s[:, 1] < 0).all() and (s[:, 0] > 0).all() and (s[:, 0] < screen_w).all())
        return float(np.max(np.linalg.norm(s - self.calib, axis=1))) <= tol

    def calibrate(self, pair_cam, H_cam2screen):
        s = self.to_screen(pair_cam, H_cam2screen)
        if not (s[:, 1] < 0).all():          # the bar must be above the screen
            return False
        if self.calib is not None and self.calib_samples >= 10 and \
                np.max(np.linalg.norm(s - self.calib, axis=1)) > 20:
            self.calib_rejected = getattr(self, "calib_rejected", 0) + 1     # outlier sample (reflection, light)
            if self.moved is not None and np.max(np.linalg.norm(s - self.moved, axis=1)) <= 20:
                self.moved_n += 1
            else:
                self.moved, self.moved_n = s, 1
            if self.moved_n < 45:
                return False
            self.calib = None                # outlier but always the same (~1.5 s): the bar was really moved
        self.moved, self.moved_n = None, 0
        self.calib = s if self.calib is None else (1 - self.calib_alpha) * self.calib + self.calib_alpha * s
        self.calib_samples += 1
        return True

    def aim(self, pair_cam, cam_pt):
        """Camera->screen similarity from the 2 points (complex numbers)."""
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
    """Accepts the IR pair only if consistent over time: after a loss `acquire` consecutive
    consistent frames are needed; then every new pair must be close to the previous one
    (movement < `move_frac` of the LED distance, LED distance changing < 30%).
    Prevents lamps, bezels or screen content from being taken for the sensor bar."""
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
        """Returns the pair if reliable, otherwise None."""
        if self.last is not None and t - self.last_t > self.timeout:
            self.reset()
        if pair is None:
            return None
        if self.last is not None and not self._coherent(self.last, pair):
            self.bad = getattr(self, "bad", 0) + 1
            if self.bad < 3:
                return None               # reflection or isolated light: ignored, the good pair is kept
            self.reset()                  # 3 in a row: the bar really moved, lock again
        self.bad = 0
        self.streak += 1
        self.last, self.last_t = pair, t
        return pair if self.streak >= self.acquire else None
