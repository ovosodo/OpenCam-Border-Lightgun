"""Vista "Lista": casella dei preferiti, titolo e nome della ROM. Righe alte, da colpire con la pistola."""
from tkinter import font as tkfont, ttk

from app import emulators
from ui.theme import DIM, HOVER
from ui.tooltip import ToolTip

COLUMNS = (("fav", "Preferito", 110, False), ("title", "Titolo", 420, True), ("system", "Sistema", 120, False),
           ("rom", "Nome ROM", 300, False))
STYLE, ROW_H = "Games.Treeview", 44
CHECK, EMPTY = "☑", "☐"


class GamesTable(ttk.Frame):
    """on_shot(rom): riga colpita; on_select(rom): selezione da tastiera; on_favorite(rom): casella colpita."""
    def __init__(self, parent, lists, on_shot, on_select, on_favorite, on_launch):
        super().__init__(parent)
        self.games, self.order = [], []                   # [(nome rom, titolo)]: come ricevuti, come mostrati
        self.keep_order, self.lists, self.hover = False, lists, None
        self.sort_col, self.sort_desc = "title", False
        self.on_shot, self.on_select, self.on_favorite = on_shot, on_select, on_favorite
        style = ttk.Style(self)
        style.configure(STYLE, rowheight=ROW_H, font=("Segoe UI", 13))
        style.configure(STYLE + ".Heading", font=("Segoe UI", 11), padding=(4, 8))
        self.tree = ttk.Treeview(self, columns=[c[0] for c in COLUMNS], show="headings", selectmode="browse", height=8,
                                 style=STYLE)
        for key, _text, width, stretch in COLUMNS:
            anchor = "center" if key == "fav" else "w"
            self.tree.heading(key, anchor=anchor, command="" if key == "fav" else lambda k=key: self._sort_by(k))
            self.tree.column(key, width=width, minwidth=100, stretch=stretch, anchor=anchor)
        self._update_headings()
        bar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        bar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tree.tag_configure("hidden", foreground=DIM)
        self.tree.tag_configure("hover", background=HOVER)
        self.tree.bind("<Button-1>", self._press)
        self.tree.bind("<Double-Button-1>", self._press)
        self.tree.bind("<Motion>", lambda e: self._set_hover(self.tree.identify_row(e.y)))
        self.tree.bind("<Leave>", lambda e: self._set_hover(""), add="+")
        self.tree.bind("<Return>", lambda e: on_launch())
        self.tree.bind("<<TreeviewSelect>>", self._selected)
        ToolTip(self.tree, "Un colpo sul gioco lo seleziona, un altro colpo lo avvia. Un colpo sulla casella lo aggiunge ai "
                           "preferiti o lo toglie. I preferiti sono sempre in cima. Un colpo su 'Titolo', 'Sistema' o 'Nome ROM' ordina "
                           "l'elenco, un altro inverte l'ordine.", delay_ms=1500)
        ToolTip(bar, "Scorre l'elenco dei giochi (funziona anche la rotella del mouse).")

    def show(self, games, selected, keep_order=False):
        """keep_order=True: ordine ricevuto (ultimi giocati) invece di preferiti + colonna scelta."""
        self.games, self.keep_order, self.hover = games, keep_order, None
        self._update_headings()
        key = {"title": lambda g: g[1].casefold(), "system": lambda g: (emulators.label(g[0]), g[1].casefold())}.get(
            self.sort_col, lambda g: emulators.split(g[0])[1].casefold())
        self.order = list(games) if keep_order else self.lists.ordered(games, key, self.sort_desc)
        self.tree.delete(*self.tree.get_children())
        for rom, title in self.order:
            self.tree.insert("", "end", iid=rom, tags=self._tags(rom),
                             values=(CHECK if rom in self.lists.favorites else EMPTY, title, emulators.label(rom),
                                     emulators.split(rom)[1]))
        if selected and self.tree.exists(selected):
            self.tree.selection_set(selected)
            self.tree.focus(selected)
            self.tree.see(selected)

    def page(self, direction):
        self.tree.yview_scroll(direction, "pages")

    def position(self):
        return self.tree.yview()[0]

    def restore(self, position):
        self.tree.yview_moveto(position)

    def _tags(self, rom):
        return (("hidden",) if rom in self.lists.hidden else ()) + (("hover",) if rom == self.hover else ())

    def _set_hover(self, rom):
        if rom == self.hover:
            return
        old, self.hover = self.hover, rom
        for r in (old, rom):
            if r and self.tree.exists(r):
                self.tree.item(r, tags=self._tags(r))

    def _selected(self, _event):
        sel = self.tree.selection()
        if sel:
            self.on_select(sel[0])

    def _sort_by(self, col):
        self.sort_desc = not self.sort_desc if col == self.sort_col and not self.keep_order else False
        self.sort_col = col
        sel = self.tree.selection()
        self.show(self.games, sel[0] if sel else None)

    def _update_headings(self):
        for key, text, _w, _s in COLUMNS:
            arrow = (" ▼" if self.sort_desc else " ▲") if key == self.sort_col and not self.keep_order else ""
            self.tree.heading(key, text=text + arrow)

    def _press(self, event):
        rom = self.tree.identify_row(event.y)
        if not rom or self.tree.identify_region(event.x, event.y) != "cell":
            return None
        if self.tree.identify_column(event.x) == "#1":
            self.on_favorite(rom)
            return "break"                                # la casella non cambia la selezione
        self.on_shot(rom)
        return None
