"""Pointing: from the detected border to the camera->screen homography and the aim point."""
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from core.filtering import PointFilter
from core.geometry import rect_corners, transform_points


def screen_homography(det, screen_w, screen_h, margin, thickness, ransac_px=25.0):
    """Camera->screen homography. Uses the outer contour of the border and, if present,
    also the inner one (8 points): overexposure widens the outer one and
    shrinks the inner one, so using both partly cancels the error.
    With 8 points RANSAC is used: an inconsistent corner (e.g. a light monitor
    bezel touching the border) is discarded without throwing away the others.
    det.outer_rejected = number of discarded corners."""
    det.outer_rejected = 0
    src = [det.outer]
    dst = [rect_corners(margin, margin, screen_w - margin, screen_h - margin)]
    if det.inner is not None:
        m = margin + thickness
        src.append(det.inner)
        dst.append(rect_corners(m, m, screen_w - m, screen_h - m))
    src = np.vstack(src).astype(np.float32)
    dst = np.vstack(dst).astype(np.float32)
    if len(src) == 4:
        return cv2.getPerspectiveTransform(src, dst)
    H, inl = cv2.findHomography(src, dst, cv2.RANSAC, ransac_px)
    if H is None:
        return None
    det.outer_rejected = int(len(src) - int(inl.sum()))
    if det.outer_rejected:
        keep = inl.ravel().astype(bool)
        if keep.sum() >= 4:
            H, _ = cv2.findHomography(src[keep], dst[keep], 0)
    return H


@dataclass
class TrackState:
    ok: bool = False
    aim: Optional[np.ndarray] = None       # aim point, screen pixels
    aim_raw: Optional[np.ndarray] = None   # unfiltered
    on_screen: bool = False
    H_cam2screen: Optional[np.ndarray] = None
    H_screen2cam: Optional[np.ndarray] = None
    outer: Optional[np.ndarray] = None
    inner: Optional[np.ndarray] = None
    cam_shape: Optional[tuple] = None
    confidence: float = 0.0
    source: str = "border"                 # "border" or "sensor bar"


class Tracker:
    def __init__(self, cfg, screen_w, screen_h):
        self.cfg = cfg                       # shared dict, changeable at runtime
        self.w, self.h = screen_w, screen_h
        f = cfg["filter"]
        self.filter = PointFilter(min_cutoff=f["min_cutoff"], beta=f["beta"])
        self.aim_cam = None                  # aim point in the image (None = centre)

    def update(self, det, frame_shape, t):
        st = TrackState(cam_shape=frame_shape[:2], confidence=det.confidence)
        if not det.ok:
            self.filter.reset()
            return st
        b = self.cfg["border"]
        Hc2s = screen_homography(det, self.w, self.h, b["margin"], b["thickness"])
        if Hc2s is None:
            self.filter.reset()
            return st
        ch, cw = frame_shape[:2]
        cam_pt = self.aim_cam if self.aim_cam is not None else ((cw - 1) / 2.0, (ch - 1) / 2.0)
        raw = transform_points(Hc2s, [cam_pt])[0]
        aim = raw
        if self.cfg["filter"]["enabled"]:
            aim = np.array(self.filter(float(raw[0]), float(raw[1]), t), dtype=np.float32)
        st.ok = True
        st.aim, st.aim_raw = aim, raw
        st.on_screen = bool(0 <= aim[0] < self.w and 0 <= aim[1] < self.h)
        st.H_cam2screen = Hc2s
        st.H_screen2cam = np.linalg.inv(Hc2s)
        st.outer, st.inner = det.outer, det.inner
        return st
