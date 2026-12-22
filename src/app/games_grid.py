""""Grid" view: square tiles with cover, title and favourite dot. Draws only the visible tiles."""
import tkinter as tk
from tkinter import font as tkfont, ttk

from app import emulators
from app.covers import CoverCache
from ui.theme import ACCENT, DIM, FIELD, KEY, LINE, OFF, ON, TEXT
from ui.tooltip import ToolTip

PAD, TEXT_H = 14, 40                                      # gap between tiles, title height (2 lines)
DOT, DOT_HIT = 36, 50                                   # dot diameter and side of the hit area


class GamesGrid(ttk.Frame):
    """on_shot(rom): tile hit; on_select(rom): selection with the arrows; on_favorite(rom): dot hit."""
    def __init__(self, parent, lists, tile, on_shot, on_select, on_favorite, on_launch):
        super().__init__(parent)
        self.games, self.selected, self.tile, self.lists = [], None, tile, lists
        self.hover = None                                 # tile under the crosshair
        self.on_shot, self.on_select, self.on_favorite = on_shot, on_select, on_favorite
        self.covers = CoverCache()
        self.font = tkfont.Font(family="Segoe UI", size=9, weight="bold")
        self.canvas = c = tk.Canvas(self, bg=FIELD, highlightthickness=0, yscrollincrement=1, takefocus=True)
        self.bar = ttk.Scrollbar(self, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=self._scrolled)
        c.grid(row=0, column=0, sticky="nsew")
        self.bar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        c.bind("<Configure>", lambda e: self._layout())
        c.bind("<MouseWheel>", self._wheel)
        c.bind("<Button-1>", self._click)
        c.bind("<Motion>", lambda e: self._set_hover(self._index_at(e)))
        c.bind("<Leave>", lambda e: self._set_hover(None), add="+")
        c.bind("<Return>", lambda e: on_launch())
        for key, step in (("Left", lambda: -1), ("Right", lambda: 1),
                          ("Up", lambda: -self._cols()), ("Down", lambda: self._cols())):
            c.bind(f"<{key}>", lambda e, s=step: self._move(s()))
        ToolTip(c, "One shot on a game selects it, another shot starts it. The dot at the top right adds it to the "
                   "favourites (filled) or removes it (empty); favourites are always at the top.", delay_ms=1500)
        ToolTip(self.bar, "Scrolls the games (the mouse wheel works too).")

    # ---------- data
    @property
    def order(self):
        return self.games

    def show(self, games, selected, keep_order=False):
        self.games = list(games) if keep_order else self.lists.ordered(games)
        self.selected, self.hover = selected, None
        self._layout()
        self._see_selected()

    def page(self, direction):
        """Scrolls by a whole page of rows."""
        c, ch = self.canvas, self._cell()[1]
        rows = max(1, (c.winfo_height() - PAD) // ch)
        c.yview_moveto((c.canvasy(0) + direction * rows * ch) / float(c.cget("scrollregion").split()[3]))

    def position(self):
        return self.canvas.yview()[0]

    def restore(self, position):
        self.canvas.yview_moveto(position)

    def set_tile(self, tile):
        self.tile = tile
        self._layout()
        self._see_selected()

    def cover_changed(self, rom):
        self.covers.forget(rom)
        self._draw()

    # ---------- geometria
    def _cell(self):
        return self.tile + PAD, self.tile * 3 // 4 + TEXT_H + PAD

    def _cols(self):
        return max(1, (self.canvas.winfo_width() - PAD) // self._cell()[0])

    def _index_at(self, event):
        cw, ch = self._cell()
        col, row = (event.x - PAD // 2) // cw, int(self.canvas.canvasy(event.y) - PAD // 2) // ch
        i = row * self._cols() + col
        return i if 0 <= col < self._cols() and 0 <= i < len(self.games) else None

    def _layout(self):
        rows = -(-len(self.games) // self._cols())
        height = max(rows * self._cell()[1] + PAD, self.canvas.winfo_height())
        self.canvas.configure(scrollregion=(0, 0, self.canvas.winfo_width(), height))
        self._draw()

    def _see_selected(self):
        i = next((k for k, g in enumerate(self.games) if g[0] == self.selected), None)
        c, ch, view = self.canvas, self._cell()[1], self.canvas.winfo_height()
        total = float(c.cget("scrollregion").split()[3])
        if i is None or view <= 1:
            return
        y, top = (i // self._cols()) * ch, c.canvasy(0)
        if y < top:
            c.yview_moveto(y / total)
        elif y + ch + PAD > top + view:
            c.yview_moveto((y + ch + PAD - view) / total)

    # ---------- drawing
    def _scrolled(self, first, last):
        self.bar.set(first, last)
        self._draw()

    def _draw(self):
        c, cols, (cw, ch) = self.canvas, self._cols(), self._cell()
        c.delete("all")
        top = c.canvasy(0)
        first = max(0, int(top // ch)) * cols
        last = (int((top + c.winfo_height()) // ch) + 1) * cols
        for i in range(first, min(last, len(self.games))):
            self._draw_tile(PAD + (i % cols) * cw, PAD + (i // cols) * ch, i == self.hover, *self.games[i])

    def _draw_tile(self, x, y, hover, rom, title):
        c, w, h = self.canvas, self.tile, self.tile * 3 // 4
        if rom == self.selected:
            c.create_rectangle(x - 5, y - 5, x + w + 5, y + h + TEXT_H, fill=ON, outline=ACCENT)
        if hover:
            c.create_rectangle(x - 5, y - 5, x + w + 5, y + h + TEXT_H, outline=ACCENT, width=3)
        img = self.covers.get(rom, (w, h))
        if img is not None:
            c.create_image(x + w // 2, y + h // 2, image=img)
        else:
            c.create_rectangle(x, y, x + w, y + h, fill=KEY, outline=LINE)
            c.create_text(x + w // 2, y + h // 2, text=emulators.split(rom)[1], width=w - 8, fill=DIM, font=("Segoe UI", 10))
        c.create_text(x + w // 2, y + h + 4, anchor="n", justify="center", text=self._two_lines(title, w),
                      font=self.font, fill=OFF if rom in self.lists.hidden else TEXT)
        if emulators.split(rom)[0]:                       # system label, only for non-MAME games
            t = c.create_text(x + 8, y + 6, anchor="nw", text=emulators.label(rom), font=self.font, fill=TEXT)
            x0, y0, x1, y1 = c.bbox(t)
            c.tag_raise(t, c.create_rectangle(x0 - 5, y0 - 3, x1 + 5, y1 + 3, fill=ON, outline=LINE))
        on = rom in self.lists.favorites
        c.create_oval(x + w - DOT, y, x + w, y + DOT, fill="#202020", outline="#ffffff")
        c.create_oval(x + w - DOT + 8, y + 8, x + w - 8, y + DOT - 8, width=2,
                      fill="#ffcc33" if on else "#202020", outline="#ffcc33" if on else "#ffffff")

    def _two_lines(self, text, width):
        """Title on two lines at most, with an ellipsis if it does not fit."""
        lines, words = [""], text.split()
        for n, word in enumerate(words):
            joined = (lines[-1] + " " + word).strip()
            if not lines[-1] or self.font.measure(joined) <= width:
                lines[-1] = joined
            elif len(lines) == 1:
                lines.append(word)
            else:
                lines[-1] += " " + " ".join(words[n:])
                break
        return "\n".join(self._fit(line, width) for line in lines)

    def _fit(self, text, width):
        if self.font.measure(text) <= width:
            return text
        while text and self.font.measure(text + "…") > width:
            text = text[:-1]
        return text.rstrip() + "…"

    # ---------- eventi
    def _select(self, i):
        self.selected = self.games[i][0]
        self.on_select(self.selected)
        self._draw()

    def _click(self, event):
        self.canvas.focus_set()
        i = self._index_at(event)
        if i is None:
            return
        cw, ch = self._cell()
        x = event.x - PAD - (i % self._cols()) * cw                    # position inside the tile
        y = self.canvas.canvasy(event.y) - PAD - (i // self._cols()) * ch
        if x >= self.tile - DOT_HIT and y <= DOT_HIT:
            self.on_favorite(self.games[i][0])
            return
        self.selected = self.games[i][0]
        self._draw()
        self.on_shot(self.selected)

    def _set_hover(self, i):
        if i != self.hover:
            self.hover = i
            self._draw()

    def _move(self, step):
        cur = next((k for k, g in enumerate(self.games) if g[0] == self.selected), None)
        if self.games:
            new = 0 if cur is None else cur + step
            if 0 <= new < len(self.games):
                self._select(new)
                self._see_selected()

    def _wheel(self, event):
        self.canvas.yview_scroll(-60 * int(event.delta / 120), "units")
