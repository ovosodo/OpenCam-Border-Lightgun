"""Scarica le anteprime mancanti da Arcade Database (https://adb.arcadeitalia.net, di motoschifo), servizio pensato per i
front-end. Regole del servizio: una sola connessione alla volta, un gioco per richiesta, citare la fonte.
Per gli altri sistemi (app/emulators.py) usa le raccolte libretro-thumbnails su GitHub, con il nome del file del gioco.
Vengono inviati solo i nomi brevi delle ROM. Le immagini finiscono in copertine\\<nome rom>.png."""
import gzip
import io
import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

from app import covers, emulators

SITE = "https://adb.arcadeitalia.net/"
QUERY = SITE + "service_scraper.php?ajax=query_mame_media&game_name="
KINDS = ("title", "ingame", "flyer", "marquee")           # ordine di preferenza: schermata del titolo, gioco, locandina
PAUSE_S, MAX_BYTES, MAX_SIZE = 0.4, 15_000_000, (640, 640)


def _get(url):
    if not url.startswith((SITE, *(s["covers"] for s in emulators.SYSTEMS.values()))):
        raise ValueError(f"indirizzo inatteso: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "arcade-frontend/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file troppo grande")
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data      # il sito comprime anche se non richiesto


def _image_urls(rom):
    key, name = emulators.split(rom)
    if key:
        file = urllib.parse.quote(re.sub(r'[&*/:`<>?\\|"]', "_", name) + ".png")
        return [emulators.SYSTEMS[key]["covers"] + kind + "/" + file for kind in ("Named_Titles", "Named_Snaps", "Named_Boxarts")]
    result = json.loads(_get(QUERY + urllib.parse.quote(rom)).decode("utf-8")).get("result") or [{}]
    urls = [result[0].get("url_image_" + k) for k in KINDS]
    return [u for u in urls if u]


def _save(data, rom):
    """Controlla che sia davvero un'immagine, la riduce e la salva (prima su file temporaneo)."""
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
    low, high = im.convert("L").getextrema()
    if high - low < 24:
        raise ValueError("immagine vuota (tutta di un colore)")         # si passa al tipo di immagine successivo
    im.thumbnail(MAX_SIZE)
    tmp = covers.COVERS / (rom + ".tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    im.save(tmp, "PNG")
    tmp.replace(covers.COVERS / (rom + ".png"))


def download_cover(rom):
    """True se scaricata, False se il sito non ha immagini valide. Solleva OSError se il sito non risponde."""
    for url in _image_urls(rom):
        try:
            _save(_get(url), rom)
            return True
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        except (ValueError, Image.UnidentifiedImageError, Image.DecompressionBombError):
            continue
    return False


class CoverDownloader(threading.Thread):
    """Scarica in sottofondo. on_progress(testo), on_cover(rom) e on_done(testo) vengono chiamate da questo thread."""
    def __init__(self, roms, on_progress, on_cover, on_done, log):
        super().__init__(daemon=True)
        self.roms, self.log = roms, log
        self.on_progress, self.on_cover, self.on_done = on_progress, on_cover, on_done
        self.stop_event = threading.Event()

    def stop(self):
        self.stop_event.set()

    def run(self):
        todo = [r for r in self.roms if covers.find_cover(r) is None]
        valid = [r for r in todo if emulators.split(r)[0] or re.fullmatch(r"[a-z0-9_]+", r)]   # gli altri non sono ROM di MAME
        missing, done, errors = [r for r in todo if r not in valid], 0, 0
        for i, rom in enumerate(valid, 1):
            if self.stop_event.is_set():
                break
            self.on_progress(f"anteprime: {i} di {len(valid)} ({rom})")
            try:
                if download_cover(rom):
                    done += 1
                    self.on_cover(rom)
                else:
                    missing.append(rom)
                errors = 0
            except (OSError, ValueError) as e:
                self.log.warning("Anteprima %s: %s", rom, e)
                missing.append(rom)
                errors += 1
                if errors >= 3:                           # sito o rete non disponibili: inutile insistere
                    self._finish(f"anteprime interrotte: il sito non risponde ({done} scaricate)", missing)
                    return
            self.stop_event.wait(PAUSE_S)
        state = "fermate" if self.stop_event.is_set() else "completate"
        self._finish(f"anteprime {state}: {done} scaricate, {len(missing)} non trovate", missing)

    def _finish(self, text, missing):
        self.log.info("%s%s", text, " | senza anteprima: " + ", ".join(sorted(missing)) if missing else "")
        self.on_done(text)
