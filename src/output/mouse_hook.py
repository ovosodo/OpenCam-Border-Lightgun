"""Legge i pulsanti destro e centrale dei mouse fisici e, finché è attivo, non li fa arrivare al gioco. Può fermare anche i movimenti
fisici: il sensore di un mouse montato nella pistola farebbe tremare la mira. Gli eventi simulati dall'app passano sempre.
Il controllo è attivo solo tra start() e stop(), in un thread suo, per non toccare il mouse nell'uso normale."""
import ctypes
import os
import threading
from ctypes import wintypes

WH_MOUSE_LL, WM_QUIT, INJECTED = 14, 0x0012, 0x01
WM_MOUSEMOVE = 0x0200
BUTTONS = {0x0204: ("right", True), 0x0205: ("right", False), 0x0207: ("middle", True), 0x0208: ("middle", False)}
TEST_MARK = 0x0C4D                    # eventi simulati con questo segno valgono come fisici (solo per le prove)


class _MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("pt", wintypes.POINT), ("mouseData", wintypes.DWORD), ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class MouseHook:
    def __init__(self):
        self.down, self.block_moves, self.error = set(), False, ""
        self.thread, self.tid, self.ready = None, 0, threading.Event()

    @property
    def active(self):
        return self.thread is not None

    def start(self):
        if os.name != "nt" or self.thread:
            return
        self.down.clear()
        self.ready.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        if not self.thread:
            return
        self.ready.wait(1.0)
        ctypes.windll.user32.PostThreadMessageW(self.tid, WM_QUIT, 0, 0)
        self.thread.join(1.0)
        self.thread = None
        self.down.clear()

    def _run(self):
        u = ctypes.WinDLL("user32", use_last_error=True)
        proc_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        u.CallNextHookEx.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        u.CallNextHookEx.restype = ctypes.c_ssize_t
        u.SetWindowsHookExW.argtypes = [ctypes.c_int, proc_type, wintypes.HANDLE, wintypes.DWORD]
        u.SetWindowsHookExW.restype = wintypes.HANDLE
        u.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]

        @proc_type
        def callback(code, msg, lparam):
            if code == 0 and (msg in BUTTONS or msg == WM_MOUSEMOVE and self.block_moves):
                e = ctypes.cast(lparam, ctypes.POINTER(_MSLLHOOKSTRUCT)).contents
                if not e.flags & INJECTED or e.dwExtraInfo == TEST_MARK:
                    if msg == WM_MOUSEMOVE:
                        return 1
                    name, pressed = BUTTONS[msg]
                    if pressed:
                        self.down.add(name)
                        return 1
                    if name in self.down:                  # un rilascio premuto prima dell'avvio deve arrivare a Windows
                        self.down.discard(name)
                        return 1
            return u.CallNextHookEx(None, code, msg, lparam)

        msg = wintypes.MSG()
        u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)       # crea la coda dei messaggi del thread
        self.tid = ctypes.windll.kernel32.GetCurrentThreadId()
        hook = u.SetWindowsHookExW(WH_MOUSE_LL, callback, None, 0)
        self.error = "" if hook else f"pulsanti del mouse non leggibili (errore {ctypes.get_last_error()})"
        self.ready.set()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass
        if hook:
            u.UnhookWindowsHookEx(hook)
