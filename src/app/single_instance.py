"""Una sola copia dell'app alla volta: la seconda apertura mostra la finestra di quella già attiva e si chiude.
Usa un evento di Windows con nome: chi lo crea per primo è l'app attiva, gli altri lo segnalano."""
import ctypes
import os

ERROR_ALREADY_EXISTS = 183
EVENT_NAME = "Local\\OpenCamLightgun_mostra_finestra"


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
        self.handle = self.k32.CreateEventW(None, False, False, name)        # si azzera da solo dopo ogni lettura
        self.is_first = ctypes.get_last_error() != ERROR_ALREADY_EXISTS

    def show_existing(self):
        """Chiede all'app già attiva di mostrare la finestra (anche se è nella tray)."""
        ctypes.windll.user32.AllowSetForegroundWindow(ctypes.c_uint32(0xFFFFFFFF))
        self.k32.SetEvent(self.handle)

    def show_requested(self):
        """True se un'altra apertura ha chiesto di mostrare la finestra."""
        return bool(self.handle) and self.k32.WaitForSingleObject(self.handle, 0) == 0
