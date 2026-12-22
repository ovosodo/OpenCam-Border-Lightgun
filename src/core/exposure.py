"""Automatic webcam exposure search, checking that the driver actually applied it.
`wait(s)` is the caller's wait function (e.g. cv2.waitKey for OpenCV windows, time.sleep in the background)."""
import time

import cv2


def mean_gray(cam, wait, seconds=0.5):
    vals, last, t_end = [], -1, time.perf_counter() + seconds
    while time.perf_counter() < t_end:
        s, f, _ = cam.latest()
        if f is not None and s != last:
            last = s
            vals.append(float(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).mean()))
        wait(0.01)
    return sum(vals) / max(len(vals), 1)


def apply_exposure_verified(cam, ev, expected, wait, log):
    """Some drivers (MSMF) do not apply a new value after a series of changes: check it
    from the image brightness and retry going through automatic exposure."""
    for attempt in range(3):
        if attempt:
            cam.set_auto_exposure()
            mean_gray(cam, wait, 0.4)
        cam.set_exposure(ev)
        mean_gray(cam, wait, 0.6)
        g = mean_gray(cam, wait, 0.4)
        ok = expected is None or abs(g - expected) <= max(8.0, 0.3 * expected)
        log(f"  exposure check {ev}: brightness {g:.1f} (expected {'?' if expected is None else f'{expected:.1f}'})"
            f" -> {'ok' if ok else 'NOT applied'}")
        if ok:
            return True
    log(f"Exposure {ev} cannot be applied: back to automatic")
    cam.set_auto_exposure()
    return False


def exposure_sweep(cam, score_frame, values, wait, log):
    """Tries the exposures (darkest first) and keeps a good short value (more fps, less blur).
    score_frame(frame, t) -> score. Returns the chosen value or None."""
    results, gray_by_ev = [], {}
    for ev in sorted(values):
        readback = cam.set_exposure(ev)
        t_end = time.perf_counter() + 0.6
        while time.perf_counter() < t_end:
            wait(0.02)
        score, n, last = 0.0, 0, -1
        t_end = time.perf_counter() + 0.8
        while time.perf_counter() < t_end:
            s, f, t = cam.latest()
            if f is not None and s != last:
                last = s
                gray_by_ev[ev] = float(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).mean())
                score += score_frame(f, t)
                n += 1
            wait(0.005)
        avg = score / max(n, 1)
        results.append((ev, avg))
        log(f"  exposure {ev} (driver: {readback}): score {avg:.2f} over {n} frames (max 3)")
    best = max(r[1] for r in results)
    good = [ev for ev, sc in results if sc >= best - 0.05]
    choice = (good[1] if len(good) > 2 else good[0]) if best > 0 else None
    if choice is None:
        cam.set_auto_exposure()
        log("Exposure search: border never found, back to automatic")
        return None
    log(f"Exposure search: chose {choice} (score {best:.2f})")
    apply_exposure_verified(cam, choice, gray_by_ev.get(choice), wait, log)
    return choice
