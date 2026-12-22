"""Test senza webcam: genera lo schermo (bordo + griglia scura + rettangolo bianco
pieno come falso positivo), lo proietta con pose casuali in un'immagine
"webcam" sfocata e rumorosa, e controlla che il punto mirato calcolato
coincida con quello vero. Uso: python tests/test_synthetic.py"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.geometry import rect_corners, transform_points  # noqa: E402
from core.tracking import screen_homography  # noqa: E402
from detectors.border_detector import BorderDetector  # noqa: E402

SW, SH, T = 1024, 768, 30
CW, CH = 1280, 720


def make_screen():
    s = np.zeros((SH, SW), np.uint8)
    s[:, :] = 255
    s[T:SH - T, T:SW - T] = 0
    for i in range(1, 8):
        cv2.line(s, (SW * i // 8, T), (SW * i // 8, SH - T), 90, 1)
        cv2.line(s, (T, SH * i // 8), (SW - T, SH * i // 8), 90, 1)
    cv2.rectangle(s, (300, 250), (520, 400), 255, -1)     # menu bianco del "gioco"
    return s


def run(n=40, seed=1):
    rng = np.random.default_rng(seed)
    screen = make_screen()
    det = BorderDetector()
    errs, fails = [], 0
    for _ in range(n):
        cx, cy = CW / 2 + rng.uniform(-150, 150), CH / 2 + rng.uniform(-90, 90)
        sc = rng.uniform(0.45, 0.75)
        w, h = SW * sc * 0.75, SH * sc * 0.75
        base = np.array([[-w, -h], [w, -h], [w, h], [-w, h]]) / 2
        ang = np.radians(rng.uniform(-20, 20))
        R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
        quad = (base @ R.T) + [cx, cy] + rng.uniform(-35, 35, (4, 2))
        if (quad < 5).any() or (quad[:, 0] > CW - 5).any() or (quad[:, 1] > CH - 5).any():
            continue          # monitor fuori inquadratura: correttamente non rilevabile
        Hs2c = cv2.getPerspectiveTransform(rect_corners(0, 0, SW, SH), quad.astype(np.float32))
        cam = cv2.warpPerspective(screen, Hs2c, (CW, CH))
        cam = cv2.GaussianBlur(cam, (5, 5), 1.2).astype(np.float32)
        cam = np.clip(cam * 0.9 + 15 + rng.normal(0, 6, cam.shape), 0, 255).astype(np.uint8)
        d = det.detect(cv2.cvtColor(cam, cv2.COLOR_GRAY2BGR))
        if not d.ok:
            fails += 1
            continue
        Hc2s = screen_homography(d, SW, SH, 0, T)
        test_pts = [[CW / 2, CH / 2], [CW / 2 - 200, CH / 2 - 120], [CW / 2 + 220, CH / 2 + 100]]
        est = transform_points(Hc2s, test_pts)
        true = transform_points(np.linalg.inv(Hs2c), test_pts)
        errs.extend(np.linalg.norm(est - true, axis=1))
    errs = np.array(errs)
    print(f"pose: {n}  fallite: {fails}  errore schermo px: medio {errs.mean():.2f}  "
          f"RMS {np.sqrt((errs ** 2).mean()):.2f}  max {errs.max():.2f}")
    return fails == 0 and errs.max() < 4.0


def run_colors(n=40, seed=2):
    """Angoli colorati: rotazioni della camera su tutto il giro (0-360 gradi)."""
    import json
    from detectors.corner_colors import CornerColorClassifier, apply_corner_colors, draw_markers
    cfg = json.loads((Path(__file__).resolve().parents[2] / "config" / "default.json").read_text())
    cfg["border"]["thickness"] = T
    screen = cv2.cvtColor(make_screen(), cv2.COLOR_GRAY2BGR)
    draw_markers(screen, cfg)
    rng = np.random.default_rng(seed)
    det = BorderDetector(color_mask=True)
    cls = CornerColorClassifier(cfg["corners"]["colors"], cfg["corners"]["min_sat"], cfg["corners"]["min_val"])
    errs, fails, wrong_rot, inner_ok = [], 0, 0, 0
    for _ in range(n):
        cx, cy = CW / 2 + rng.uniform(-100, 100), CH / 2 + rng.uniform(-60, 60)
        sc = rng.uniform(0.4, 0.55)
        w, h = SW * sc * 0.75, SH * sc * 0.75
        base = np.array([[-w, -h], [w, -h], [w, h], [-w, h]]) / 2
        ang = np.radians(rng.uniform(0, 360))
        R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
        quad = (base @ R.T) + [cx, cy] + rng.uniform(-25, 25, (4, 2))
        Hs2c = cv2.getPerspectiveTransform(rect_corners(0, 0, SW, SH), quad.astype(np.float32))
        cam = cv2.warpPerspective(screen, Hs2c, (CW, CH))
        cam = cv2.GaussianBlur(cam, (5, 5), 1.2).astype(np.float32)
        cam = np.clip(cam * 0.9 + 15 + rng.normal(0, 6, cam.shape), 0, 255).astype(np.uint8)
        d0 = det.detect(cam)
        inner_ok += int(d0.inner is not None)
        d = apply_corner_colors(cam, d0, SW, SH, cfg, cls, det.last_hsv)
        if not d.ok or d.color_matches < 3:
            fails += 1
            continue
        Hc2s = screen_homography(d, SW, SH, 0, T)
        est = transform_points(Hc2s, [[CW / 2, CH / 2]])
        true = transform_points(np.linalg.inv(Hs2c), [[CW / 2, CH / 2]])
        e = float(np.linalg.norm(est - true))
        wrong_rot += int(e > 50)
        errs.append(e)
    errs = np.array(errs)
    print(f"angoli colorati - pose: {n}  colori non riconosciuti: {fails}  rotazione sbagliata: {wrong_rot}  anello completo: {inner_ok}/{n}  "
          f"errore px medio {errs.mean():.2f} max {errs.max():.2f}")
    return fails == 0 and wrong_rot == 0 and errs.max() < 4.0


def run_bright_wall(n=40, seed=5, tophat=True):
    """Caso reale peggiore: muro chiaro (190) e cornice del monitor chiara (200) attaccati al
    bordo, webcam sovraesposta. Senza top-hat il bordo si fonde con lo sfondo."""
    rng = np.random.default_rng(seed)
    screen = make_screen()
    det = BorderDetector(tophat=tophat, extra_thresholds=())
    errs, fails = [], 0
    for _ in range(n):
        cx, cy = CW / 2 + rng.uniform(-120, 120), CH / 2 + rng.uniform(-70, 70)
        sc = rng.uniform(0.45, 0.7)
        w, h = SW * sc * 0.75, SH * sc * 0.75
        base = np.array([[-w, -h], [w, -h], [w, h], [-w, h]]) / 2
        ang = np.radians(rng.uniform(-15, 15))
        R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
        quad = (base @ R.T) + [cx, cy] + rng.uniform(-25, 25, (4, 2))
        Hs2c = cv2.getPerspectiveTransform(rect_corners(0, 0, SW, SH), quad.astype(np.float32))
        cam = cv2.warpPerspective(screen, Hs2c, (CW, CH), borderValue=190)        # muro chiaro
        q = np.round(quad).astype(np.int32)
        cv2.polylines(cam, [q], True, 200, 6)                                     # cornice chiara
        cam = cv2.warpPerspective(screen, Hs2c, (CW, CH), dst=cam, borderMode=cv2.BORDER_TRANSPARENT)
        cam = cv2.GaussianBlur(cam, (5, 5), 1.2).astype(np.float32)
        cam = np.clip(cam * 1.1 + rng.normal(0, 6, cam.shape), 0, 255).astype(np.uint8)
        d = det.detect(cv2.cvtColor(cam, cv2.COLOR_GRAY2BGR))
        if not d.ok or d.inner is None:
            fails += 1
            continue
        Hc2s = screen_homography(d, SW, SH, 0, T)
        est = transform_points(Hc2s, [[CW / 2, CH / 2]])
        true = transform_points(np.linalg.inv(Hs2c), [[CW / 2, CH / 2]])
        errs.append(float(np.linalg.norm(est - true)))
    errs = np.array(errs) if errs else np.array([999.0])
    print(f"muro chiaro, top-hat {'ON ' if tophat else 'OFF'} - pose: {n}  anello non trovato: {fails}  "
          f"errore px medio {errs.mean():.2f} max {errs.max():.2f}")
    return fails == 0 and errs.max() < 4.0


if __name__ == "__main__":
    run_bright_wall(tophat=False)
    ok = run() & run_bright_wall()
    print("ESITO:", "SUPERATO" if ok else "FALLITO")
    sys.exit(0 if ok else 1)
