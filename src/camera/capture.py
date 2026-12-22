"""Camera Engine: acquisizione in un thread separato, si tiene solo l'ultimo
fotogramma (niente coda = meno latenza). Se la webcam si scollega viene riaperta da sola quando torna."""
import logging
import os
import threading
import time

import cv2

BACKENDS = {"dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF, "any": cv2.CAP_ANY}
# Webcam scollegata: DirectShow non dà errore, ma restituisce immagini vecchie o nere dopo circa 1 s di attesa
SLOW_READ_S, MAX_BAD_READS, MAX_ERROR_S, RETRY_S = 0.8, 3, 2.0, 2.0


def _api(backend):
    return BACKENDS.get(backend, cv2.CAP_ANY) if os.name == "nt" else cv2.CAP_ANY


class Camera:
    def __init__(self, index=0, width=1280, height=720, fps=60, fourcc="MJPG", backend="dshow"):
        self.index, self.width, self.height, self.fps_req = index, width, height, fps
        self.fourcc, self.backend = fourcc, backend
        self.cap = None
        self.fps = 0.0
        self.errors = 0
        self.lost = False                        # True finché la webcam è scollegata
        self.exposure = None
        self.auto_exposure = True
        self._lock = threading.Lock()
        self._frame, self._seq, self._t = None, 0, 0.0
        self._running = False
        self._thread = None

    @staticmethod
    def _configure(index, backend, fourcc, width, height, fps):
        cap = cv2.VideoCapture(index, _api(backend))
        if not cap.isOpened():
            return None
        if fourcc:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fourcc))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_FPS, fps)
        if fourcc:   # con DirectShow a volte va ripetuto dopo la risoluzione
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fourcc))
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    @staticmethod
    def _measure_fps(cap, frames=20, warmup=5):
        for _ in range(warmup):
            cap.read()
        t0, n = time.perf_counter(), 0
        while n < frames and time.perf_counter() - t0 < 2.0:
            ok, _ = cap.read()
            n += int(ok)
        dt = time.perf_counter() - t0
        return n / dt if dt > 0 else 0.0

    def probe(self, modes, min_fps=25, log=print):
        """Prova le modalità [backend, fourcc, w, h, fps] in ordine di preferenza e tiene
        la prima che raggiunge min_fps, altrimenti la più veloce. Misura gli FPS reali."""
        best = None
        for backend, fourcc, w, h, fps in modes:
            cap = self._configure(self.index, backend, fourcc, w, h, fps)
            if cap is None:
                log(f"  prova {backend} {fourcc} {w}x{h}@{fps}: non si apre")
                continue
            real = self._measure_fps(cap)
            fcc = int(cap.get(cv2.CAP_PROP_FOURCC))
            got = "".join(chr((fcc >> 8 * i) & 0xFF) for i in range(4)).strip("\x00")
            gw, gh = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            got = "".join(ch for ch in got if ch.isprintable())
            log(f"  prova {backend} {fourcc} {w}x{h}@{fps}: ottenuto {got or '?'} {gw}x{gh}, {real:.1f} fps reali")
            if real >= min_fps:
                best = (real, (backend, fourcc, w, h, fps))
                self._probe_cap = cap            # resta aperta: MSMF può impiegare decine di secondi ad aprirsi
                break
            cap.release()
            if best is None or real > best[0] + 2:
                best = (real, (backend, fourcc, w, h, fps))
        if best is None:
            raise RuntimeError(f"Webcam {self.index} non disponibile con nessuna modalità")
        self.backend, self.fourcc, self.width, self.height, self.fps_req = best[1]
        return best

    def open(self):
        cap = getattr(self, "_probe_cap", None) or \
            self._configure(self.index, self.backend, self.fourcc, self.width, self.height, self.fps_req)
        self._probe_cap = None
        if cap is None:
            raise RuntimeError(f"Webcam {self.index} non disponibile (backend {self.backend}). "
                               "Prova start.bat --list oppure --backend msmf")
        self.cap = cap
        self.exposure = cap.get(cv2.CAP_PROP_EXPOSURE)
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def info(self):
        c = self.cap
        fcc = int(c.get(cv2.CAP_PROP_FOURCC))
        fcc_s = "".join(ch for ch in (chr((fcc >> 8 * i) & 0xFF) for i in range(4)) if ch.isprintable())
        return {"width": int(c.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(c.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "fps_dichiarati": c.get(cv2.CAP_PROP_FPS), "fourcc": fcc_s,
                "backend": self.backend, "esposizione": self.exposure}

    def _loop(self):
        n, t0 = 0, time.perf_counter()
        slow, t_good = 0, t0
        while self._running:
            t_read = time.perf_counter()
            ok, frame = self.cap.read()
            t = time.perf_counter()
            ok = ok and frame is not None
            slow = slow + 1 if t - t_read > SLOW_READ_S else 0
            if slow >= MAX_BAD_READS or (not ok and t - t_good > MAX_ERROR_S):
                self._reconnect()
                n, slow, t0 = 0, 0, time.perf_counter()
                t_good = t0
                continue
            if not ok:
                self.errors += 1
                time.sleep(0.01)
                continue
            t_good = t
            with self._lock:
                self._frame, self._seq, self._t = frame, self._seq + 1, t
            n += 1
            if t - t0 >= 1.0:
                self.fps, n, t0 = n / (t - t0), 0, t

    def _reconnect(self):
        """Chiude la webcam e riprova ad aprirla finché non torna, con lo stesso formato e la stessa esposizione."""
        log = logging.getLogger("opencam")
        log.warning("Webcam scollegata o bloccata: attendo che torni")
        self.lost, self.fps = True, 0.0
        self.cap.release()
        while self._running:
            cap = self._configure(self.index, self.backend, self.fourcc, self.width, self.height, self.fps_req)
            if cap is not None:
                if self._is_alive(cap):
                    self.cap = cap
                    if not self.auto_exposure:
                        self.set_exposure(self.exposure)
                    self.lost = False
                    log.info("Webcam ricollegata: %s", self.info())
                    return
                cap.release()
            t_end = time.perf_counter() + RETRY_S
            while self._running and time.perf_counter() < t_end:
                time.sleep(0.05)

    @staticmethod
    def _is_alive(cap, tries=8):
        """True se arrivano due immagini di fila senza attese (la prima può essere lenta)."""
        good = 0
        for _ in range(tries):
            t = time.perf_counter()
            ok, frame = cap.read()
            good = good + 1 if ok and frame is not None and time.perf_counter() - t < SLOW_READ_S else 0
            if good == 2:
                return True
        return False

    def latest(self):
        """(numero fotogramma, immagine, istante di arrivo perf_counter)."""
        with self._lock:
            return self._seq, self._frame, self._t

    def set_exposure(self, value):
        # DirectShow: valore ~ log2(secondi), tipicamente da -13 a 0. Dipende dal driver.
        self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
        self.cap.set(cv2.CAP_PROP_EXPOSURE, float(value))
        self.exposure, self.auto_exposure = float(value), False
        return self.cap.get(cv2.CAP_PROP_EXPOSURE)          # valore riletto dal driver

    def set_auto_exposure(self):
        self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.75)
        self.auto_exposure = True

    def show_settings(self):
        """Apre la finestra delle impostazioni del driver (solo DirectShow)."""
        self.cap.set(cv2.CAP_PROP_SETTINGS, 1)

    def close(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.5)
        if self.cap:
            self.cap.release()


def list_cameras(max_index=6, backend="dshow"):
    found = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i, _api(backend))
        if cap.isOpened():
            ok, f = cap.read()
            if ok and f is not None:
                found.append((i, f.shape[1], f.shape[0]))
        cap.release()
    return found
