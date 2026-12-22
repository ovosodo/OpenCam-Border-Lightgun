"""Finestra diagnostica: immagine webcam con quadrilatero, angoli, griglia dello
schermo riproiettata, punto di mira e statistiche. I tasti sono elencati qui
(OpenCV non ha tooltip: l'aiuto a schermo ne fa le veci)."""
import cv2
import numpy as np

from core.geometry import draw_warped_grid

NAME = "OpenCam Diagnostica"

HELP_LINES = [
    "q/ESC esci   h aiuto   b bordo on/off   [ ] spessore bordo",
    "g griglia inclinata   p riquadro diagnostica nel bersaglio",
    "m maschera   o soglia Otsu/fissa   , . soglia -/+",
    "e r esposizione -/+   a auto   x ricerca esposizione   s impostazioni webcam",
    "t bersaglio in primo piano on/off | sempre attivi: CTRL+ALT+Q esci, CTRL+ALT+F12 emergenza,",
    "CTRL+ALT+X ricerca esposizione, CTRL+ALT+F focus tastiera sul bersaglio",
    "f filtro One Euro   c angoli colorati   l log CSV   w salva config locale",
    "INVIO/n passo successivo della guida   i guida on/off   v solo sensor bar (bordo spento)",
]


def put(img, text, org, scale=0.55, color=(255, 255, 255)):
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)


def draw_diag(frame, mask, det, st, screen_w, screen_h, n, lines, show_mask, show_help, color_names=None):
    img = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR) if (show_mask and mask is not None) else frame.copy()
    if det is not None and det.ok:
        cv2.polylines(img, [np.round(det.outer).astype(np.int32)], True, (0, 255, 0), 2, cv2.LINE_AA)
        if det.inner is not None:
            cv2.polylines(img, [np.round(det.inner).astype(np.int32)], True, (255, 255, 0), 1, cv2.LINE_AA)
        for i, p in enumerate(det.outer):
            cv2.circle(img, tuple(np.round(p).astype(int)), 6, (0, 255, 0), 2)
            tag = "TL TR BR BL".split()[i]
            if det.color_labels is not None and color_names:
                j = det.color_labels[(i - det.rotation) % 4]
                tag += " " + (color_names[j] if j >= 0 else "?")
            put(img, tag, tuple(np.round(p).astype(int) + 8), 0.5, (0, 255, 0))
    if st is not None and st.ok and st.H_screen2cam is not None:   # con la sola sensor bar non c'è
        S = np.diag([screen_w, screen_h, 1.0])
        draw_warped_grid(img, st.H_screen2cam @ S, n, (0, 200, 255), 1)
    h, w = img.shape[:2]
    cv2.drawMarker(img, (w // 2, h // 2), (0, 0, 255), cv2.MARKER_CROSS, 30, 2)
    y = 24
    for ln in lines:
        put(img, ln, (10, y))
        y += 22
    if show_help:
        y = h - 22 * len(HELP_LINES) - 6
        for ln in HELP_LINES:
            put(img, ln, (10, y), 0.5, (180, 255, 180))
            y += 22
    return img
