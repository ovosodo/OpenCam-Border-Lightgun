"""Keeps a window on top (HWND_TOPMOST) without stealing the focus.
Minimal version for the test tool and the overlay."""
import ctypes
import os

HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010


def set_topmost(window_title, on=True):
    """Returns True if the window was found."""
    if os.name != "nt":
        return False
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, window_title)
    if not hwnd:
        return False
    user32.SetWindowPos(hwnd, HWND_TOPMOST if on else HWND_NOTOPMOST, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    return True


def focus(window_title):
    """Gives the keyboard focus to the window (at start-up)."""
    if os.name != "nt":
        return False
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, window_title)
    if hwnd:
        user32.ShowWindow(hwnd, 5)          # SW_SHOW
        user32.SetForegroundWindow(hwnd)
    return bool(hwnd)


class GlobalHotkeys:
    """CTRL+ALT+key shortcuts read with GetAsyncKeyState: they work even when the
    program windows do not have the focus. Each press is reported once."""
    def __init__(self, keys):
        self.keys = keys                     # {"name": virtual-key code}
        self._down = {k: False for k in keys}
        self.mods_seen = False           # diagnostics: CTRL+ALT ever seen pressed?

    def poll(self):
        if os.name != "nt":
            return []
        gk = ctypes.windll.user32.GetAsyncKeyState
        mods = bool((gk(0x11) & 0x8000) and (gk(0x12) & 0x8000))     # CTRL + ALT
        self.mods_seen = self.mods_seen or mods
        fired = []
        for name, vk in self.keys.items():
            down = bool(mods and (gk(vk) & 0x8000))
            if down and not self._down[name]:
                fired.append(name)
            self._down[name] = down
        return fired
