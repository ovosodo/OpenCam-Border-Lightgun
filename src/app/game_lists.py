"""Favourites, hidden and recently played games, saved in config/games.json, and the filters that use them.
config/giochi.json (older versions, Italian keys) is read once and copied into the new file; it is left as it is."""
import json
import logging
import time

from core.config import ROOT

FILE = ROOT / "config" / "games.json"
OLD_FILE = ROOT / "config" / "giochi.json"                # older versions
RECENT = 30                                               # how many games "Recently played" shows
# key, icon, button text, tooltip, message when empty: favourites first, then the others
FILTERS = (
    ("favorites", "dot", "Favourites", "Only the games marked as favourites (except the hidden ones).",
     "no favourites: hit the dot of a game"),
    ("visible", "games", "All except hidden", "All games except the hidden ones, favourites first.",
     "no games: they are all hidden"),
    ("recent", "recent", "Recently played", f"The last {RECENT} games started from here, most recent first (except the hidden ones).",
     "no game started so far"),
    ("hidden", "hide", "Hidden", "Only the hidden games. To bring one back: select it and press 'Show again'.",
     "no hidden games"),
    ("all", "all", "All", "All games, including the hidden ones (in grey).", "no games"),
)


class GameLists:
    def __init__(self, path=None):
        self.path = path or FILE
        migrate = path is None and not self.path.exists() and OLD_FILE.exists()
        try:
            data = json.loads((OLD_FILE if migrate else self.path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        if migrate:
            data = {"favorites": data.get("preferiti", []), "hidden": data.get("nascosti", []), "played": data.get("giocati", {})}
        self.favorites, self.hidden = set(data.get("favorites", [])), set(data.get("hidden", []))
        self.played = dict(data.get("played", {}))        # ROM name -> time of the last start (seconds)
        if migrate:
            self._save()
            logging.getLogger("opencam").info("Favourites and hidden games copied from %s to %s", OLD_FILE.name, self.path.name)

    def _save(self):
        data = {"favorites": sorted(self.favorites), "hidden": sorted(self.hidden), "played": self.played}
        tmp = self.path.with_suffix(".tmp")               # two-step write: never a half-written file
        try:
            tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)
        except OSError as e:
            logging.getLogger("opencam").warning("Favourites and hidden games not saved: %s", e)

    def toggle_favorite(self, rom):
        self.favorites ^= {rom}
        self._save()

    def toggle_hidden(self, rom):
        self.hidden ^= {rom}
        self._save()

    def mark_played(self, rom):
        self.played[rom] = int(time.time())
        self._save()

    def ordered(self, games, key=lambda g: g[1].casefold(), reverse=False):
        """Favourites first, then the others; inside each group in `key` order."""
        games = sorted(sorted(games, key=lambda g: g[0]), key=key, reverse=reverse)
        return sorted(games, key=lambda g: g[0] not in self.favorites)

    def apply(self, key, games):
        """Games [(rom, title)] of the chosen filter. "recent" is sorted most recent first."""
        if key == "all":
            return list(games)
        if key == "hidden":
            return [g for g in games if g[0] in self.hidden]
        shown = [g for g in games if g[0] not in self.hidden]
        if key == "favorites":
            return [g for g in shown if g[0] in self.favorites]
        if key == "recent":
            return sorted((g for g in shown if g[0] in self.played), key=lambda g: -self.played[g[0]])[:RECENT]
        return shown
