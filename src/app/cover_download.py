"""Downloads the missing previews from Arcade Database (https://adb.arcadeitalia.net, by motoschifo), a service meant for
front-ends. Service rules: one connection at a time, one game per request, credit the source.
For the other systems (app/emulators.py) it uses the libretro-thumbnails collections on GitHub, with the game file name.
Only the short ROM names are sent. The images end up in covers\\<rom name>.png."""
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
KINDS = ("title", "ingame", "flyer", "marquee")           # order of preference: title screen, gameplay, flyer
PAUSE_S, MAX_BYTES, MAX_SIZE = 0.4, 15_000_000, (640, 640)


def _get(url):
    if not url.startswith((SITE, *(s["covers"] for s in emulators.SYSTEMS.values()))):
        raise ValueError(f"unexpected address: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "arcade-frontend/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file too large")
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data      # the site compresses even if not asked


def _image_urls(rom):
    key, name = emulators.split(rom)
    if key:
        file = urllib.parse.quote(re.sub(r'[&*/:`<>?\\|"]', "_", name) + ".png")
        return [emulators.SYSTEMS[key]["covers"] + kind + "/" + file for kind in ("Named_Titles", "Named_Snaps", "Named_Boxarts")]
    result = json.loads(_get(QUERY + urllib.parse.quote(rom)).decode("utf-8")).get("result") or [{}]
    urls = [result[0].get("url_image_" + k) for k in KINDS]
    return [u for u in urls if u]


def _save(data, rom):
    """Checks that it really is an image, shrinks it and saves it (to a temporary file first)."""
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
    low, high = im.convert("L").getextrema()
    if high - low < 24:
        raise ValueError("empty image (all one colour)")         # move on to the next image type
    im.thumbnail(MAX_SIZE)
    tmp = covers.COVERS / (rom + ".tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    im.save(tmp, "PNG")
    tmp.replace(covers.COVERS / (rom + ".png"))


def download_cover(rom):
    """True if downloaded, False if the site has no valid images. Raises OSError if the site does not respond."""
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
    """Downloads in the background. on_progress(text), on_cover(rom) and on_done(text) are called from this thread."""
    def __init__(self, roms, on_progress, on_cover, on_done, log):
        super().__init__(daemon=True)
        self.roms, self.log = roms, log
        self.on_progress, self.on_cover, self.on_done = on_progress, on_cover, on_done
        self.stop_event = threading.Event()

    def stop(self):
        self.stop_event.set()

    def run(self):
        todo = [r for r in self.roms if covers.find_cover(r) is None]
        valid = [r for r in todo if emulators.split(r)[0] or re.fullmatch(r"[a-z0-9_]+", r)]   # the others are not MAME ROMs
        missing, done, errors = [r for r in todo if r not in valid], 0, 0
        for i, rom in enumerate(valid, 1):
            if self.stop_event.is_set():
                break
            self.on_progress(f"previews: {i} of {len(valid)} ({rom})")
            try:
                if download_cover(rom):
                    done += 1
                    self.on_cover(rom)
                else:
                    missing.append(rom)
                errors = 0
            except (OSError, ValueError) as e:
                self.log.warning("Preview %s: %s", rom, e)
                missing.append(rom)
                errors += 1
                if errors >= 3:                           # site or network not available: no point insisting
                    self._finish(f"previews interrupted: the site does not respond ({done} downloaded)", missing)
                    return
            self.stop_event.wait(PAUSE_S)
        state = "stopped" if self.stop_event.is_set() else "completed"
        self._finish(f"previews {state}: {done} downloaded, {len(missing)} not found", missing)

    def _finish(self, text, missing):
        self.log.info("%s%s", text, " | no preview: " + ", ".join(sorted(missing)) if missing else "")
        self.on_done(text)
