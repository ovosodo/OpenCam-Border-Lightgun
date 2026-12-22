"""Geometria: ordinamento angoli, raffinamento dei lati, omografie, griglie."""
import cv2
import numpy as np

UNIT_SQUARE = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)


def rect_corners(x0, y0, x1, y1):
    """Angoli di un rettangolo in ordine TL, TR, BR, BL."""
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], dtype=np.float32)


def order_corners(pts):
    """Ordina 4 punti come TL, TR, BR, BL (immagine, y verso il basso).
    Valido finché la camera è ruotata (roll) entro circa +-45 gradi."""
    p = np.asarray(pts, dtype=np.float32).reshape(-1, 2)
    c = p.mean(axis=0)
    ang = np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0])
    p = p[np.argsort(ang)]
    start = int(np.argmin(p.sum(axis=1)))
    return np.roll(p, -start, axis=0)


def looks_like_screen(H_screen2cam, cam_w, cam_h, tol=0.05):
    """True se il quadrilatero è lo schermo visto in prospettiva: con una webcam normale (45-80 gradi) i due lati dello
    schermo devono risultare perpendicolari e nelle proporzioni giuste. Scarta finestre e oggetti di altra forma."""
    H = np.array([[1, 0, -cam_w / 2.0], [0, 1, -cam_h / 2.0], [0, 0, 1]]) @ np.asarray(H_screen2cam, np.float64)
    for f in np.linspace(0.6, 1.2, 13) * cam_w:
        a, b = H[:, 0] / (f, f, 1.0), H[:, 1] / (f, f, 1.0)
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if min(na, nb) > 0 and abs(np.log(na / nb)) <= tol and abs(a @ b) / (na * nb) <= tol:
            return True
    return False


def _point_segment_dist(pts, a, b):
    ab = b - a
    t = np.clip(((pts - a) @ ab) / max(float(ab @ ab), 1e-9), 0.0, 1.0)
    return np.linalg.norm(pts - (a + t[:, None] * ab), axis=1)


def _intersect(l1, l2):
    (d1, p1), (d2, p2) = l1, l2
    A = np.array([[d1[0], -d2[0]], [d1[1], -d2[1]]], dtype=np.float64)
    if abs(np.linalg.det(A)) < 1e-9:
        return None
    t = np.linalg.solve(A, (p2 - p1).astype(np.float64))
    return p1 + t[0] * d1


def refine_quad(contour, corners, corner_margin=0.1):
    """Raffina i 4 angoli: ogni punto del contorno va al lato più vicino,
    una retta per lato (cv2.fitLine, Huber), intersezione dei lati adiacenti.
    Usa tutto il lato, non solo l'angolo: è la base della futura ricostruzione
    del bordo parzialmente visibile. Restituisce None se non affidabile."""
    pts = contour.reshape(-1, 2).astype(np.float32)
    n = len(corners)
    dists = np.stack([_point_segment_dist(pts, corners[k], corners[(k + 1) % n])
                      for k in range(n)], axis=1)
    side = np.argmin(dists, axis=1)
    lines = []
    for k in range(n):
        a, b = corners[k], corners[(k + 1) % n]
        length = float(np.linalg.norm(b - a))
        sel = pts[side == k]
        if len(sel) < 5:
            return None
        da = np.linalg.norm(sel - a, axis=1)
        db = np.linalg.norm(sel - b, axis=1)
        sel = sel[(da > corner_margin * length) & (db > corner_margin * length)]
        if len(sel) < 5:
            return None
        vx, vy, x0, y0 = cv2.fitLine(sel, cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append((np.array([vx, vy]), np.array([x0, y0])))
    out = []
    for k in range(n):
        p = _intersect(lines[(k - 1) % n], lines[k])
        if p is None:
            return None
        out.append(p)
    out = np.array(out, dtype=np.float32)
    perimeter = cv2.arcLength(corners.reshape(-1, 1, 2), True)
    if np.max(np.linalg.norm(out - corners, axis=1)) > 0.025 * perimeter:
        return None
    return out


def transform_points(H, pts):
    p = np.asarray(pts, dtype=np.float32).reshape(-1, 1, 2)
    return cv2.perspectiveTransform(p, H).reshape(-1, 2)


def grid_segments(n):
    """Segmenti di una griglia n x n nel quadrato unitario: (2*(n+1), 2, 2)."""
    segs = []
    for i in range(n + 1):
        u = i / n
        segs.append([[u, 0], [u, 1]])
        segs.append([[0, u], [1, u]])
    return np.array(segs, dtype=np.float32)


def draw_warped_grid(img, H_unit, n, color, thickness=1):
    """Disegna una griglia n x n trasformata da H_unit (quadrato unitario -> img).
    Un'omografia manda rette in rette: basta trasformare gli estremi."""
    pts = transform_points(H_unit, grid_segments(n).reshape(-1, 2)).reshape(-1, 2, 2)
    for a, b in pts:
        if np.all(np.isfinite(a)) and np.all(np.isfinite(b)):
            a = np.clip(np.round(a), -1e5, 1e5).astype(int)
            b = np.clip(np.round(b), -1e5, 1e5).astype(int)
            cv2.line(img, tuple(a), tuple(b), color, thickness, cv2.LINE_AA)
