"""OpenCam Border Lightgun - Proof of Concept ottico.
Il monitor mostra un bordo bianco; la webcam lo inquadra; il programma trova il
quadrilatero, calcola l'omografia e disegna:
  - sul monitor: la griglia inclinata (lo schermo visto dalla webcam) e il mirino
    nel punto effettivamente mirato dal centro della webcam;
  - nella finestra diagnostica: immagine webcam con rilevamento e statistiche.
Uso: start.bat [--camera N] [--monitor N] [--backend dshow|msmf] [--list]"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # radice del progetto (src/ e' il codice)
sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")  # niente avvisi per indici webcam inesistenti
import cv2  # noqa: E402

from camera.capture import Camera, list_cameras  # noqa: E402
from core.session_log import setup_logging  # noqa: E402
import numpy as np  # noqa: E402
from overlay.monitor_manager import list_monitors, set_dpi_awareness  # noqa: E402
from overlay.target_window import TargetWindow  # noqa: E402
from overlay.zorder import GlobalHotkeys  # noqa: E402
from overlay.border_overlay import BorderOverlay  # noqa: E402
from output.windows_mouse import AbsoluteMouse  # noqa: E402
import ctypes  # noqa: E402
from ui import diagnostics_view as diag  # noqa: E402
from ui.guide import Guide  # noqa: E402


from core.config import load_config, save_local  # noqa: E402
from core.pipeline import AimPipeline  # noqa: E402
from core.exposure import exposure_sweep as run_exposure_sweep  # noqa: E402
from app.mame_launcher import launch_mame  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="OpenCam Border Lightgun - PoC griglia")
    ap.add_argument("--camera", type=int)
    ap.add_argument("--monitor", type=int)
    ap.add_argument("--backend", choices=["dshow", "msmf", "any"])
    ap.add_argument("--list", action="store_true", help="elenca monitor e webcam ed esce")
    ap.add_argument("--gioco", action="store_true",
                    help="modalita' gioco: bordo trasparente sopra le applicazioni, mouse assoluto, grilletto")
    ap.add_argument("--reshade", action="store_true",
                    help="il bordo lo disegna ReShade dentro il gioco (schermo intero esclusivo): niente bordo a finestra")
    ap.add_argument("--mame", action="store_true",
                    help="avvia MAME (config 'mame') con il bordo disegnato da MAME (artwork) e il mouse come pistola")
    ap.add_argument("--diag", action="store_true", help="in modalita' gioco mostra anche la finestra diagnostica")
    args = ap.parse_args()

    log = setup_logging(ROOT / "logs")
    log.info("Avvio, argomenti: %s | Python %s | OpenCV %s", vars(args), sys.version.split()[0], cv2.__version__)
    set_dpi_awareness()
    cfg = load_config()
    if args.camera is not None:
        cfg["camera"]["index"] = args.camera
    if args.monitor is not None:
        cfg["monitor"]["index"] = args.monitor
    if args.backend:
        cfg["camera"]["backend"] = args.backend

    monitors = list_monitors()
    if args.list:
        log.info("Monitor:")
        for m in monitors:
            log.info(f"  [{m['index']}] {m['name']} {m['w']}x{m['h']} @({m['x']},{m['y']})"
                  f"{'  PRINCIPALE' if m['primary'] else ''}")
        log.info("Webcam (backend %s):" % cfg["camera"]["backend"])
        for i, w, h in list_cameras(backend=cfg["camera"]["backend"]):
            log.info(f"  [{i}] {w}x{h}")
        return 0

    mi = cfg["monitor"]["index"]
    if mi is None or mi >= len(monitors):
        mi = next((m["index"] for m in monitors if m["primary"]), 0)
    mon = monitors[mi]
    others = [m for m in monitors if m["index"] != mi]
    if cfg["display"]["pip"] is None:
        cfg["display"]["pip"] = not others      # un solo monitor: diagnostica dentro il bersaglio

    c = cfg["camera"]
    cam = Camera(c["index"], c["width"], c["height"], c["fps"], c["fourcc"], c["backend"])
    if c.get("auto_mode") and not args.backend:
        log.info("Prova automatica dei formati della webcam:")
        real, mode = cam.probe(c["modes"], c["min_fps"], log.info)
        log.info("Scelta: %s (%.1f fps misurati)", mode, real)
    cam.open()
    if c["exposure"] is not None:
        cam.set_exposure(c["exposure"])
    log.info("Webcam: %s", cam.info())
    log.info("Monitor bersaglio: %s | monitor totali %d | riquadro diagnostica %s", mon, len(monitors), cfg["display"]["pip"])
    log.info("Config: %s", json.dumps(cfg))

    pipe = AimPipeline(cfg, mon)
    det_engine, tracker, sbar = pipe.det, pipe.tracker, pipe.sbar
    sbc = cfg.get("sensor_bar", {"enabled": False})
    border_before = cfg["border"]["enabled"]
    game = args.gioco or args.mame
    if args.mame:
        args.reshade = True                       # il bordo lo disegna MAME: niente bordo a finestra
        launch_mame(cfg, mon, log=log.info)
    show_diag = (not game) or args.diag
    if game:
        cfg["display"].update(guide=False, pip=False, grid=False)
        # negli emulatori il mirino e' il cursore del mouse: niente mirino nostro (attivabile in config)
        target = BorderOverlay(mon, crosshair=bool(cfg.get("game", {}).get("crosshair", False)),
                               draw_border=not args.reshade)
    else:
        target = TargetWindow(mon)
    target.open()
    if show_diag:
        cv2.namedWindow(diag.NAME, cv2.WINDOW_NORMAL)
        if others:
            o = others[0]
            cv2.moveWindow(diag.NAME, o["x"] + 20, o["y"] + 20)
        cv2.resizeWindow(diag.NAME, 960, 540)
        cv2.waitKey(1)
    log.info("Modalita' %s | focus tastiera sul bersaglio: %s", "GIOCO" if game else "test", target.take_focus())
    hotkeys = GlobalHotkeys({"esci": 0x51, "emergenza": 0x7B, "esposizione": 0x58, "focus": 0x46,
                             "mouse": 0x4D, "sensor": 0x56, "bordo": 0x42})
    mouse = AbsoluteMouse(mon) if game else None
    mouse_on = game
    trigger_vk = int(cfg.get("game", {}).get("trigger_vk", 0x20))     # predefinito: barra spaziatrice

    last_seq, det, st, frame = -1, None, None, None
    show_mask = False
    t_top = 0.0
    ring_streak, swept, mods_logged = 0, False, False
    guide = Guide(cfg["display"].get("guide", True))

    def exposure_sweep():
        if guide.name in ("inquadra", "esposizione"):
            guide.goto("esposizione")
        if st is not None:
            target.render(st, cfg, "", None,
                          guide.lines(det, st, cfg, cam) if guide.enabled else None)
            cv2.waitKey(1)
        _exposure_sweep()
        if guide.name == "esposizione":
            guide.goto("colori")

    def _exposure_sweep():
        run_exposure_sweep(cam, pipe.score_frame, c["sweep"], lambda sec: cv2.waitKey(max(1, int(sec * 1000))), log.info)
    proc_ms, valid, total = 0.0, 0, 0
    log_file, log_writer = None, None
    t_start = time.perf_counter()
    stat_ms, stat_n, stat_ok, stat_conf = [], 0, 0, 0.0
    t_stat = t_snap = t_start
    was_ok = None

    try:
        while True:
            seq, f, t_cap = cam.latest()
            if f is not None and seq != last_seq:
                last_seq, frame = seq, f
                t0 = time.perf_counter()
                det, st = pipe.process(frame, t_cap)
                pair = pipe.pair
                proc_ms = (time.perf_counter() - t0) * 1000.0
                total += 1
                valid += int(st.ok)
                stat_ms.append(proc_ms)
                stat_n += 1
                stat_ok += int(st.ok)
                stat_conf += st.confidence
                ring_streak = ring_streak + 1 if (det.ok and det.inner is not None) else 0
                if st.ok != was_ok:
                    log.info("Tracking %s (%s, soglia %.0f)", "AGGANCIATO" if st.ok else "PERSO", det.reason, det.threshold)
                    was_ok = st.ok
                if log_writer:
                    log_writer.writerow([f"{t_cap - t_start:.4f}", seq, f"{proc_ms:.2f}",
                                         f"{(time.perf_counter() - t_cap) * 1000:.2f}", int(st.ok),
                                         f"{st.confidence:.3f}",
                                         "" if not st.ok else f"{st.aim[0]:.1f}",
                                         "" if not st.ok else f"{st.aim[1]:.1f}", f"{cam.fps:.1f}"])

                aim_txt = "PERSO" if not st.ok else (
                    f"{st.aim[0]:.0f},{st.aim[1]:.0f}" + ("" if st.on_screen else " fuori schermo"))
                expo = "auto" if cam.auto_exposure else f"{cam.exposure:.0f}"
                lines = [
                    f"cam {frame.shape[1]}x{frame.shape[0]} {cam.fps:.0f} fps | elaborazione {proc_ms:.1f} ms",
                    f"tracking {aim_txt} | confidenza {st.confidence:.2f} | fonte {st.source} | {det.reason}",
                    ("sensor bar off" if not sbc.get("enabled") else
                     f"sensor bar: {sbar.last['blobs'] if sbar.last else 0} macchie (soglia {sbar.last['thr'] if sbar.last else '-'}) | "
                     f"coppia {'SI' if pair is not None else 'no'} | calibrata "
                     + ("no" if sbar.calib is None else f"{np.round(sbar.calib).astype(int).tolist()} ({sbar.calib_samples})")
                     + (" | SOLO SENSOR BAR" if pipe.sensor_only else "")),
                    ("angoli colorati off" if not cfg["corners"]["enabled"] else
                     f"angoli colorati {det.color_matches}/4 | rotazione {det.rotation * 90} gradi"),
                    f"soglia {det.threshold:.0f} ({'Otsu' if det_engine.use_otsu else 'fissa'}) | "
                    f"esposizione {expo} | filtro {'ON' if cfg['filter']['enabled'] else 'off'} | "
                    f"validi {100.0 * valid / max(total, 1):.0f}%" + (" | LOG" if log_writer else ""),
                ]
                dimg = diag.draw_diag(frame, det_engine.last_mask, det, st, mon["w"], mon["h"],
                                      cfg["display"]["grid_divisions"], lines, show_mask,
                                      cfg["display"]["help"], cfg["corners"]["names"])
                if pair is not None:
                    for lab, p_ in zip("LR", pair):
                        cv2.circle(dimg, tuple(np.round(p_).astype(int)), 12, (255, 0, 255), 2)
                        cv2.putText(dimg, "IR " + lab, tuple(np.round(p_).astype(int) + 14),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
                if show_diag:
                    cv2.imshow(diag.NAME, dimg)
                if mouse is not None and mouse_on and st.ok and st.on_screen:
                    mouse.move(float(st.aim[0]), float(st.aim[1]))
                status = f"{cam.fps:.0f} fps  {proc_ms:.1f} ms  mira: {aim_txt}   (h = aiuto, q = esci)"
                guide.update(det, ring_streak, cam.auto_exposure, cfg["corners"]["enabled"])
                timg = target.render(st, cfg, status, dimg if cfg["display"]["pip"] else None,
                                     guide.lines(det, st, cfg, cam) if guide.enabled else None)
                now = time.perf_counter()
                if now - t_stat >= 2.0 and stat_n:
                    ms = sorted(stat_ms)
                    log.info("STAT cam %.1f fps | elab media %.1f ms p95 %.1f ms | validi %d%% | conf %.2f | "
                             "IR %s coppia %s calib %s fonte %s | soglia %.0f %s | espos %s | bordo %dpx | colori %d/4 rot %d | angoli scartati %s | mira %s | %s | errori cam %d",
                             cam.fps, sum(ms) / len(ms), ms[int(0.95 * (len(ms) - 1))], 100 * stat_ok // stat_n,
                             stat_conf / stat_n, sbar.last["blobs"] if sbar.last else "-", pair is not None,
                             None if sbar.calib is None else np.round(sbar.calib).astype(int).tolist(), st.source,
                             det.threshold, "otsu" if det_engine.use_otsu else "fissa", expo,
                             cfg["border"]["thickness"], det.color_matches, det.rotation * 90, getattr(det, "outer_rejected", 0), aim_txt, det.reason, cam.errors)
                    stat_ms, stat_n, stat_ok, stat_conf, t_stat = [], 0, 0, 0.0, now
                if now - t_snap >= 5.0:
                    cv2.imwrite(str(ROOT / "logs" / "diag_latest.jpg"), dimg, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    cv2.imwrite(str(ROOT / "logs" / "frame_latest.png"), frame)   # grezzo, per test offline
                    if timg is not None:
                        cv2.imwrite(str(ROOT / "logs" / "target_latest.jpg"), timg, [cv2.IMWRITE_JPEG_QUALITY, 70])
                    t_snap = now

            now = time.perf_counter()
            if now - t_top >= 1.0:
                target.keep_on_top()
                t_top = now
            fired = hotkeys.poll()
            if hotkeys.mods_seen and not mods_logged:
                log.info("Scorciatoie globali: CTRL+ALT rilevati")
                mods_logged = True
            if (c.get("auto_sweep") and not swept and cam.auto_exposure and ring_streak >= 15):
                swept = True
                log.info("Anello stabile per 1 s con esposizione automatica: ricerca esposizione automatica...")
                exposure_sweep()
            if mouse is not None:
                if mouse_on:
                    mouse.left(bool(ctypes.windll.user32.GetAsyncKeyState(trigger_vk) & 0x8000))
                if ctypes.windll.user32.GetAsyncKeyState(0x13) & 0x8000:       # Pausa/Interr: emergenza
                    log.info("Uscita di emergenza (Pausa)")
                    break
            if "mouse" in fired and mouse is not None:
                mouse_on = not mouse_on
                mouse.release_all()
                log.info("Controllo mouse: %s", mouse_on)
            if "esci" in fired or "emergenza" in fired:
                log.info("Uscita con scorciatoia globale %s", fired)
                break
            if "esposizione" in fired:
                log.info("Ricerca automatica dell'esposizione (CTRL+ALT+X)...")
                exposure_sweep()
            if "focus" in fired:
                log.info("Focus sul bersaglio: %s", target.take_focus())
            if show_diag or not game:
                k = cv2.waitKey(1) & 0xFF
            else:
                target.pump()
                time.sleep(0.002)
                k = 255
            forced = "v" if "sensor" in fired else ("b" if "bordo" in fired else None)
            if k == 255 and forced:
                k = ord(forced)
            if k == 255:
                continue
            ch = chr(k)
            # CTRL+lettera arriva come codice di controllo: \x11 = CTRL+Q, \x18 = CTRL+X
            if k == 27 or ch in ("q", "\x11"):
                break
            elif ch == "b":
                cfg["border"]["enabled"] = not cfg["border"]["enabled"]
            elif ch == "]":
                cfg["border"]["thickness"] = min(cfg["border"]["thickness"] + 5, 200)
            elif ch == "[":
                cfg["border"]["thickness"] = max(cfg["border"]["thickness"] - 5, 2)
            elif ch == "g":
                cfg["display"]["grid"] = not cfg["display"]["grid"]
            elif ch == "p":
                cfg["display"]["pip"] = not cfg["display"]["pip"]
            elif ch == "m":
                show_mask = not show_mask
            elif ch == "h":
                cfg["display"]["help"] = not cfg["display"]["help"]
            elif ch == "o":
                det_engine.use_otsu = not det_engine.use_otsu
            elif ch in ",.":
                step = 10 if ch == "." else -10
                if det_engine.use_otsu:
                    det_engine.min_threshold = min(max(det_engine.min_threshold + step, 10), 250)
                else:
                    det_engine.fixed_threshold = min(max(det_engine.fixed_threshold + step, 10), 250)
            elif ch in "er":
                base = cam.exposure if cam.exposure is not None else -6
                cam.set_exposure(base + (-1 if ch == "e" else 1))
            elif ch == "a":
                cam.set_auto_exposure()
            elif ch == "s":
                cam.show_settings()
            elif ch in ("x", "\x18"):
                log.info("Ricerca automatica dell'esposizione...")
                exposure_sweep()
            elif ch == "t":
                target.topmost = not target.topmost
                target.keep_on_top()
            elif k == 13 or ch == "n":
                guide.next()
            elif ch == "i":
                guide.enabled = not guide.enabled
            elif ch == "c":
                cfg["corners"]["enabled"] = not cfg["corners"]["enabled"]
                det_engine.color_mask = cfg["corners"]["enabled"]
            elif ch == "v":
                pipe.sensor_only = not pipe.sensor_only
                if pipe.sensor_only:
                    border_before = cfg["border"]["enabled"]
                    cfg["border"]["enabled"] = False
                else:
                    cfg["border"]["enabled"] = border_before
                log.info("Solo sensor bar: %s (calibrata: %s)", pipe.sensor_only, sbar.calib is not None)
            elif ch == "f":
                cfg["filter"]["enabled"] = not cfg["filter"]["enabled"]
                tracker.filter.reset()
            elif ch == "l":
                if log_writer:
                    log_file.close()
                    log_file, log_writer = None, None
                else:
                    (ROOT / "logs").mkdir(exist_ok=True)
                    path = ROOT / "logs" / time.strftime("track_%Y%m%d_%H%M%S.csv")
                    log_file = open(path, "w", newline="", encoding="utf-8")
                    log_writer = csv.writer(log_file, delimiter=";")
                    log_writer.writerow(["t_s", "frame", "elaborazione_ms", "arrivo_a_fine_ms",
                                         "valido", "confidenza", "x", "y", "cam_fps"])
                    log.info("CSV fotogrammi: %s", path)
            elif ch == "w":
                save_local(cfg, cam, pipe, mi)
                guide.saved = True
                log.info("Configurazione salvata in config/local.json")
            log.info("Tasto %r -> bordo %s %dpx | griglia %s | pip %s | maschera %s | soglia %s min %d fissa %d | "
                     "espos %s | filtro %s | angoli %s", ch, cfg["border"]["enabled"], cfg["border"]["thickness"],
                     cfg["display"]["grid"], cfg["display"]["pip"], show_mask,
                     "otsu" if det_engine.use_otsu else "fissa", det_engine.min_threshold,
                     det_engine.fixed_threshold, "auto" if cam.auto_exposure else cam.exposure,
                     cfg["filter"]["enabled"], cfg["corners"]["enabled"])
    finally:
        log.info("Fine sessione: %d fotogrammi elaborati, validi %.0f%%", total, 100.0 * valid / max(total, 1))
        if log_file:
            log_file.close()
        if mouse is not None:
            mouse.release_all()
        cam.close()
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    sys.exit(main())
