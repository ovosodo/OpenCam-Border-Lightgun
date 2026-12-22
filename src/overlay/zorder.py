"""Mantiene una finestra in primo piano (HWND_TOPMOST) senza rubare il focus.
Versione minima per il PoC; il gestore completo dello Z-order è previsto in Fase 1."""
import ctypes
import os

HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010


def set_topmost(window_title, on=True):
    """Restituisce True se la finestra è stata trovata."""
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
    """Dà il focus della tastiera alla finestra (all'avvio)."""
    if os.name != "nt":
        return False
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, window_title)
    if hwnd:
        user32.ShowWindow(hwnd, 5)          # SW_SHOW
        user32.SetForegroundWindow(hwnd)
    return bool(hwnd)


class GlobalHotkeys:
    """Scorciatoie CTRL+ALT+tasto lette con GetAsyncKeyState: funzionano anche se le
    finestre del programma non hanno il focus. Ogni pressione viene segnalata una volta."""
    def __init__(self, keys):
        self.keys = keys                     # {"nome": virtual-key code}
        self._down = {k: False for k in keys}
        self.mods_seen = False           # diagnostica: CTRL+ALT mai visti premuti?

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
