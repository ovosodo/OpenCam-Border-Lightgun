"""Preferiti, nascosti e ultimi giocati, salvati in config/giochi.json, e i filtri che li usano."""
import json
import logging
import time

from core.config import ROOT

FILE = ROOT / "config" / "giochi.json"
RECENT = 30                                               # quanti giochi mostra "Ultimi giocati"
# chiave, icona, testo del pulsante, tooltip, messaggio se vuoto: prima i preferiti, poi gli altri
FILTERS = (
    ("favorites", "dot", "Preferiti", "Solo i giochi segnati come preferiti (tranne i nascosti).",
     "nessun preferito: colpisci il pallino di un gioco"),
    ("visible", "games", "Tutti tranne nascosti", "Tutti i giochi tranne quelli nascosti, prima i preferiti.",
     "nessun gioco: sono tutti nascosti"),
    ("recent", "recent", "Ultimi giocati", f"Gli ultimi {RECENT} giochi avviati da qui, dal più recente (tranne i nascosti).",
     "nessun gioco avviato finora"),
    ("hidden", "hide", "Nascosti", "Solo i giochi nascosti. Per farne riapparire uno: selezionalo e premi 'Mostra di nuovo'.",
     "nessun gioco nascosto"),
    ("all", "all", "Tutti", "Tutti i giochi, compresi quelli nascosti (scritti in grigio).", "nessun gioco"),
)


class GameLists:
    def __init__(self, path=None):
        self.path = path or FILE
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        self.favorites, self.hidden = set(data.get("preferiti", [])), set(data.get("nascosti", []))
        self.played = dict(data.get("giocati", {}))       # nome ROM -> momento dell'ultimo avvio (secondi)

    def _save(self):
        data = {"preferiti": sorted(self.favorites), "nascosti": sorted(self.hidden), "giocati": self.played}
        tmp = self.path.with_suffix(".tmp")               # scrittura in due passi: mai un file a metà
        try:
            tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)
        except OSError as e:
            logging.getLogger("opencam").warning("Preferiti e nascosti non salvati: %s", e)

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
        """Prima i preferiti, poi gli altri; dentro ogni gruppo in ordine di `key`."""
        games = sorted(sorted(games, key=lambda g: g[0]), key=key, reverse=reverse)
        return sorted(games, key=lambda g: g[0] not in self.favorites)

    def apply(self, key, games):
        """Giochi [(rom, titolo)] del filtro scelto. "recent" è ordinato dal più recente."""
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
