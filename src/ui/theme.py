"""Tema scuro: tutti i colori dell'interfaccia. Non è solo estetica: con lo sfondo scuro la webcam vede la cornice bianca
intera (bordo esterno e interno) e riconosce lo schermo prima e con più certezza."""
from tkinter import ttk

BG, FIELD = "#1e1e1e", "#141414"                          # sfondo dei pannelli, sfondo di elenchi e caselle di testo
HOVER, ON = "#383838", "#1f4e79"                          # sotto il mirino, acceso o selezionato
TEXT, DIM, OFF = "#e8e8e8", "#9a9a9a", "#5a5a5a"          # testo, testo secondario, comandi spenti
ICON, ACCENT, LINE = "#d0d0d0", "#5cb0ff", "#3c3c3c"      # icone, numeri e contorni in evidenza, linee
KEY, TIP = "#303030", "#2b2b2b"                           # tasti disegnati, suggerimenti


def apply(root):
    """Da chiamare prima di creare gli elementi della finestra."""
    for cls in ("Canvas", "Frame", "Label"):
        root.option_add(f"*{cls}.background", BG)
    root.option_add("*Label.foreground", TEXT)
    for key, value in (("background", FIELD), ("foreground", TEXT), ("insertBackground", TEXT), ("selectBackground", ON),
                       ("selectForeground", TEXT)):
        root.option_add(f"*Text.{key}", value)
        root.option_add(f"*Entry.{key}", value)
    s = ttk.Style(root)
    s.theme_use("clam")                                   # i temi di Windows non permettono di cambiare i colori
    s.configure(".", background=BG, foreground=TEXT, fieldbackground=FIELD, troughcolor=FIELD, bordercolor=LINE,
                lightcolor=BG, darkcolor=BG, focuscolor=BG, selectbackground=ON, selectforeground=TEXT, arrowcolor=ICON)
    s.map(".", foreground=[("disabled", OFF)])
    s.configure("TSeparator", background=LINE)
    s.configure("TNotebook", background=BG, bordercolor=LINE, tabmargins=0)
    s.configure("TNotebook.Tab", background=BG, foreground=DIM, bordercolor=LINE, lightcolor=BG)
    s.map("TNotebook.Tab", background=[("selected", KEY), ("active", HOVER)], foreground=[("selected", TEXT)],
          lightcolor=[("selected", KEY)], padding=[], expand=[])
    s.configure("TButton", background=KEY, lightcolor=KEY, darkcolor=KEY)
    s.map("TButton", background=[("active", HOVER)])
    s.configure("TCheckbutton", indicatorbackground=FIELD, indicatorforeground=TEXT, indicatorsize=18)
    s.map("TCheckbutton", background=[("active", HOVER)], indicatorbackground=[("selected", ON)])
    s.configure("TLabelframe", bordercolor=LINE)
    s.configure("TLabelframe.Label", foreground=DIM)
    s.configure("TScrollbar", background=OFF, lightcolor=OFF, darkcolor=OFF, gripcount=0, arrowsize=16)
    s.map("TScrollbar", background=[("disabled", BG), ("active", DIM)], arrowcolor=[("disabled", OFF)])
    s.configure("Treeview", background=FIELD, foreground=TEXT, fieldbackground=FIELD, bordercolor=LINE)
    s.map("Treeview", background=[("selected", ON)], foreground=[("selected", TEXT)])
    s.configure("Treeview.Heading", background=KEY, foreground=TEXT, bordercolor=LINE, lightcolor=KEY, relief="flat")
    s.map("Treeview.Heading", background=[("active", HOVER)])
