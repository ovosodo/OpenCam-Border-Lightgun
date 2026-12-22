"""Giochi SNES da mouse: il mouse della console dice solo "spostati di tanto", quindi il puntatore del gioco non resterebbe sotto la
mira. Qui la posizione del puntatore viene scritta direttamente nella memoria del gioco, dentro Snes9x. Gli indirizzi valgono solo
per la versione di Snes9x in EXE_MD5; per aggiungere un gioco serve trovare dove tiene il suo puntatore."""
import ctypes
import hashlib
import os
from ctypes import wintypes
from pathlib import Path

EXE_MD5 = {"1c83f27176c656394884d95d48431264"}        # snes9x-x64.exe 1.63
ACCESS = 0x0438                                      # lettura, scrittura e interrogazione della memoria


class _Memory:
    def __init__(self, pid):
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k.OpenProcess.restype = wintypes.HANDLE
        for f in (self.k.ReadProcessMemory, self.k.WriteProcessMemory):
            f.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
        self.k.CloseHandle.argtypes = [wintypes.HANDLE]
        self.h = self.k.OpenProcess(ACCESS, False, pid)
        if not self.h:
            raise OSError("memoria di Snes9x non accessibile")
        psapi = ctypes.WinDLL("psapi")
        psapi.EnumProcessModules.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
        mods, need = (ctypes.c_void_p * 1)(), wintypes.DWORD()
        if not psapi.EnumProcessModules(self.h, mods, ctypes.sizeof(mods), ctypes.byref(need)):
            self.close()
            raise OSError("programma Snes9x non leggibile")
        self.base = mods[0]

    def get(self, at, size):
        buf = ctypes.create_string_buffer(size)
        ok = self.k.ReadProcessMemory(self.h, self.base + at, buf, size, None)
        return int.from_bytes(buf.raw, "little") if ok else None

    def put(self, at, value, size):
        self.k.WriteProcessMemory(self.h, self.base + at, int(value).to_bytes(size, "little"), size, None)

    def close(self):
        if self.h:
            self.k.CloseHandle(self.h)
            self.h = None


def _thunderbolt(m, x, y):
    m.put(0xb92418, min(max(round(x), 16), 240), 2)
    m.put(0xb9241a, min(max(round(y + 2), 16), 208), 2)            # il mirino è disegnato 2 righe più su


def _shien(m, x, y):
    """Il puntatore segue lo sfondo che scorre; x e y in 256esimi di pixel. Scrive solo durante l'azione."""
    px, py, shown_x, shown_y, scroll = m.get(0xb930fa, 3), m.get(0xb930fe, 2), m.get(0xb922a6, 2), m.get(0xb922aa, 2), m.get(0xb92016, 3)
    if None in (px, py, shown_x, shown_y, scroll) or abs((px >> 8) - shown_x) > 12 or abs((py >> 8) + 24 - shown_y) > 12:
        return
    m.put(0xb930fa, scroll + round(min(max(x, 4), 251) * 256), 3)
    m.put(0xb930fe, round((144 - min(max(y, 20), 144)) * 256), 2)


GAMES = {"operationthunderbolt": _thunderbolt, "shiensrevenge": _shien}


def writer(name):
    """Funzione che sposta il puntatore di questo gioco, o None se il gioco usa una pistola vera."""
    n = "".join(c for c in name.casefold() if c.isalnum())
    return next((f for k, f in GAMES.items() if k in n), None)


class Pointer:
    """Collegamento con la memoria di uno Snes9x in esecuzione."""

    def __init__(self, proc, name):
        self.pid, self.write, self.error, self.mem = proc.pid, writer(name), "", None
        try:
            if os.name != "nt" or hashlib.md5(Path(proc.args[0]).read_bytes()).hexdigest() not in EXE_MD5:
                raise OSError("questa versione di Snes9x non è quella provata (1.63 a 64 bit)")
            self.mem = _Memory(proc.pid)
        except OSError as e:
            self.error = str(e)

    def move(self, x, y):
        """x, y in pixel dell'immagine SNES (256x224)."""
        if self.mem:
            self.write(self.mem, x, y)

    def close(self):
        if self.mem:
            self.mem.close()
            self.mem = None
