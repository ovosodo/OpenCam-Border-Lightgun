"""Pipeline di mira per fotogramma, condivisa da main.py (test) e dall'applicazione:
bordo (fascia attorno al bordo previsto, interno della cornice ignorato, conferma del solo
contorno esterno) -> omografia -> punto mirato; sensor bar (calibrazione dal bordo, mira da 2
punti quando il bordo manca); conferma dei salti grandi."""
import cv2
import numpy as np

from core.geometry import looks_like_screen, rect_corners
from core.tracking import Tracker
from detectors.border_detector import BorderDetector
from detectors.corner_colors import CornerColorClassifier, apply_corner_colors
from detectors.sensor_bar import PairTracker, SensorBar


SHAPE_CONFIRM_S = 1.0                       # senza sensor bar: il solo contorno vale se resta a forma di schermo per questo tempo
SHAPE_GAP_S = 0.2                           # un fotogramma disturbato non fa ripartire il conteggio


class AimPipeline:
    def __init__(self, cfg, mon):
        self.cfg, self.mon = cfg, mon
        d = cfg["detector"]
        self.det = BorderDetector(d["use_otsu"], d["min_threshold"], d["fixed_threshold"],
                                  d["min_area_frac"], d["blur"], color_mask=cfg["corners"]["enabled"],
                                  tophat=d.get("tophat", True), tophat_frac=d.get("tophat_frac", 0.05))
        cc = cfg["corners"]
        self.colors = CornerColorClassifier(cc["colors"], cc["min_sat"], cc["min_val"])
        self.tracker = Tracker(cfg, mon["w"], mon["h"])
        sbc = cfg.get("sensor_bar", {"enabled": False})
        self.sbar = SensorBar(sbc.get("threshold", "auto"))
        if sbc.get("calib"):
            self.sbar.calib = np.array(sbc["calib"], np.float32)
            self.sbar.calib_samples = 10            # calibrazione salvata: affidabile, non la cambia il primo riflesso
        self.pair_tracker = PairTracker()
        self.sensor_only = False
        self.last_ring_outer, self.last_ring_t = None, -10.0
        self.oo_cand, self.oo_streak = None, 0
        self.last_s2c, self.last_s2c_t = None, -10.0
        self.last_aim, self.jump_pending = None, None
        self.pair = None
        self.shape_since, self.shape_last = 0.0, -10.0   # da quando, e ultima volta, il contorno ha la forma dello schermo
        self.monitor_ok = False                     # schermo riconosciuto con certezza (non una finestra chiara)

    # ---------- bordo
    def _band_gate(self, shape, Hs2c):
        """Fascia attorno al bordo previsto: l'interno della cornice (oltre 8% del lato corto dal
        bordo interno) viene ignorato; verso l'esterno 25% della larghezza per i movimenti rapidi."""
        Wm, Hm = self.mon["w"], self.mon["h"]
        b = self.cfg["border"]
        m, t = b["margin"], b["thickness"]
        d_out, d_in = 0.25 * Wm, 0.08 * min(Wm, Hm)
        outer = rect_corners(m - d_out, m - d_out, Wm - m + d_out, Hm - m + d_out)
        inner = rect_corners(m + t + d_in, m + t + d_in, Wm - m - t - d_in, Hm - m - t - d_in)
        gate = np.zeros(shape[:2], np.uint8)
        for poly, val in ((outer, 255), (inner, 0)):
            p = cv2.perspectiveTransform(poly.reshape(-1, 1, 2), Hs2c).reshape(-1, 2)
            if not np.all(np.isfinite(p)):
                return None
            cv2.fillConvexPoly(gate, np.clip(np.round(p), -1e5, 1e5).astype(np.int32), val)
        return gate

    def detect_border(self, frame, t):
        b = self.cfg["border"]
        ew, eh = self.mon["w"] - 2 * b["margin"], self.mon["h"] - 2 * b["margin"]
        self.det.expected_hole_ratio = ((ew - 2 * b["thickness"]) * (eh - 2 * b["thickness"])) / float(ew * eh)
        gate = self._band_gate(frame.shape, self.last_s2c) if (self.last_s2c is not None and
                                                               t - self.last_s2c_t < 0.5) else None
        det = self.det.detect(frame, gate) if gate is not None else self.det.detect(frame)
        if gate is not None and not det.ok:
            det = self.det.detect(frame)                       # bordo fuori fascia: ricerca completa
        if det.ok and det.inner is None:
            # solo contorno esterno: valido se coincide con un bordo recente, o se stabile 10 fotogrammi
            diag_len = float(np.linalg.norm(det.outer[2] - det.outer[0]))
            recent = (self.last_ring_outer is not None and t - self.last_ring_t <= 1.0 and
                      float(np.max(np.linalg.norm(det.outer - self.last_ring_outer, axis=1))) <= 0.2 * diag_len)
            if not recent:
                if self.oo_cand is not None and \
                        float(np.max(np.linalg.norm(det.outer - self.oo_cand, axis=1))) < 0.05 * diag_len:
                    self.oo_streak += 1
                else:
                    self.oo_streak = 1
                self.oo_cand = det.outer.copy()
                if self.oo_streak < 10:
                    det.ok = False
                    det.reason = f"solo contorno esterno in conferma ({self.oo_streak}/10)"
        if det.ok:
            self.last_ring_outer, self.last_ring_t = det.outer.copy(), t
        return apply_corner_colors(frame, det, self.mon["w"], self.mon["h"], self.cfg, self.colors, self.det.last_hsv)

    # ---------- tutto
    def process(self, frame, t):
        """Restituisce (det, st): rilevamento del bordo e stato di mira (st.source = bordo / sensor bar)."""
        Wm, Hm = self.mon["w"], self.mon["h"]
        det = self.detect_border(frame, t)
        st = self.tracker.update(det, frame.shape, t)
        if st.ok:
            self.last_s2c, self.last_s2c_t = st.H_screen2cam, t
        self.pair = None
        if self.cfg.get("sensor_bar", {}).get("enabled"):
            if self.sensor_only:
                st = type(st)(cam_shape=frame.shape[:2])
            exclude = None
            if st.ok:
                exclude = cv2.perspectiveTransform(np.float32([[[-5, -5]], [[Wm + 5, -5]], [[Wm + 5, Hm + 5]],
                                                               [[-5, Hm + 5]]]), st.H_screen2cam).reshape(-1, 2)
            self.pair = self.pair_tracker.update(
                self.sbar.find_pair(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), exclude), t)
            if self.pair is not None and st.ok:
                if det.inner is not None or self.sbar.matches(self.pair, st.H_cam2screen, Wm):
                    self.sbar.calibrate(self.pair, st.H_cam2screen)
            elif self.pair is not None and self.sbar.calib is not None:
                a = self.sbar.aim(self.pair, ((frame.shape[1] - 1) / 2.0, (frame.shape[0] - 1) / 2.0))
                if a is not None and -0.5 * Wm < a[0] < 1.5 * Wm and -0.5 * Hm < a[1] < 1.5 * Hm:
                    st.ok, st.aim, st.aim_raw, st.source, st.confidence = True, a, a, "sensor bar", 0.5
                    st.on_screen = bool(0 <= a[0] < Wm and 0 <= a[1] < Hm)
        # certezza: anello completo, oppure contorno con i LED al posto giusto (o la sola sensor bar, se scelta)
        self.monitor_ok = st.ok and (
            st.source == "sensor bar" and self.sensor_only or st.source == "bordo" and
            (det.inner is not None or (self.pair is not None and self.sbar.matches(self.pair, st.H_cam2screen, Wm))))
        if not self.cfg.get("sensor_bar", {}).get("enabled"):
            shape = st.ok and looks_like_screen(st.H_screen2cam, frame.shape[1], frame.shape[0])
            if shape:
                if t - self.shape_last > SHAPE_GAP_S:
                    self.shape_since = t
                self.shape_last = t
            self.monitor_ok = self.monitor_ok or (shape and t - self.shape_since >= SHAPE_CONFIRM_S)
        # salto > 1/4 di schermo in un fotogramma: applicato solo se il successivo lo conferma
        if st.ok and self.last_aim is not None and float(np.hypot(*(st.aim - self.last_aim))) > 0.25 * Wm:
            if self.jump_pending is None or float(np.hypot(*(st.aim - self.jump_pending))) > 0.1 * Wm:
                self.jump_pending = st.aim.copy()
                st.ok = False
            else:
                self.jump_pending = None
        else:
            self.jump_pending = None
        if st.ok:
            self.last_aim = st.aim.copy()
        return det, st

    def score_frame(self, frame, t):
        """Punteggio per la ricerca esposizione: 0 nessun bordo, 1 contorno, 2 anello completo (+colori)."""
        d = self.det.detect(frame)
        d = apply_corner_colors(frame, d, self.mon["w"], self.mon["h"], self.cfg, self.colors, self.det.last_hsv)
        return (1.0 + (d.inner is not None) + d.color_matches / 4.0) if d.ok else 0.0
