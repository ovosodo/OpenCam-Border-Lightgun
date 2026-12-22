"""Configurazione: config/default.json + config/local.json (impostazioni salvate dall'utente).
ROOT = cartella del programma (accanto all'eseguibile quando è impacchettato)."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2]


def merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            merge(a[k], v)
        else:
            a[k] = v
    return a


def load_config():
    cfg = json.loads((ROOT / "config" / "default.json").read_text(encoding="utf-8"))
    local = ROOT / "config" / "local.json"
    if local.exists():
        merge(cfg, json.loads(local.read_text(encoding="utf-8")))
    return cfg


def save_local(cfg, cam=None, pipeline=None, monitor_index=None):
    """Salva in config/local.json formato webcam, esposizione, calibrazione sensor bar e soglie."""
    save = copy.deepcopy(cfg)
    if cam is not None:
        save["camera"]["exposure"] = None if cam.auto_exposure else cam.exposure
        save["camera"].update(backend=cam.backend, fourcc=cam.fourcc, width=cam.width,
                              height=cam.height, fps=cam.fps_req, auto_mode=False)
    if pipeline is not None:
        d = pipeline.det
        save["detector"].update(use_otsu=d.use_otsu, min_threshold=d.min_threshold, fixed_threshold=d.fixed_threshold)
        save.setdefault("sensor_bar", {})["calib"] = None if pipeline.sbar.calib is None else pipeline.sbar.calib.tolist()
    if monitor_index is not None:
        save["monitor"]["index"] = monitor_index
    (ROOT / "config" / "local.json").write_text(json.dumps(save, indent=2), encoding="utf-8")


def save_local_keys(updates):
    """Aggiorna solo alcune voci di config/local.json (es. {"mame": {"exe": ...}}), lasciando il resto com'è."""
    path = ROOT / "config" / "local.json"
    cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    merge(cur, updates)
    path.write_text(json.dumps(cur, indent=2), encoding="utf-8")
