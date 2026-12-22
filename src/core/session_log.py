"""Log di sessione: logs/session_AAAAMMGG_HHMMSS.log + logs/latest.log (sempre
l'ultima sessione), anche in console. Le eccezioni non gestite finiscono nel log.
Rotazione: restano solo le ultime KEEP sessioni; un file che supera MAX_BYTES prosegue da capo e la parte prima diventa ".1"."""
import logging
import re
import sys
import time
from logging.handlers import RotatingFileHandler

KEEP = 20                      # sessioni conservate, compresa quella in corso
MAX_BYTES = 2_000_000          # circa 5 ore di registro


def _remove_old(log_dir):
    """Cancella i registri delle sessioni più vecchie; gli altri file della cartella non vengono toccati."""
    files = {}
    for p in log_dir.iterdir():
        m = re.fullmatch(r"session_(\d{8}_\d{6})\.log(\.1)?", p.name)
        if m:
            files.setdefault(m.group(1), []).append(p)
    old = [p for stamp in sorted(files)[:-KEEP] for p in files[stamp]] + [log_dir / "latest.log.1"]    # .1 = sessione precedente
    for p in old:
        try:
            p.unlink(missing_ok=True)
        except OSError:            # aperto in un altro programma: si riprova al prossimo avvio
            pass


def setup_logging(log_dir):
    log_dir.mkdir(exist_ok=True)
    log = logging.getLogger("opencam")
    log.setLevel(logging.INFO)
    log.handlers.clear()
    fmt = logging.Formatter("%(asctime)s.%(msecs)03d %(levelname)s %(message)s", "%H:%M:%S")
    for path in (log_dir / time.strftime("session_%Y%m%d_%H%M%S.log"), log_dir / "latest.log"):
        path.write_text("", encoding="utf-8")
        h = RotatingFileHandler(path, maxBytes=MAX_BYTES, backupCount=1, encoding="utf-8")
        h.setFormatter(fmt)
        log.addHandler(h)
    _remove_old(log_dir)
    if sys.stdout is not None:                 # l'exe senza console non ha stdout
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(console)
    sys.excepthook = lambda t, v, tb: log.critical("Eccezione non gestita", exc_info=(t, v, tb))
    return log
