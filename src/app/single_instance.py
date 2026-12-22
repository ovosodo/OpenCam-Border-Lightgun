"""One copy of the app at a time: a second start shows the window of the running one and exits.
Uses a named Windows event: whoever creates it first is the running app, the others signal it."""
import ctypes
import os

ERROR_ALREADY_EXISTS = 183
EVENT_NAME = "Local\\OpenCamLightgun_show_window"


class SingleInstance:
    def __init__(self, name=EVENT_NAME):
        self.handle, self.is_first = None, True
        if os.name != "nt":
            return
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.CreateEventW.restype = ctypes.c_void_p
        self.k32.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p]
        self.k32.SetEvent.argtypes = [ctypes.c_void_p]
        self.k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        ctypes.set_last_error(0)
        self.handle = self.k32.CreateEventW(None, False, False, name)        # resets itself after every read
        self.is_first = ctypes.get_last_error() != ERROR_ALREADY_EXISTS

    def show_existing(self):
        """Asks the running app to show its window (even if it is in the tray)."""
        ctypes.windll.user32.AllowSetForegroundWindow(ctypes.c_uint32(0xFFFFFFFF))
        self.k32.SetEvent(self.handle)

    def show_requested(self):
        """True if another start asked to show the window."""
        return bool(self.handle) and self.k32.WaitForSingleObject(self.handle, 0) == 0
