"""Geometry: corner ordering, side refinement, homographies, grids."""
import cv2
import numpy as np

UNIT_SQUARE = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)


def rect_corners(x0, y0, x1, y1):
    """Corners of a rectangle in TL, TR, BR, BL order."""
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], dtype=np.float32)


def order_corners(pts):
    """Orders 4 points as TL, TR, BR, BL (image, y pointing down).
    Valid while the camera roll stays within about +-45 degrees."""
    p = np.asarray(pts, dtype=np.float32).reshape(-1, 2)
    c = p.mean(axis=0)
    ang = np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0])
    p = p[np.argsort(ang)]
    start = int(np.argmin(p.sum(axis=1)))
    return np.roll(p, -start, axis=0)


def looks_like_screen(H_screen2cam, cam_w, cam_h, tol=0.05):
    """True if the quadrilateral is the screen seen in perspective: with a normal webcam (45-80 degrees) the two sides of the
    screen must come out perpendicular and in the right proportions. Rejects windows and objects of other shapes."""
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
    """Refines the 4 corners: every contour point goes to the nearest side,
    one line per side (cv2.fitLine, Huber), intersection of adjacent sides.
    Uses the whole side, not just the corner: it is the basis for reconstructing
    a partly visible border. Returns None if not reliable."""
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
    """Segments of an n x n grid in the unit square: (2*(n+1), 2, 2)."""
    segs = []
    for i in range(n + 1):
        u = i / n
        segs.append([[u, 0], [u, 1]])
        segs.append([[0, u], [1, u]])
    return np.array(segs, dtype=np.float32)


def draw_warped_grid(img, H_unit, n, color, thickness=1):
    """Draws an n x n grid transformed by H_unit (unit square -> img).
    A homography maps lines to lines: transforming the end points is enough."""
    pts = transform_points(H_unit, grid_segments(n).reshape(-1, 2)).reshape(-1, 2, 2)
    for a, b in pts:
        if np.all(np.isfinite(a)) and np.all(np.isfinite(b)):
            a = np.clip(np.round(a), -1e5, 1e5).astype(int)
            b = np.clip(np.round(b), -1e5, 1e5).astype(int)
            cv2.line(img, tuple(a), tuple(b), color, thickness, cv2.LINE_AA)
