"""Motore dell'applicazione: tracking in un thread; mouse assoluto e grilletto attivi quando i tre semafori
(webcam, sensor bar, monitor: core/lights.py) sono verdi, in qualsiasi programma. Comandi dalla finestra/tray tramite coda, stato e anteprima per la GUI."""
import ctypes
import os
import queue
import threading
import time

import cv2
import numpy as np

from app.focus import foreground_process
from app import emulators
from app.game_keys import ACTION_VK, EDGE_RELOAD, EdgeReload
from app.gun_buttons import GunButtons
from app.mame_launcher import launch_mame
from camera.capture import Camera
from core.config import ROOT, save_local, save_local_keys
from core.exposure import exposure_sweep
from core.lights import Lights
from core.pipeline import AimPipeline
from output.mouse_hook import MouseHook
from output.windows_keys import Keys
from output.windows_mouse import AbsoluteMouse
from overlay.monitor_manager import list_monitors, set_dpi_awareness

VK_PAUSE, VK_ESCAPE, VK_LBUTTON = 0x13, 0x1B, 0x01
CLOSE_WAIT_S = 4.0                        # l'emulatore non si chiude da solo entro questo tempo: viene terminato
PREVIEW_W = 400                           # larghezza dell'anteprima webcam nella finestra
RESUME_HOLD_S = 1.5                       # in pausa: secondi di grilletto premuto per riprendere


def _no_camera_image():
    """Riquadro mostrato al posto dell'anteprima quando la webcam è scollegata."""
    img = np.full((PREVIEW_W * 9 // 16, PREVIEW_W, 3), 45, np.uint8)
    cv2.putText(img, "webcam non collegata", (55, PREVIEW_W * 9 // 32 + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (210, 210, 210), 1, cv2.LINE_AA)
    return img


class Engine(threading.Thread):
    def __init__(self, cfg, log):
        super().__init__(daemon=True)
        self.gun, self.hook, self.keys = GunButtons(), MouseHook(), Keys()      # mouse montato nella pistola
        self.aimer = None                     # come portare la mira nel gioco di un altro emulatore
        self.closing = None                   # emulatore in chiusura con Esc: (processo, istante)
        self.game = None                      # ultimo gioco avviato: (rom, processo, istante)
        self.cfg, self.log = cfg, log
        self.cmds = queue.Queue()
        self.lock = threading.Lock()
        self.state = {"status": "avvio", "ok": False, "source": "", "fps": 0.0, "proc_ms": 0.0,
                      "pair": False, "calib": False, "focus_app": "", "active": False, "reason": "",
                      "exposure": "", "valid_pct": 0, "sensor_only": False, "no_sensor": not cfg.get("sensor_bar", {}).get("enabled", False), "paused": False,
                      "busy": "", "lights": {}, "control": False, "show_border": False, "help": ()}
        self.preview = None
        self.no_camera = _no_camera_image()
        self.paused = False
        self.lights = Lights(cfg.get("sensor_bar", {}).get("enabled", False))
        self.running = True

    # ---------- interfaccia per la GUI
    def send(self, cmd, arg=None):
        self.cmds.put((cmd, arg))

    def snapshot(self):
        with self.lock:
            return dict(self.state), self.preview

    def _set(self, **kw):
        with self.lock:
            self.state.update(kw)

    # ---------- thread
    def run(self):
        try:
            self._run()
        except Exception:
            self.log.exception("Errore nel motore")
            self._set(status="errore", busy="errore: vedi logs/latest.log")

    def _setup(self):
        cfg = self.cfg
        set_dpi_awareness()
        mons = list_monitors()
        mi = cfg["monitor"]["index"]
        if mi is None or mi >= len(mons):
            mi = next((m["index"] for m in mons if m["primary"]), 0)
        self.mon, self.mi = mons[mi], mi
        c = cfg["camera"]
        self.cam = cam = Camera(c["index"], c["width"], c["height"], c["fps"], c["fourcc"], c["backend"])
        self.pipe = AimPipeline(cfg, self.mon)
        self.mouse = AbsoluteMouse(self.mon)
        if not self._open_camera(cam, c):
            return False
        if c["exposure"] is not None:
            cam.set_exposure(c["exposure"])
        self.log.info("Webcam: %s | monitor: %s", cam.info(), self.mon)
        self._set(status="avvio", busy="")
        return True

    def _open_camera(self, cam, c):
        """Apre la webcam, riprovando finché non è collegata. False se nel frattempo si chiude l'app."""
        warned = False
        while self.running:
            try:
                if c.get("auto_mode"):
                    self._set(busy="prova formati webcam...")
                    real, mode = cam.probe(c["modes"], c["min_fps"], (lambda _t: None) if warned else self.log.info)
                    self.log.info("Scelta webcam: %s (%.1f fps)", mode, real)
                cam.open()
                return True
            except RuntimeError as e:
                if not warned:
                    self.log.warning("%s Riprovo finche' non e' collegata.", e)
                    warned = True
                with self.lock:
                    self.preview = self.no_camera
                    self.state.update(status="webcam", busy="", lights=self._lights_state(), reason="webcam non collegata")
            t_end = time.perf_counter() + 2.0
            while self.running and time.perf_counter() < t_end:
                self._run_commands(camera_ready=False)
                time.sleep(0.05)
        return False

    def _sweep(self):
        self._set(busy="ricerca esposizione: tieni ferma la webcam sul monitor (~15 s)")
        self.mouse.release_all()
        border = not self._own_border(foreground_process())
        self._set(show_border=border)                              # serve il bordo da cercare
        if border:
            time.sleep(0.8)
        exposure_sweep(self.cam, self.pipe.score_frame, self.cfg["camera"]["sweep"], time.sleep, self.log.info)
        self._set(busy="")

    def _run_commands(self, camera_ready):
        try:
            while True:
                cmd, arg = self.cmds.get_nowait()
                if cmd in ("sweep", "save") and not camera_ready:
                    self.log.info("Comando ignorato: webcam non collegata")
                else:
                    self._handle(cmd, arg)
        except queue.Empty:
            pass

    def _handle(self, cmd, arg):
        if cmd == "sweep":
            self._sweep()
        elif cmd == "save":
            save_local(self.cfg, self.cam, self.pipe, self.mi)
            self.log.info("Impostazioni salvate")
            self._set(busy="impostazioni salvate")
            self.busy_until = time.perf_counter() + 3.0         # il messaggio sparisce dopo 3 s
        elif cmd == "sensor_only":
            self.pipe.sensor_only = bool(arg)
            if arg and not self.lights.use_sensor:              # le due modalità si escludono
                self._use_sensor(True)
        elif cmd == "no_sensor":
            self._use_sensor(not arg)
        elif cmd == "pause":
            self.paused = bool(arg)
        elif cmd == "launch":
            proc = emulators.launch(self.cfg, arg, self.log.info) if emulators.split(arg)[0] else \
                launch_mame(self.cfg, self.mon, arg, self.log.info)
            self.game = (arg, proc, time.perf_counter()) if proc else None
        elif cmd == "quit":
            self.running = False

    def _use_sensor(self, on):
        """Con o senza sensor bar; la scelta resta per i prossimi avvii."""
        self.cfg["sensor_bar"]["enabled"] = self.lights.use_sensor = on
        if not on:
            self.pipe.sensor_only = False
        self._set(no_sensor=not on, sensor_only=self.pipe.sensor_only)
        save_local_keys({"sensor_bar": {"enabled": on}})
        self.log.info("Sensor bar: %s", "in uso" if on else "non usata, basta il bordo bianco")

    def _own_border(self, process):
        """True se il programma in primo piano disegna gia' da se' il bordo (MAME avviato dall'app)."""
        names = self.cfg.get("app", {}).get("focus_processes", ["mame.exe"])
        return process in [n.lower() for n in names]

    def _emulator_front(self, fg):
        """Gioco in primo piano, se è di un emulatore avviato da qui e diverso da MAME; altrimenti None."""
        game = self.game
        if game is None or emulators.split(game[0])[0] is None or game[1].poll() is not None:
            return None
        return game if fg == os.path.basename(game[1].args[0]).lower() else None

    def _gun_buttons(self, now, emu, fg):
        """Pulsanti destro e centrale del mouse nella pistola: solo con un gioco avviato da qui in primo piano."""
        mame = emu is None and self._own_border(fg)
        if self.paused or not (emu or mame):
            if self.hook.active:
                self.hook.stop()
                self.gun.reset()
            self.keys.hold(set())
            return
        if not self.hook.active:
            self.hook.start()
            self.hook.ready.wait(0.5)
            if self.hook.error:
                self.log.warning(self.hook.error)
        self.hook.block_moves = self.lights.control
        keys = self.gun.step(now, "right" in self.hook.down, "middle" in self.hook.down, coin=mame)
        if emu and ACTION_VK in keys:
            aim = self.state.get("aim")
            keys = keys - {ACTION_VK} | {emulators.action_key(emu[0], aim[0] / self.mon["w"] if aim else None)}
        self.keys.hold(keys)

    def _close_on_esc(self, emu, esc, now):
        """Esc nel gioco di un altro emulatore lo chiude (MAME lo fa da sé); se non si chiude, lo termina."""
        if emu and esc and self.closing is None:
            self.closing = (emu[1], now)
            self.log.info("Esc: chiudo %s", emu[0])
            emulators.close(emu[1])
        if self.closing and (self.closing[0].poll() is not None or now - self.closing[1] > CLOSE_WAIT_S):
            if self.closing[0].poll() is None:
                self.closing[0].terminate()
            self.closing = None

    def _move(self, emu, x, y):
        """Porta il mouse (o il puntatore del gioco) nel punto mirato."""
        if emu is None:
            self.mouse.move(x, y)
            return
        if self.aimer is None or self.aimer.pid != emu[1].pid:
            if self.aimer:
                self.aimer.close()
            self.aimer = emulators.Aimer(emu[0], emu[1], self.mon, self.log.info)
        self.aimer.move(x, y, self.mouse)

    def _border_wanted(self, fg, now):
        return (not self.paused and self.cfg["border"]["enabled"] and not self._own_border(fg) and
                (self.lights.border_needed(now) or self._emulator_front(fg) is not None))

    def _lights_state(self):
        li = self.lights
        return {"webcam": li.webcam, "sensor": li.sensor, "monitor": li.monitor}

    def _run(self):
        if not self._setup():
            return
        cam, pipe, mouse, mon = self.cam, self.pipe, self.mouse, self.mon
        trigger_vk = int(self.cfg.get("game", {}).get("trigger_vk", 0x20))
        gk = ctypes.windll.user32.GetAsyncKeyState if os.name == "nt" else (lambda v: 0)
        last_seq, t_stat, t_prev, t_focus = -1, time.perf_counter(), 0.0, 0.0
        n_ok = n_tot = 0
        ring_streak, swept, was_active, pause_down, reloading = 0, False, False, False, False
        reload_shot = EdgeReload(mon)
        held_since, need_release = 0.0, False                      # ripresa dalla pausa con il grilletto
        fg = ""
        while self.running:
            self._run_commands(camera_ready=not cam.lost)
            now = time.perf_counter()
            if getattr(self, "busy_until", 0) and now > self.busy_until:
                self.busy_until = 0
                self._set(busy="")
            if now - t_focus > 0.2:
                fg, t_focus = foreground_process(), now
            pd = bool(gk(VK_PAUSE) & 0x8000)                       # Pausa: pausa/ripresa immediata
            if pd and not pause_down:
                self.paused = not self.paused
                self.log.info("Pausa (tasto): %s", self.paused)
            pause_down = pd
            trigger = bool(gk(trigger_vk) & 0x8000)
            held = trigger or bool(gk(VK_LBUTTON) & 0x8000)        # anche il sinistro del mouse nella pistola
            if self.paused and held and self.lights.control:    # in pausa, puntando lo schermo: grilletto a lungo = riprendi
                held_since = held_since or now
                if now - held_since > RESUME_HOLD_S:
                    self.paused, need_release = False, True        # il colpo usato per riprendere non deve sparare
                    self.log.info("Ripresa con il grilletto")
            else:
                held_since = 0.0
            need_release = need_release and trigger
            fire = trigger and not need_release
            active = self.lights.control and not self.paused
            if was_active and not active:
                mouse.release_all()
            was_active = active
            emu = self._emulator_front(fg)
            self._gun_buttons(now, emu, fg)
            self._close_on_esc(emu, bool(gk(VK_ESCAPE) & 0x8000), now)
            if cam.lost:                                           # webcam scollegata: niente mira, mouse libero
                mouse.release_all()
                was_active = False
                self.lights.webcam_lost()
                with self.lock:
                    self.preview = self.no_camera
                    self.state.update(status="webcam", ok=False, fps=0.0, valid_pct=0, pair=False, control=False,
                                      lights=self._lights_state(), show_border=False,
                                      focus_app=fg, paused=self.paused, reason="webcam non collegata")
                time.sleep(0.05)
                continue
            game = self.game
            if emu and not self.paused:
                mouse.hold({b for vk, b in emulators.buttons(emu[0]).items() if gk(vk) & 0x8000})
            elif mouse.held:
                mouse.hold(set())
            shot = reload_shot.step(now, bool(gk(ACTION_VK) & 0x8000), not self.paused and game is not None and
                                    game[0] in EDGE_RELOAD and self._own_border(fg))
            if shot:                                               # ricarica: vale anche se non si punta lo schermo
                mouse.move(*shot[0])
                mouse.left(shot[1])
            elif reloading:
                mouse.left(False)
            reloading = shot is not None
            seq, f, t = cam.latest()
            if f is None or seq == last_seq:
                if active and not shot:
                    mouse.left(fire)
                time.sleep(0.002)
                continue
            last_seq = seq
            t0 = time.perf_counter()
            det, st = pipe.process(f, t)
            proc = (time.perf_counter() - t0) * 1000
            n_tot += 1
            n_ok += int(st.ok)
            ring_streak = ring_streak + 1 if (det.ok and det.inner is not None) else 0
            if self.cfg["camera"].get("auto_sweep") and not swept and cam.auto_exposure and ring_streak >= 15:
                swept = True
                self._sweep()
            if self.lights.update(now, int(f[::8, ::8].max()) >= 60, pipe.pair is not None, pipe.monitor_ok, det.ok, st.ok):
                self.log.info("Semafori verdi: la pistola comanda il mouse" if self.lights.control else
                              "Schermo non piu' visto: mouse libero")
            active = self.lights.control and not self.paused
            if was_active and not active and not shot:
                mouse.release_all()
            was_active = active
            if active and not shot:
                if st.ok and st.on_screen:
                    self._move(emu, float(st.aim[0]), float(st.aim[1]))
                mouse.left(fire)
            status = ("pausa" if self.paused else "inattivo" if not active else
                      "bordo" if (st.ok and st.source == "bordo") else
                      "sensor bar" if st.ok else "perso")
            self._set(status=status, ok=st.ok, source=st.source if st.ok else "", fps=cam.fps, proc_ms=proc,
                      pair=pipe.pair is not None, calib=pipe.sbar.calib is not None, focus_app=fg, control=active,
                      lights=self._lights_state(), show_border=self._border_wanted(fg, now),
                      help=emulators.help_lines(emu[0]) if emu else (),
                      reason=det.reason, exposure="auto" if cam.auto_exposure else f"{cam.exposure:.0f}",
                      sensor_only=pipe.sensor_only, no_sensor=not self.lights.use_sensor, paused=self.paused,
                      aim=None if not st.ok else (int(st.aim[0]), int(st.aim[1])))
            if now - t_prev > 0.1:                                 # anteprima ~10 al secondo
                t_prev = now
                self._make_preview(f, det, pipe.pair)
            if now - t_stat >= 2.0:
                self._set(valid_pct=int(100 * n_ok / max(n_tot, 1)))
                self.log.info("STAT %.1f fps | elab %.1f ms | validi %d%% | stato %s | semafori %s | fonte %s | IR %s | focus %s | %s",
                              cam.fps, proc, 100 * n_ok / max(n_tot, 1), status,
                              "/".join(self._lights_state().values()), st.source, pipe.pair is not None,
                              fg, det.reason)
                n_ok = n_tot = 0
                t_stat = now
                cv2.imwrite(str(ROOT / "logs" / "frame_latest.png"), f)
        self.hook.stop()
        self.keys.hold(set())
        mouse.release_all()
        cam.close()

    def _make_preview(self, frame, det, pair):
        h, w = frame.shape[:2]
        s = PREVIEW_W / w
        img = cv2.resize(frame, (PREVIEW_W, int(h * s)))
        if det.ok:
            cv2.polylines(img, [np.round(det.outer * s).astype(np.int32)], True, (0, 255, 0), 2)
            if det.inner is not None:
                cv2.polylines(img, [np.round(det.inner * s).astype(np.int32)], True, (255, 255, 0), 1)
        if pair is not None:
            for p in pair:
                cv2.circle(img, tuple(np.round(p * s).astype(int)), 7, (255, 0, 255), 2)
        cv2.drawMarker(img, (PREVIEW_W // 2, int(h * s) // 2), (0, 0, 255), cv2.MARKER_CROSS, 16, 2)
        with self.lock:
            self.preview = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
