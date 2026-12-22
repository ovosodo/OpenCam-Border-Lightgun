"""Pannello dei giochi: tiene elenco, filtro, ricerca e selezione, e li mostra come lista o griglia."""
import time
from tkinter import ttk

from app import emulators
from app.game_lists import FILTERS, GameLists
from app.games_grid import GamesGrid
from app.games_table import GamesTable
from ui.theme import DIM, FIELD
from ui.scroll_pad import ScrollPad
from ui.toolbar import Toolbar

BOUNCE_S = 0.08                                           # sotto questo tempo due colpi sono un rimbalzo del grilletto
FAV_PAUSE_S = 0.4                                        # dopo un cambio l'elenco si riordina: ignora i colpi ripetuti


class GamesPanel(ttk.Frame):
    def __init__(self, parent, on_launch, view="list", tile=160):
        super().__init__(parent)
        self.games, self.query, self.rom, self.filter = [], "", None, "visible"
        self.lists, self.on_launch = GameLists(), on_launch
        self.fav_at = 0.0
        self.armed, self.armed_at = None, 0.0             # gioco colpito una volta: il secondo colpo lo avvia
        self.bar = Toolbar(self)
        self.filters = {key: self.bar.button(icon, text, tip, lambda k=key: self.set_filter(k))
                        for key, icon, text, tip, _empty in FILTERS}
        self.system, self.systems = None, {}              # sistema mostrato (None = tutti) e i suoi pulsanti
        self.b_hide = self.bar.button("hide", "Nascondi", "Nasconde il gioco selezionato dall'elenco (il file non viene "
                                      "toccato). Lo ritrovi in 'Nascosti', dove questo pulsante lo fa riapparire.",
                                      self._toggle_hidden, side="right")
        self.bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        calls = (self._on_shot, self._on_select, self._toggle_favorite, on_launch)
        self.views = {"list": GamesTable(self, self.lists, *calls), "grid": GamesGrid(self, self.lists, tile, *calls)}
        ScrollPad(self, lambda d: self.views[self.view].page(d)).grid(row=1, column=1, sticky="ns")
        self.message = ttk.Label(self, anchor="center", background=FIELD, foreground=DIM)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self.set_view(view)
        self._refresh()

    def show_message(self, text):
        """Svuota il pannello e mostra un messaggio al posto dei giochi."""
        self.games = []
        self._refresh()
        self._message(text)

    def _message(self, text):
        self.message.configure(text=text)
        self.message.grid(row=1, column=0, sticky="nsew")
        self.message.lift()

    def set_games(self, games):
        self.games = list(games)
        self._system_buttons()
        self.views["grid"].covers.clear()
        self._refresh()

    def set_query(self, text):
        self.query, self.armed = text.strip().casefold(), None
        if self.games:
            self._refresh()

    def set_filter(self, key):
        self.filter, self.armed = key, None
        if self.games:
            self._refresh()

    def _system_buttons(self):
        """Un pulsante per sistema, solo se ce n'è più di uno."""
        found = [s for s in [emulators.MAME] + [v["label"] for v in emulators.SYSTEMS.values()]
                 if any(emulators.label(g[0]) == s for g in self.games)]
        if len(found) < 2:
            found = []
        if found and not self.systems:
            self.bar.separator()
        for name in found:
            if name not in self.systems:
                self.systems[name] = self.bar.button("system", name, f"Mostra solo i giochi {name}. Un altro colpo mostra di nuovo "
                                                     "tutti i sistemi.", lambda n=name: self.set_system(n))
        if self.system not in found:
            self.system = None

    def set_system(self, name):
        self.system, self.armed = None if name == self.system else name, None
        self._refresh()

    def _in_system(self):
        return [g for g in self.games if self.system in (None, emulators.label(g[0]))]

    def set_view(self, view):
        self.view = view if view in self.views else "list"
        for name, w in self.views.items():
            if name == self.view:
                w.grid(row=1, column=0, sticky="nsew")
            else:
                w.grid_forget()
        if self.games:
            self._refresh()

    def set_tile(self, tile):
        self.views["grid"].set_tile(tile)

    def cover_changed(self, rom):
        self.views["grid"].cover_changed(rom)

    def selected(self):
        """Nome della ROM selezionata tra quelle visibili, oppure None."""
        return self.rom

    def title(self, rom):
        return next((g[1] for g in self.games if g[0] == rom), rom)

    def played(self, rom):
        """Segna il gioco come appena giocato."""
        self.lists.mark_played(rom)
        if self.games:
            self._refresh()

    # ---------- colpi sui giochi
    def _on_shot(self, rom):
        """Primo colpo: seleziona. Secondo colpo sullo stesso gioco, senza fretta: avvia."""
        now = time.monotonic()
        if rom == self.armed:
            if now - self.armed_at > BOUNCE_S:
                self.armed = None
                self.on_launch()
            return
        self._on_select(rom)
        self.armed, self.armed_at = rom, now

    def _on_select(self, rom):
        self.rom = rom
        if rom != self.armed:
            self.armed = None
        self._update_bar()

    def _toggle_favorite(self, rom):
        """Cambia il preferito senza spostare la selezione né il punto dell'elenco che si sta guardando."""
        now = time.monotonic()
        if now - self.fav_at < FAV_PAUSE_S:
            return
        self.fav_at = now
        view = self.views[self.view]
        position = view.position()
        self._change(self.lists.toggle_favorite, rom)
        view.restore(position)

    def _toggle_hidden(self):
        if self.rom:
            self._change(self.lists.toggle_hidden, self.rom)

    def _change(self, action, rom):
        """Esegue l'azione; se il gioco selezionato sparisce dall'elenco seleziona il vicino."""
        self.armed = None
        order = [g[0] for g in self.views[self.view].order]
        i = order.index(rom) if rom in order else 0
        action(rom)
        left = {g[0] for g in self._visible()}
        if rom == self.rom and rom not in left:
            self.rom = next((r for r in order[i + 1:] + order[:i][::-1] if r in left), None)
        self._refresh()

    # ---------- disegno
    def _visible(self):
        words = self.query.split()
        return [g for g in self.lists.apply(self.filter, self._in_system())
                if all(w in f"{g[1]} {g[0]} {emulators.label(g[0])}".casefold() for w in words)]

    def _update_bar(self):
        for key, button in self.filters.items():
            button.set_on(key == self.filter)
            button.set_badge(len(self.lists.apply(key, self._in_system())))
        for name, button in self.systems.items():
            button.set_on(name == self.system)
            button.set_badge(sum(emulators.label(g[0]) == name for g in self.games))
        hidden = self.rom in self.lists.hidden
        self.b_hide.set_face("show" if hidden else "hide", "Mostra di nuovo" if hidden else "Nascondi")
        self.b_hide.set_enabled(self.rom is not None)

    def _refresh(self):
        shown, recent = self._visible(), self.filter == "recent"
        if self.rom not in {g[0] for g in shown}:
            first = shown if recent else self.lists.ordered(shown)
            self.rom = first[0][0] if first else None
        self.views[self.view].show(shown, self.rom, keep_order=recent)
        self._update_bar()
        if self.games and not shown:
            empty = next(f[4] for f in FILTERS if f[0] == self.filter)
            self._message("nessun gioco corrisponde alla ricerca" if self.query else empty)
        else:
            self.message.grid_forget()
