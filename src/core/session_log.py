"""Session log: logs/session_YYYYMMDD_HHMMSS.log + logs/latest.log (always the
last session), also on the console. Unhandled exceptions end up in the log.
Rotation: only the last KEEP sessions are kept; a file exceeding MAX_BYTES starts again and the earlier part becomes ".1"."""
import logging
import re
import sys
import time
from logging.handlers import RotatingFileHandler

KEEP = 20                      # sessions kept, including the current one
MAX_BYTES = 2_000_000          # about 5 hours of log


def _remove_old(log_dir):
    """Deletes the logs of the oldest sessions; other files in the folder are not touched."""
    files = {}
    for p in log_dir.iterdir():
        m = re.fullmatch(r"session_(\d{8}_\d{6})\.log(\.1)?", p.name)
        if m:
            files.setdefault(m.group(1), []).append(p)
    old = [p for stamp in sorted(files)[:-KEEP] for p in files[stamp]] + [log_dir / "latest.log.1"]    # .1 = previous session
    for p in old:
        try:
            p.unlink(missing_ok=True)
        except OSError:            # open in another program: retried at the next start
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
    if sys.stdout is not None:                 # the exe without a console has no stdout
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(console)
    sys.excepthook = lambda t, v, tb: log.critical("Unhandled exception", exc_info=(t, v, tb))
    return log
