"""Keyboard keys simulated with SendInput (virtual-key and scan code, read by both MAME and Snes9x)."""
import ctypes
import os

KEYEVENTF_KEYUP = 0x0002


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.c_size_t), ("_pad", ctypes.c_ubyte * 8)]        # as large as MOUSEINPUT, as INPUT requires


class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("ki", _KEYBDINPUT)]


class Keys:
    def __init__(self):
        self.held = set()

    def hold(self, keys):
        """Keeps only the given keys pressed: presses the new ones and releases the others."""
        for vk in self.held ^ keys:
            if os.name == "nt":
                u = ctypes.windll.user32
                flags = 0 if vk in keys else KEYEVENTF_KEYUP
                e = _INPUT(1, _KEYBDINPUT(vk, u.MapVirtualKeyW(vk, 0), flags, 0, 0))
                u.SendInput(1, ctypes.byref(e), ctypes.sizeof(_INPUT))
        self.held = set(keys)
