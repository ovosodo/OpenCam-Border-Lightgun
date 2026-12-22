"""Control window: command bar at the top, webcam preview and status on the left, MAME games (list or grid)
and log on the right.
Every element has a tooltip. Closing the window keeps the app in the tray."""
import logging
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

from app import emulators
from app.cover_download import CoverDownloader
from app.engine import PREVIEW_W
from app.game_keys import KEYS_TEXT
from app.games import saved_games, scan_games
from app.games_panel import GamesPanel
from app.mame_launcher import mame_error
from app.mame_setup import choose_emulator_folder, choose_mame_folder, mame_ok
from core.config import ROOT, save_local_keys
from ui import theme
from ui.button_test import ButtonTest
from ui.big_dialog import BigDialog
from ui.lights_view import LightsView
from ui.screen_keyboard import ScreenKeyboard
from ui.toolbar import Toolbar
from ui.tooltip import ToolTip

OUTLINE = 3                               # black outline between the white border and the interface, in pixels
TILE_MIN, TILE_MAX, TILE_STEP = 110, 310, 40            # tile side in the Grid view
PLAYED_S = 10                             # seconds of play after which a game counts as played
COLORS = {"border": "#2e9e44", "sensor bar": "#d9a400", "lost": "#c62828", "paused": "#808080",
          "idle": "#808080", "starting": "#808080", "error": "#c62828", "webcam": "#c62828"}
STATUS_TEXT = {"border": "Aim locked on the border", "sensor bar": "Aim from the sensor bar alone",
               "lost": "Border not seen", "paused": "Paused: hold the trigger to resume", "idle": "Waiting: point the gun at the screen",
               "starting": "Starting...", "error": "Error",
               "webcam": "Webcam not connected: restarts by itself as soon as it is back"}


class _QueueHandler(logging.Handler):
    """Sends the log messages to the "Log" tab of the window (thread-safe through a queue)."""
    def __init__(self, q):
        super().__init__()
        self.q = q
        self.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S"))

    def emit(self, record):
        self.q.put(self.format(record))


class ControlWindow:
    def __init__(self, root, engine, cfg):
        self.root, self.engine, self.cfg = root, engine, cfg
        root.title("OpenCam Lightgun")
        # full screen on a black background: the interface sits inside the white border, with a thin black outline
        root.configure(bg="black")
        root.attributes("-fullscreen", True)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.on_quit = None                       # set at start-up: closes the whole program
        self.want_show = False
        self.calls = queue.Queue()                # functions to run in the window thread
        self.scanning, self.downloader = False, None
        self.launched = -10.0                     # time of the last requested start
        self.counted = None                       # last start already added to the recently played
        self._build()
        if mame_ok(cfg) or emulators.list_games(cfg):
            self._open_games()
        else:                                     # first start: asks where MAME is
            self.root.after(300, self.change_mame)
        self._tick()

    # ---------- construction
    def _build(self):
        ui = self.cfg.setdefault("app", {})
        view = ui.get("view", "list")
        tile = self.tile = max(TILE_MIN, min(TILE_MAX, int(ui.get("tile", 160))))
        theme.apply(self.root)
        style = ttk.Style(self.root)
        style.configure("TNotebook.Tab", font=("Segoe UI", 12), padding=(28, 9))     # large tabs for the gun
        style.configure("Big.TButton", font=("Segoe UI", 12), padding=(20, 10))
        style.configure("Big.TCheckbutton", font=("Segoe UI", 12), padding=(10, 10))
        for cls in ("TButton", "TCheckbutton", "TNotebook"):                         # the space bar is the trigger:
            self.root.unbind_class(cls, "<space>")                                   # it must not also press the buttons
            self.root.unbind_class(cls, "<Key-space>")
        b = self.cfg["border"]
        inset = int(b["margin"]) + int(b["thickness"]) + OUTLINE
        frame = ttk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=inset, pady=inset)
        bar = Toolbar(frame)
        bar.pack(fill="x")
        ttk.Separator(frame).pack(fill="x")
        self.v_search = tk.StringVar()
        self.keyboard = ScreenKeyboard(frame, self.v_search, self._hide_keyboard)
        body = self.body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, padding=8)
        left.pack(side="left", fill="y")
        nb = ttk.Notebook(body)
        nb.pack(side="left", fill="both", expand=True)
        self.panel = GamesPanel(nb, self.launch, view, tile)
        logtab = ttk.Frame(nb, padding=6)
        nb.add(self.panel, text="Games")
        nb.add(logtab, text="Log")
        self._build_log(logtab)
        self._build_status(left)
        self._build_toolbar(bar)
        self._set_view(self.panel.view, save=False)

    def _build_toolbar(self, bar):
        self.v_pause = tk.BooleanVar()
        self.v_sensor = tk.BooleanVar()
        self.v_hints = tk.BooleanVar(value=self.cfg["game"].get("hints", True))
        send = self.engine.send
        bar.button("folder", "Folder", "Choose the folders of MAME and of the other emulators. They are remembered for the next "
                   "starts.", self.change_folder)
        bar.button("refresh", "Scan", "Manual scan: rereads the whole ROM folder and asks MAME again for the game "
                   "names. On opening it happens by itself, only if files were added or removed.",
                   lambda: self._scan(full=True))
        self.b_covers = bar.button("picture", "Covers", "Searches online and downloads the missing previews into the "
                                   "covers folder. Highlighted = in progress; another click stops it. Sources: Arcade Database by "
                                   "motoschifo (adb.arcadeitalia.net) and libretro-thumbnails (GitHub); only the ROM names "
                                   "are sent.",
                                   self._toggle_covers)
        bar.button("play", "Start", "Starts the selected game in its emulator, with all the right parameters.", self.launch)
        bar.separator()
        bar.button("pause", "Pause", "Stops mouse and trigger: the computer is back to normal. Highlighted = paused. "
                   "To resume with the gun: point at the screen and hold the trigger. The Pause/Break "
                   "key also turns it on and off.",
                   lambda: send("pause", self.v_pause.get()), self.v_pause)
        bar.button("sensor", "Sensor bar", "Highlighted = sensor bar in use: three green lights are needed. Off = play without it, "
                   "the white border is enough, and its light disappears. The choice is kept for the next starts.",
                   lambda: send("no_sensor", not self.v_sensor.get()), self.v_sensor)
        bar.button("hint", "Hint", "Highlighted = in games with special controls the gun buttons are written, in English, "
                   "at the top left next to the picture. Another click hides them. The choice is kept for the next starts.",
                   self._toggle_hints, self.v_hints)
        bar.separator()
        bar.button("exposure", "Exposure", "Finds the best webcam exposure. Frame the whole monitor and hold it "
                   "still for ~15 seconds.", lambda: send("sweep"))
        bar.button("save", "Save", "Saves webcam format, exposure and sensor bar calibration for the next starts.",
                   lambda: send("save"))
        bar.button("log", "Log files", "Opens the folder with the logs and the saved images, useful for diagnosis.",
                   lambda: os.startfile(str(ROOT / "logs")))
        bar.separator()
        self.b_list = bar.button("list", "List", "Shows the games in a table: title and ROM name.",
                                 lambda: self._set_view("list"))
        self.b_grid = bar.button("grid", "Grid", "Shows the games as tiles, with the cover if present.",
                                 lambda: self._set_view("grid"))
        self.zoom = [bar.button("smaller", "Smaller", "Smaller tiles in the Grid view.",
                                lambda: self._zoom(-TILE_STEP)),
                     bar.button("bigger", "Larger", "Larger tiles in the Grid view.",
                                lambda: self._zoom(TILE_STEP))]
        bar.button("close", "Close", "Closes the program or minimises it to the area next to the clock (you are asked).",
                   self.on_close, side="right")
        bar.button("minimize", "Minimise", "Minimises the window to the taskbar; the gun stays active.",
                   self.root.iconify, side="right")
        bar.search(self.v_search, "Search...", "Shows only the games containing the text in the title or in the ROM name. "
                   "A shot opens the on-screen keyboard. Esc = clears the search.",
                   self._show_keyboard, lambda: self.engine.snapshot()[0]["control"])
        self.v_search.trace_add("write", lambda *_: self.panel.set_query(self.v_search.get()))

    def _build_status(self, left):
        self.preview = ttk.Label(left)
        self.preview.grid(row=0, column=0, columnspan=2)
        ToolTip(self.preview, "Webcam image. Green: border found (outer edge); light blue: inner edge; "
                              "purple: sensor bar LEDs; red cross: webcam centre = aim point.")
        self.dot = tk.Canvas(left, width=18, height=18, highlightthickness=0)
        self.dot.grid(row=2, column=0, sticky="w", pady=(12, 0))
        self.dot_item = self.dot.create_oval(2, 2, 16, 16, fill="#808080", outline="")
        self.status = ttk.Label(left, text="Starting...", wraplength=PREVIEW_W - 30, font=("Segoe UI", 11, "bold"))
        self.status.grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(12, 0))
        for w in (self.dot, self.status):
            ToolTip(w, "Status: green = aim from the border, yellow = aim from the sensor bar alone, red = border lost, "
                       "grey = paused or gun not pointed at the screen. If the webcam is disconnected, the app reconnects it "
                       "by itself when you plug it back in.")
        self.lights = LightsView(left)
        self.lights.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.details = ttk.Label(left, text="", justify="left", wraplength=PREVIEW_W)
        self.details.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ToolTip(self.details, "Details: webcam frames per second, processing time, sensor bar, "
                              "foreground program, exposure, reason of the last detection.")
        self.mame_label = ttk.Label(left, text="", foreground=theme.DIM, wraplength=PREVIEW_W)
        self.mame_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ToolTip(self.mame_label, "MAME folder in use: the games are read from its roms subfolder.")
        self.job = ttk.Label(left, text="", foreground=theme.ACCENT, wraplength=PREVIEW_W)
        self.job.grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ToolTip(self.job, "Progress and result of the game scan and of the preview download, and a warning if a "
                          "game does not start.")
        keys = ttk.LabelFrame(left, text=" Game keys ", padding=(10, 4, 10, 8))
        keys.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        tip = ("The gun holds the three buttons of a mouse: left, right and middle (the pressed wheel). Inside the games "
               "started from here they do what is written next to them; a short middle press gives coin and Start together, held "
               "1.5 seconds it quits the game. It works with any connected mouse. The keyboard keys still work, also the "
               "normal MAME ones (5 = coin, 1 = Start). In SNES and NES games no coin is needed. In Operation Thunderbolt "
               "and Shien's Revenge Start pauses; in NES games V also scrolls the menu items. "
               "In Dreamcast games no coin is needed: X is the B button. "
               "In PlayStation games Z and X are the A and B buttons of the gun, C presses both; in Time Crisis V is the pedal. "
               "In Resident Evil Survivor the right button walks if you aim at the centre and turns if you aim towards a side.")
        for col, head in enumerate(("Keyboard", "Gun", "Action")):
            ttk.Label(keys, text=head, foreground=theme.DIM).grid(row=0, column=col, sticky="w", padx=(0 if col == 0 else 10, 0))
        for row, (key, button, what) in enumerate(KEYS_TEXT, 1):
            cap = tk.Label(keys, text=key, font=("Segoe UI", 11, "bold"), bg=theme.KEY, relief="groove", width=7, pady=2)
            cap.grid(row=row, column=0, pady=2)
            gun = ttk.Label(keys, text=button, font=("Segoe UI", 11, "bold"))
            gun.grid(row=row, column=1, sticky="w", padx=(10, 0))
            text = ttk.Label(keys, text=what, font=("Segoe UI", 11))
            text.grid(row=row, column=2, sticky="w", padx=(10, 0))
            for w in (cap, gun, text):
                ToolTip(w, tip)
        ButtonTest(left).grid(row=7, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        left.columnconfigure(1, weight=1, minsize=PREVIEW_W - 18)

    # ---------- game view (remembered in config/local.json)
    def _set_view(self, view, save=True):
        self.panel.set_view(view)
        self.b_list.set_on(view == "list")
        self.b_grid.set_on(view == "grid")
        self._update_zoom()
        if save:
            self._save_ui(view=view)

    def _zoom(self, step):
        self.tile = max(TILE_MIN, min(TILE_MAX, self.tile + step))
        self.panel.set_tile(self.tile)
        self._update_zoom()
        self._save_ui(tile=self.tile)

    def _update_zoom(self):
        grid = self.panel.view == "grid"
        self.zoom[0].set_enabled(grid and self.tile > TILE_MIN)
        self.zoom[1].set_enabled(grid and self.tile < TILE_MAX)

    # ---------- on-screen keyboard for the search
    def _show_keyboard(self):
        self.keyboard.pack(fill="x", before=self.body)

    def _hide_keyboard(self):
        self.keyboard.pack_forget()

    def _save_ui(self, **values):
        self.cfg["app"].update(values)
        save_local_keys({"app": values})

    def _build_log(self, tab):
        self.log_q = queue.Queue()
        logging.getLogger("opencam").addHandler(_QueueHandler(self.log_q))
        box = ttk.Frame(tab)
        box.pack(fill="both", expand=True)
        self.log_text = tk.Text(box, height=10, width=60, state="disabled", font=("Consolas", 9), relief="flat")
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)
        ToolTip(scroll, "Scrolls the log messages (the mouse wheel works too).")
        ToolTip(self.log_text, "Program messages in real time (status every 2 seconds, events, errors). "
                               "The same messages are saved in logs\\latest.log.")
        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(4, 0))
        self.v_follow = tk.BooleanVar(value=True)
        w = ttk.Checkbutton(bar, text="Follow the latest messages", style="Big.TCheckbutton", variable=self.v_follow)
        w.pack(side="left")
        ToolTip(w, "When on, the text scrolls by itself to the last message.")
        w = ttk.Button(bar, text="Copy all", style="Big.TButton", command=self._copy_log)
        w.pack(side="left", padx=6)
        ToolTip(w, "Copies the whole log text to the clipboard (to paste it into a chat or a file).")
        w = ttk.Button(bar, text="Clear", style="Big.TButton", command=lambda: self._set_log(""))
        w.pack(side="left")
        ToolTip(w, "Clears the view (the file logs\\latest.log is not touched).")

    def _set_log(self, text):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", text)
        self.log_text.configure(state="disabled")

    def _copy_log(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log_text.get("1.0", "end"))

    def _drain_log(self):
        lines = []
        try:
            while True:
                lines.append(self.log_q.get_nowait())
        except queue.Empty:
            pass
        if not lines:
            return
        t = self.log_text
        t.configure(state="normal")
        t.insert("end", "\n".join(lines) + "\n")
        excess = int(t.index("end-1c").split(".")[0]) - 3000          # keeps the last 3000 lines
        if excess > 0:
            t.delete("1.0", f"{excess}.0")
        t.configure(state="disabled")
        if self.v_follow.get():
            t.see("end")

    # ---------- games
    def _open_games(self):
        """Opening: saved list, right away. Scan only if files were added to or removed from the folder."""
        games = saved_games(self.cfg)
        if games is None:
            self._scan()
        else:
            self._fill_games(games)

    def _scan(self, full=False):
        if self.scanning:
            return
        if not mame_ok(self.cfg):
            self._fill_games([])
            return
        self.scanning = True
        self.job.configure(text="scanning the ROM folder...")
        if not self.panel.games:
            self.panel.show_message("scanning the ROM folder...")

        def work():
            games = None
            try:
                games = scan_games(self.cfg, full)
            finally:
                self.calls.put(lambda: self._scan_done(games))
        threading.Thread(target=work, daemon=True).start()

    def _scan_done(self, games):
        self.scanning = False
        if games is None:
            self.job.configure(text="scan failed: see the Log tab")
            return
        before = {g[0] for g in self.panel.games if emulators.split(g[0])[0] is None}
        now = {g[0] for g in games}
        change = f" (+{len(now - before)} / -{len(before - now)})" if before and before != now else ""
        self.job.configure(text=f"scan completed: {len(games)} games{change}")
        self._fill_games(games)

    def _fill_games(self, games):
        """MAME games plus those of the other emulators, read each time from their folders."""
        games = list(games) + emulators.list_games(self.cfg)
        if games:
            self.panel.set_games(games)
        else:
            self.panel.show_message("no games found in the MAME roms folder")

    def _toggle_hints(self):
        self.cfg["game"]["hints"] = self.v_hints.get()
        save_local_keys({"game": {"hints": self.v_hints.get()}})

    def _toggle_covers(self):
        if self.downloader:
            self.downloader.stop()
        elif self.panel.games:
            post = self.calls.put
            self.downloader = CoverDownloader(
                [g[0] for g in self.panel.games],
                on_progress=lambda text: post(lambda: self.job.configure(text=text)),
                on_cover=lambda rom: post(lambda: self.panel.cover_changed(rom)),
                on_done=lambda text: post(lambda: self._covers_done(text)), log=logging.getLogger("opencam"))
            self.b_covers.set_on(True)
            self.downloader.start()

    def _covers_done(self, text):
        self.downloader = None
        self.b_covers.set_on(False)
        self.job.configure(text=text)

    def _run_calls(self):
        """Runs here, in the window thread, the updates requested by the background jobs."""
        while not self.calls.empty():
            self.calls.get_nowait()()

    def change_folder(self):
        """Asks which system to change the folder of."""
        options = [("folder", emulators.MAME, "Folder where mame.exe is.", self.change_mame)]
        options += [("system", s["label"], f"Folder with {s['program']} and the ROMS subfolder.", lambda k=k: self._change_emulator(k))
                    for k, s in emulators.SYSTEMS.items()]
        BigDialog(self.root, "Folder of which system?", options + [("back", "Cancel", "Changes nothing.", None)])

    def _change_emulator(self, key):
        if choose_emulator_folder(self.root, self.cfg, key):
            self._fill_games([g for g in self.panel.games if emulators.split(g[0])[0] is None])

    def change_mame(self):
        if choose_mame_folder(self.root, self.cfg):
            self._scan(full=True)
        elif not mame_ok(self.cfg):
            self.panel.show_message("MAME not set: press 'Folder'")

    def launch(self):
        rom, game = self.panel.selected(), self.engine.game
        if game is not None and game[1].poll() is None:
            self.job.configure(text="a game is already open: close it before starting another one")
        elif rom and time.perf_counter() - self.launched > 2:      # no double start if the shot repeats
            self.launched = time.perf_counter()
            self._hide_keyboard()
            self.engine.send("launch", rom)

    def _watch_game(self):
        """Game started: after a few seconds it goes into the recently played; if MAME closes with an error it says so."""
        game = self.engine.game
        if game is None:
            return
        rom, proc, started = game
        code = proc.poll()
        if game is not self.counted and (code == 0 or (code is None and time.perf_counter() - started > PLAYED_S)):
            self.counted = game
            self.job.configure(text="")
            self.panel.played(rom)
        if code is not None:
            self.engine.game = None
            other = emulators.split(rom)[0] is not None
            if other:                             # when the emulator closes we come back here
                self.want_show = True
            if code != 0:
                text = f"{self.panel.title(rom)}: the emulator closed with an error" if other else \
                    mame_error(rom, self.panel.title(rom))
                self.job.configure(text=text)
                logging.getLogger("opencam").warning(text)

    # ---------- periodic update
    def _tick(self):
        st, prev = self.engine.snapshot()
        color = COLORS.get(st["status"], "#808080")
        self.dot.itemconfigure(self.dot_item, fill=color)
        self.status.configure(text=st["busy"] or STATUS_TEXT.get(st["status"], st["status"]))
        self.details.configure(text=(
            f"webcam {st['fps']:.0f} fps | processing {st['proc_ms']:.0f} ms | valid {st['valid_pct']}%\n"
            + ("sensor bar: not used\n" if st["no_sensor"] else
               f"sensor bar: {'LEDs seen' if st['pair'] else 'LEDs not seen'}, "
               f"{'calibrated' if st['calib'] else 'not calibrated'}\n") +
            f"foreground: {st['focus_app'] or '-'} | exposure {st['exposure']}\n"
            f"{st['reason']}"))
        self.lights.show(st["lights"], st["control"], st["paused"])
        self.v_pause.set(st["paused"])
        self.v_sensor.set(not st["no_sensor"])
        self._drain_log()
        self._run_calls()
        self._watch_game()
        exe = self.cfg["mame"].get("exe") or ""
        self.mame_label.configure(text=("MAME: " + exe) if exe else "MAME not set")
        if prev is not None:
            img = ImageTk.PhotoImage(Image.fromarray(prev))
            self.preview.configure(image=img)
            self.preview.image = img
        if self.want_show:
            self.want_show = False
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        self.root.after(100, self._tick)

    def on_close(self):
        BigDialog(self.root, "Close OpenCam Lightgun?", (
            ("close", "Close", "Closes the program: the gun no longer controls the mouse.", self.on_quit),
            ("minimize", "Minimise", "Hides the window in the area next to the clock; the gun stays active.", self.hide),
            ("back", "Cancel", "Stays in the program.", None)))

    def hide(self):
        self.root.withdraw()
