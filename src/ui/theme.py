"""Dark theme: all interface colours. It is not just looks: with a dark background the webcam sees the whole white
border (outer and inner edge) and recognises the screen sooner and with more certainty."""
from tkinter import ttk

BG, FIELD = "#1e1e1e", "#141414"                          # panel background, background of lists and text boxes
HOVER, ON = "#383838", "#1f4e79"                          # under the crosshair, on or selected
TEXT, DIM, OFF = "#e8e8e8", "#9a9a9a", "#5a5a5a"          # text, secondary text, disabled commands
ICON, ACCENT, LINE = "#d0d0d0", "#5cb0ff", "#3c3c3c"      # icons, highlighted numbers and outlines, lines
KEY, TIP = "#303030", "#2b2b2b"                           # drawn keys, tooltips


def apply(root):
    """Call before creating the window elements."""
    for cls in ("Canvas", "Frame", "Label"):
        root.option_add(f"*{cls}.background", BG)
    root.option_add("*Label.foreground", TEXT)
    for key, value in (("background", FIELD), ("foreground", TEXT), ("insertBackground", TEXT), ("selectBackground", ON),
                       ("selectForeground", TEXT)):
        root.option_add(f"*Text.{key}", value)
        root.option_add(f"*Entry.{key}", value)
    s = ttk.Style(root)
    s.theme_use("clam")                                   # Windows themes do not allow changing the colours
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
