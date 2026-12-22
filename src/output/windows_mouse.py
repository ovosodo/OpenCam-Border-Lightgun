"""Input Engine: mouse assoluto Windows con SendInput (MOUSEEVENTF_ABSOLUTE | VIRTUALDESK).
Coordinate del monitor bersaglio -> desktop virtuale normalizzato 0..65535 (gestisce più
monitor e coordinate negative). Alcuni giochi ignorano gli eventi mouse sintetici."""
import ctypes
import os

MOUSEEVENTF_MOVE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0001, 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010
MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP = 0x0020, 0x0040
OTHERS = {"right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP), "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP)}
MOUSEEVENTF_ABSOLUTE, MOUSEEVENTF_VIRTUALDESK = 0x8000, 0x4000


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_size_t)]


class _INPUT(ctypes.Structure):
    # nell'unione di INPUT la MOUSEINPUT è la struttura più grande: basta lei
    _fields_ = [("type", ctypes.c_ulong), ("mi", _MOUSEINPUT)]


class AbsoluteMouse:
    def __init__(self, monitor):
        self.mon = monitor
        self.enabled = os.name == "nt"
        self.left_down = False
        self.held = set()                     # pulsanti destro e centrale tenuti premuti
        if os.name == "nt":
            gm = ctypes.windll.user32.GetSystemMetrics
            self.vx, self.vy, self.vw, self.vh = gm(76), gm(77), gm(78), gm(79)

    def _send(self, flags, dx=0, dy=0):
        if os.name != "nt":
            return
        inp = _INPUT(0, _MOUSEINPUT(dx, dy, 0, flags, 0, 0))
        ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))

    def move(self, x, y):
        """x, y in pixel del monitor bersaglio."""
        if not self.enabled:
            return
        gx, gy = self.mon["x"] + x, self.mon["y"] + y
        nx = int(round((gx - self.vx) * 65535.0 / max(self.vw - 1, 1)))
        ny = int(round((gy - self.vy) * 65535.0 / max(self.vh - 1, 1)))
        self._send(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK, nx, ny)

    def left(self, down):
        if down != self.left_down:
            self.left_down = down
            self._send(MOUSEEVENTF_LEFTDOWN if down else MOUSEEVENTF_LEFTUP)

    def hold(self, names):
        """Tiene premuti solo i pulsanti indicati ("right", "middle"): preme i nuovi e rilascia gli altri."""
        for name in self.held ^ names:
            self._send(OTHERS[name][0 if name in names else 1])
        self.held = set(names)

    def release_all(self):
        self.hold(set())
        self.left(False)
