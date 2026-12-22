"""Monitors: per-monitor DPI and monitor list (physical coordinates, also negative)."""
import ctypes
import os


def set_dpi_awareness():
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def list_monitors():
    if os.name != "nt":
        return [{"index": 0, "x": 0, "y": 0, "w": 1920, "h": 1080, "primary": True, "name": "fake"}]
    from ctypes import wintypes

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD),
                    ("szDevice", wintypes.WCHAR * 32)]

    user32 = ctypes.windll.user32
    proc_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC,
                                ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    mons = []

    def cb(hmon, hdc, lprect, lparam):
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcMonitor
            mons.append({"x": r.left, "y": r.top, "w": r.right - r.left, "h": r.bottom - r.top,
                         "primary": bool(mi.dwFlags & 1), "name": mi.szDevice})
        return True

    user32.EnumDisplayMonitors(None, None, proc_t(cb), 0)
    for i, m in enumerate(mons):
        m["index"] = i
    return mons
