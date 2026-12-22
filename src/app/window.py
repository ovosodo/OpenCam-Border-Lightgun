"""Finestra di controllo: barra dei comandi in alto, anteprima webcam e stato a sinistra, giochi MAME (lista o griglia)
e log a destra.
Ogni elemento ha un tooltip. Chiudendo la finestra l'app resta nella tray."""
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

OUTLINE = 3                               # contorno nero tra la cornice bianca e l'interfaccia, in pixel
TILE_MIN, TILE_MAX, TILE_STEP = 110, 310, 40            # lato dei riquadri nella vista Griglia
PLAYED_S = 10                             # secondi di gioco dopo i quali un gioco conta come giocato
COLORS = {"bordo": "#2e9e44", "sensor bar": "#d9a400", "perso": "#c62828", "pausa": "#808080",
          "inattivo": "#808080", "avvio": "#808080", "errore": "#c62828", "webcam": "#c62828"}
STATUS_TEXT = {"bordo": "Mira agganciata al bordo", "sensor bar": "Mira dalla sola sensor bar",
               "perso": "Bordo non visto", "pausa": "In pausa: grilletto premuto a lungo per riprendere", "inattivo": "In attesa: punta la pistola verso lo schermo",
               "avvio": "Avvio...", "errore": "Errore",
               "webcam": "Webcam non collegata: riparte da sola appena torna"}


class _QueueHandler(logging.Handler):
    """Manda i messaggi del log alla scheda "Log" della finestra (thread-safe tramite coda)."""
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
        # schermo intero su sfondo nero: l'interfaccia sta dentro la cornice bianca, con un sottile contorno nero
        root.configure(bg="black")
        root.attributes("-fullscreen", True)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.on_quit = None                       # impostato dall'avvio: chiude tutto il programma
        self.want_show = False
        self.calls = queue.Queue()                # funzioni da eseguire nel thread della finestra
        self.scanning, self.downloader = False, None
        self.launched = -10.0                     # istante dell'ultimo avvio richiesto
        self.counted = None                       # ultimo avvio gia' messo negli ultimi giocati
        self._build()
        if mame_ok(cfg) or emulators.list_games(cfg):
            self._open_games()
        else:                                     # primo avvio: chiede dove si trova MAME
            self.root.after(300, self.change_mame)
        self._tick()

    # ---------- costruzione
    def _build(self):
        ui = self.cfg.setdefault("app", {})
        view = ui.get("view", "list")
        tile = self.tile = max(TILE_MIN, min(TILE_MAX, int(ui.get("tile", 160))))
        theme.apply(self.root)
        style = ttk.Style(self.root)
        style.configure("TNotebook.Tab", font=("Segoe UI", 12), padding=(28, 9))     # linguette grandi per la pistola
        style.configure("Big.TButton", font=("Segoe UI", 12), padding=(20, 10))
        style.configure("Big.TCheckbutton", font=("Segoe UI", 12), padding=(10, 10))
        for cls in ("TButton", "TCheckbutton", "TNotebook"):                         # la barra spaziatrice è il grilletto:
            self.root.unbind_class(cls, "<space>")                                   # non deve premere anche i pulsanti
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
        nb.add(self.panel, text="Giochi")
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
        bar.button("folder", "Cartella", "Scegli le cartelle di MAME e degli altri emulatori. Vengono ricordate per i prossimi "
                   "avvii.", self.change_folder)
        bar.button("refresh", "Scansiona", "Scansione manuale: rilegge tutta la cartella ROM e chiede di nuovo a MAME i nomi dei "
                   "giochi. All'apertura avviene da sola, solo se ci sono file in piu' o in meno.",
                   lambda: self._scan(full=True))
        self.b_covers = bar.button("picture", "Anteprime", "Cerca online e scarica le anteprime mancanti nella cartella "
                                   "copertine. Evidenziato = in corso; un altro clic ferma. Fonti: Arcade Database di "
                                   "motoschifo (adb.arcadeitalia.net) e libretro-thumbnails (GitHub); vengono inviati solo i "
                                   "nomi delle ROM.",
                                   self._toggle_covers)
        bar.button("play", "Avvia", "Avvia il gioco selezionato nel suo emulatore, con tutti i parametri giusti.", self.launch)
        bar.separator()
        bar.button("pause", "Pausa", "Ferma mouse e grilletto: il computer torna normale. Evidenziato = in pausa. "
                   "Per riprendere con la pistola: punta lo schermo e tieni premuto il grilletto. Anche il tasto "
                   "Pausa/Interr la attiva e disattiva.",
                   lambda: send("pause", self.v_pause.get()), self.v_pause)
        bar.button("sensor", "Sensor bar", "Evidenziato = sensor bar in uso: servono tre semafori verdi. Spento = si gioca senza, "
                   "basta la cornice bianca, e il suo semaforo sparisce. La scelta resta per i prossimi avvii.",
                   lambda: send("no_sensor", not self.v_sensor.get()), self.v_sensor)
        bar.button("hint", "Hint", "Evidenziato = nei giochi con comandi particolari i pulsanti della pistola sono scritti, in inglese, "
                   "in alto a sinistra accanto all'immagine. Un altro clic li nasconde. La scelta resta per i prossimi avvii.",
                   self._toggle_hints, self.v_hints)
        bar.separator()
        bar.button("exposure", "Esposizione", "Trova l'esposizione migliore della webcam. Inquadra tutto il monitor e tienila "
                   "ferma ~15 secondi.", lambda: send("sweep"))
        bar.button("save", "Salva", "Salva formato webcam, esposizione e calibrazione della sensor bar per i prossimi avvii.",
                   lambda: send("save"))
        bar.button("log", "File log", "Apre la cartella con i log e le immagini salvate, utili per la diagnosi.",
                   lambda: os.startfile(str(ROOT / "logs")))
        bar.separator()
        self.b_list = bar.button("list", "Lista", "Mostra i giochi in tabella: titolo e nome della ROM.",
                                 lambda: self._set_view("list"))
        self.b_grid = bar.button("grid", "Griglia", "Mostra i giochi a riquadri, con la copertina se presente.",
                                 lambda: self._set_view("grid"))
        self.zoom = [bar.button("smaller", "Piccoli", "Riquadri più piccoli nella vista Griglia.",
                                lambda: self._zoom(-TILE_STEP)),
                     bar.button("bigger", "Grandi", "Riquadri più grandi nella vista Griglia.",
                                lambda: self._zoom(TILE_STEP))]
        bar.button("close", "Chiudi", "Chiude il programma o lo riduce nella barra vicino all'orologio (viene chiesto).",
                   self.on_close, side="right")
        bar.button("minimize", "Riduci", "Riduce la finestra nella barra delle applicazioni; la pistola resta attiva.",
                   self.root.iconify, side="right")
        bar.search(self.v_search, "Cerca...", "Mostra solo i giochi che contengono il testo nel titolo o nel nome della ROM. "
                   "Un colpo apre la tastiera a schermo. Esc = cancella la ricerca.",
                   self._show_keyboard, lambda: self.engine.snapshot()[0]["control"])
        self.v_search.trace_add("write", lambda *_: self.panel.set_query(self.v_search.get()))

    def _build_status(self, left):
        self.preview = ttk.Label(left)
        self.preview.grid(row=0, column=0, columnspan=2)
        ToolTip(self.preview, "Immagine della webcam. Verde: bordo trovato (esterno); azzurro: bordo interno; "
                              "viola: LED della sensor bar; croce rossa: centro della webcam = punto mirato.")
        self.dot = tk.Canvas(left, width=18, height=18, highlightthickness=0)
        self.dot.grid(row=2, column=0, sticky="w", pady=(12, 0))
        self.dot_item = self.dot.create_oval(2, 2, 16, 16, fill="#808080", outline="")
        self.status = ttk.Label(left, text="Avvio...", wraplength=PREVIEW_W - 30, font=("Segoe UI", 11, "bold"))
        self.status.grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(12, 0))
        for w in (self.dot, self.status):
            ToolTip(w, "Stato: verde = mira dal bordo, giallo = mira dalla sola sensor bar, rosso = bordo perso, "
                       "grigio = in pausa o pistola non puntata sullo schermo. Se la webcam si scollega, l'app la riaggancia "
                       "da sola quando la ricolleghi.")
        self.lights = LightsView(left)
        self.lights.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.details = ttk.Label(left, text="", justify="left", wraplength=PREVIEW_W)
        self.details.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ToolTip(self.details, "Dettagli: fotogrammi al secondo della webcam, tempo di calcolo, sensor bar, "
                              "programma in primo piano, esposizione, motivo dell'ultimo rilevamento.")
        self.mame_label = ttk.Label(left, text="", foreground=theme.DIM, wraplength=PREVIEW_W)
        self.mame_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ToolTip(self.mame_label, "Cartella di MAME in uso: i giochi vengono letti dalla sua sottocartella roms.")
        self.job = ttk.Label(left, text="", foreground=theme.ACCENT, wraplength=PREVIEW_W)
        self.job.grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ToolTip(self.job, "Avanzamento e risultato della scansione dei giochi e del download delle anteprime, e avviso se un "
                          "gioco non parte.")
        keys = ttk.LabelFrame(left, text=" Tasti di gioco ", padding=(10, 4, 10, 8))
        keys.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        tip = ("Nella pistola ci sono i tre pulsanti di un mouse: sinistro, destro e centrale (la rotella premuta). Dentro i giochi "
               "avviati da qui fanno quello che e' scritto accanto; il centrale premuto breve da' moneta e Start insieme, tenuto "
               "1,5 secondi esce dal gioco. Vale per qualsiasi mouse collegato. I tasti della tastiera restano validi, anche quelli "
               "normali di MAME (5 = moneta, 1 = Start). Nei giochi SNES e NES la moneta non serve. In Operation Thunderbolt "
               "e Shien's Revenge lo Start mette in pausa; nei giochi NES V scorre anche le voci dei menu. "
               "Nei giochi Dreamcast la moneta non serve: X è il pulsante B. "
               "Nei giochi PlayStation Z e X sono i pulsanti A e B della pistola, C li preme insieme; in Time Crisis V è il pedale. "
               "In Resident Evil Survivor il pulsante destro cammina se miri al centro e gira se miri verso un lato.")
        for col, head in enumerate(("Tastiera", "Pistola", "Azione")):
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

    # ---------- vista dei giochi (ricordata in config/local.json)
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

    # ---------- tastiera a schermo per la ricerca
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
        ToolTip(scroll, "Scorre i messaggi del log (funziona anche la rotella del mouse).")
        ToolTip(self.log_text, "Messaggi del programma in tempo reale (stato ogni 2 secondi, eventi, errori). "
                               "Gli stessi messaggi sono salvati in logs\\latest.log.")
        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(4, 0))
        self.v_follow = tk.BooleanVar(value=True)
        w = ttk.Checkbutton(bar, text="Segui gli ultimi messaggi", style="Big.TCheckbutton", variable=self.v_follow)
        w.pack(side="left")
        ToolTip(w, "Se attivo, il testo scorre da solo fino all'ultimo messaggio.")
        w = ttk.Button(bar, text="Copia tutto", style="Big.TButton", command=self._copy_log)
        w.pack(side="left", padx=6)
        ToolTip(w, "Copia tutto il testo del log negli appunti (per incollarlo in una chat o in un file).")
        w = ttk.Button(bar, text="Svuota", style="Big.TButton", command=lambda: self._set_log(""))
        w.pack(side="left")
        ToolTip(w, "Pulisce la schermata (il file logs\\latest.log non viene toccato).")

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
        excess = int(t.index("end-1c").split(".")[0]) - 3000          # tiene le ultime 3000 righe
        if excess > 0:
            t.delete("1.0", f"{excess}.0")
        t.configure(state="disabled")
        if self.v_follow.get():
            t.see("end")

    # ---------- giochi
    def _open_games(self):
        """Apertura: elenco salvato, subito. Scansione solo se nella cartella ci sono file in piu' o in meno."""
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
        self.job.configure(text="scansione della cartella ROM...")
        if not self.panel.games:
            self.panel.show_message("scansione della cartella ROM...")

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
            self.job.configure(text="scansione non riuscita: vedi la scheda Log")
            return
        before = {g[0] for g in self.panel.games if emulators.split(g[0])[0] is None}
        now = {g[0] for g in games}
        change = f" (+{len(now - before)} / -{len(before - now)})" if before and before != now else ""
        self.job.configure(text=f"scansione completata: {len(games)} giochi{change}")
        self._fill_games(games)

    def _fill_games(self, games):
        """Giochi di MAME piu' quelli degli altri emulatori, letti ogni volta dalle loro cartelle."""
        games = list(games) + emulators.list_games(self.cfg)
        if games:
            self.panel.set_games(games)
        else:
            self.panel.show_message("nessun gioco trovato nella cartella roms di MAME")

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
        """Esegue qui, nel thread della finestra, gli aggiornamenti chiesti dai lavori in sottofondo."""
        while not self.calls.empty():
            self.calls.get_nowait()()

    def change_folder(self):
        """Chiede di quale sistema cambiare la cartella."""
        options = [("folder", emulators.MAME, "Cartella dove si trova mame.exe.", self.change_mame)]
        options += [("system", s["label"], f"Cartella con {s['program']} e la sottocartella ROMS.", lambda k=k: self._change_emulator(k))
                    for k, s in emulators.SYSTEMS.items()]
        BigDialog(self.root, "Cartella di quale sistema?", options + [("back", "Annulla", "Non cambia nulla.", None)])

    def _change_emulator(self, key):
        if choose_emulator_folder(self.root, self.cfg, key):
            self._fill_games([g for g in self.panel.games if emulators.split(g[0])[0] is None])

    def change_mame(self):
        if choose_mame_folder(self.root, self.cfg):
            self._scan(full=True)
        elif not mame_ok(self.cfg):
            self.panel.show_message("MAME non impostato: premi 'Cartella'")

    def launch(self):
        rom, game = self.panel.selected(), self.engine.game
        if game is not None and game[1].poll() is None:
            self.job.configure(text="un gioco è già aperto: chiudilo prima di avviarne un altro")
        elif rom and time.perf_counter() - self.launched > 2:      # niente doppio avvio se il colpo si ripete
            self.launched = time.perf_counter()
            self._hide_keyboard()
            self.engine.send("launch", rom)

    def _watch_game(self):
        """Gioco avviato: dopo qualche secondo entra negli ultimi giocati; se MAME si chiude con errore lo dice."""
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
            if other:                             # chiuso l'emulatore si torna qui
                self.want_show = True
            if code != 0:
                text = f"{self.panel.title(rom)}: l'emulatore si è chiuso con un errore" if other else \
                    mame_error(rom, self.panel.title(rom))
                self.job.configure(text=text)
                logging.getLogger("opencam").warning(text)

    # ---------- aggiornamento periodico
    def _tick(self):
        st, prev = self.engine.snapshot()
        color = COLORS.get(st["status"], "#808080")
        self.dot.itemconfigure(self.dot_item, fill=color)
        self.status.configure(text=st["busy"] or STATUS_TEXT.get(st["status"], st["status"]))
        self.details.configure(text=(
            f"webcam {st['fps']:.0f} fps | calcolo {st['proc_ms']:.0f} ms | validi {st['valid_pct']}%\n"
            + ("sensor bar: non usata\n" if st["no_sensor"] else
               f"sensor bar: {'LED visti' if st['pair'] else 'LED non visti'}, "
               f"{'calibrata' if st['calib'] else 'non calibrata'}\n") +
            f"in primo piano: {st['focus_app'] or '-'} | esposizione {st['exposure']}\n"
            f"{st['reason']}"))
        self.lights.show(st["lights"], st["control"], st["paused"])
        self.v_pause.set(st["paused"])
        self.v_sensor.set(not st["no_sensor"])
        self._drain_log()
        self._run_calls()
        self._watch_game()
        exe = self.cfg["mame"].get("exe") or ""
        self.mame_label.configure(text=("MAME: " + exe) if exe else "MAME non impostato")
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
        BigDialog(self.root, "Chiudere OpenCam Lightgun?", (
            ("close", "Chiudi", "Chiude il programma: la pistola non comanda più il mouse.", self.on_quit),
            ("minimize", "Riduci", "Nasconde la finestra nella barra vicino all'orologio; la pistola resta attiva.", self.hide),
            ("back", "Annulla", "Resta nel programma.", None)))

    def hide(self):
        self.root.withdraw()
