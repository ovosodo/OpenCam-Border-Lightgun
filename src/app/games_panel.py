"""Games panel: keeps list, filter, search and selection, and shows them as a list or grid."""
import time
from tkinter import ttk

from app import emulators
from app.game_lists import FILTERS, GameLists
from app.games_grid import GamesGrid
from app.games_table import GamesTable
from ui.theme import DIM, FIELD
from ui.scroll_pad import ScrollPad
from ui.toolbar import Toolbar

BOUNCE_S = 0.08                                           # below this time two shots are a trigger bounce
FAV_PAUSE_S = 0.4                                        # after a change the list reorders: ignore repeated shots


class GamesPanel(ttk.Frame):
    def __init__(self, parent, on_launch, view="list", tile=160):
        super().__init__(parent)
        self.games, self.query, self.rom, self.filter = [], "", None, "visible"
        self.lists, self.on_launch = GameLists(), on_launch
        self.fav_at = 0.0
        self.armed, self.armed_at = None, 0.0             # game hit once: the second shot starts it
        self.bar = Toolbar(self)
        self.filters = {key: self.bar.button(icon, text, tip, lambda k=key: self.set_filter(k))
                        for key, icon, text, tip, _empty in FILTERS}
        self.system, self.systems = None, {}              # system shown (None = all) and its buttons
        self.b_hide = self.bar.button("hide", "Hide", "Hides the selected game from the list (the file is not "
                                      "touched). You find it in 'Hidden', where this button brings it back.",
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
        """Empties the panel and shows a message instead of the games."""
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
        """One button per system, only if there is more than one."""
        found = [s for s in [emulators.MAME] + [v["label"] for v in emulators.SYSTEMS.values()]
                 if any(emulators.label(g[0]) == s for g in self.games)]
        if len(found) < 2:
            found = []
        if found and not self.systems:
            self.bar.separator()
        for name in found:
            if name not in self.systems:
                self.systems[name] = self.bar.button("system", name, f"Shows only the {name} games. Another shot shows all "
                                                     "systems again.", lambda n=name: self.set_system(n))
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
        """Name of the selected ROM among the visible ones, or None."""
        return self.rom

    def title(self, rom):
        return next((g[1] for g in self.games if g[0] == rom), rom)

    def played(self, rom):
        """Marks the game as just played."""
        self.lists.mark_played(rom)
        if self.games:
            self._refresh()

    # ---------- shots on the games
    def _on_shot(self, rom):
        """First shot: selects. Second shot on the same game, without hurry: starts it."""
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
        """Toggles the favourite without moving the selection or the part of the list being looked at."""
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
        """Runs the action; if the selected game disappears from the list it selects the neighbour."""
        self.armed = None
        order = [g[0] for g in self.views[self.view].order]
        i = order.index(rom) if rom in order else 0
        action(rom)
        left = {g[0] for g in self._visible()}
        if rom == self.rom and rom not in left:
            self.rom = next((r for r in order[i + 1:] + order[:i][::-1] if r in left), None)
        self._refresh()

    # ---------- drawing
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
        self.b_hide.set_face("show" if hidden else "hide", "Show again" if hidden else "Hide")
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
            self._message("no game matches the search" if self.query else empty)
        else:
            self.message.grid_forget()
