# Applicazione OpenCam Lightgun

`OpenCamLightgun.py` (sorgenti: `avvia_app.bat`) / `OpenCamLightgun.exe` (creato con `crea_exe.bat` in `dist\OpenCamLightgun\`).

- **Primo avvio**: chiede la cartella dove si trova `mame.exe`, cerca i giochi nella sua sottocartella `roms` e li
  elenca; la scelta viene ricordata (pulsante "Cartella" per cambiarla).
- **Elenco giochi**: BIOS e schede hardware presenti in `roms` sono nascosti, perché non sono giochi avviabili.
  Vista **Lista** (Titolo | Nome ROM, clic su un'intestazione = ordina) o **Griglia** (riquadri con copertina); il cursore
  cambia la dimensione dei riquadri, "Cerca..." filtra per titolo o nome ROM. Vista e dimensione vengono ricordate.
- **Scansione**: l'elenco viene salvato in `config\games_cache.json` e all'apertura compare subito; MAME viene interrogato solo
  se nella cartella ROM ci sono file in più o in meno (e solo per quelli nuovi). Pulsante "Scansiona" = rilettura completa.
- **Anteprime**: pulsante "Anteprime" = cerca e scarica quelle mancanti (schermata del titolo; se manca, gioco, locandina o
  insegna) in `copertine\<nome rom>.png`; un altro clic ferma. Fonte: [Arcade Database](https://adb.arcadeitalia.net) di
  motoschifo. Si possono anche aggiungere o sostituire a mano (.png, .jpg, .jpeg, .webp; per sostituirne una va cancellata
  la vecchia). Senza immagine si vede il nome della ROM.
- **Uso**: selezioni il gioco, doppio clic → MAME parte; la pistola comanda il mouse appena i tre
  semafori sono verdi.
- **Cartella completa**: `crea_exe.bat` crea `Dist\OpenCamLightgun\` con exe, librerie, configurazione,
  calibrazione, ReShade e licenze; si può spostare ovunque. Rilanciandolo
  aggiorna il programma e conserva log, impostazioni, elenco e anteprime (l'app va chiusa prima).
- **Una sola copia**: se l'app è già aperta (anche nella tray), riaprirla mostra la finestra esistente.
- **Webcam scollegata**: stato rosso "Webcam non collegata"; l'app riprova ogni 2 secondi e riparte da sola, con lo stesso
  formato e la stessa esposizione. Funziona anche se la webcam manca all'avvio.
- **Icona nella tray**: verde = mira dal bordo, giallo = solo sensor bar, rosso = bordo perso, grigio = pausa o pistola
  non puntata sullo schermo. Menu: mostra finestra, pausa, solo sensor bar, ricerca esposizione, esci.
- **Tre semafori** (`core/lights.py`), in qualsiasi programma e non solo in MAME:
  1. *Webcam*: collegata e vede luce (giallo = vede nero, rosso = scollegata);
  2. *Sensor bar*: vede i due gruppi di LED. Quando è verde l'app accende il **bordo bianco** sullo schermo;
  3. *Monitor*: schermo riconosciuto dal bordo, con i LED al posto giusto (giallo = in verifica).

  Tre verdi per 0,4 s = la pistola comanda il mouse (barra spaziatrice = clic sinistro). Poi lo tiene finché vede lo schermo,
  anche se mirando in basso i LED escono dall'inquadratura; dopo 1 s senza schermo il mouse torna libero e dopo 3 s il bordo
  si spegne. Tasto **Pausa/Interr** = mouse libero subito. Con MAME in primo piano il bordo lo disegna MAME
  (`"app": {"focus_processes": ["mame.exe"]}` = programmi che lo disegnano da soli).
- **Finestra** (a schermo intero su sfondo nero: l'interfaccia sta dentro la cornice bianca, con un sottile contorno nero di 3 px; pulsanti Riduci e Chiudi in alto a destra; chiudendola può restare nella tray), impostata come quella di RPCS3: in alto la barra con cartella MAME,
  scansiona, anteprime, avvia, pausa, sensor bar, ricerca esposizione, salva, file log, vista, dimensione e ricerca; a
  sinistra anteprima webcam (bordo e LED rilevati), i tre semafori e lo stato; a destra le schede Giochi e Log. Gli interruttori attivi sono
  evidenziati in azzurro. Ogni elemento ha un tooltip (i menu della tray di Windows non li supportano).
- **Tutto da pistola**: pulsanti quadrati da 84 px, solo colpi singoli. Giochi: primo colpo = seleziona, secondo colpo (senza fretta) =
  avvia. Pulsanti alti a destra = pagina su/giù (tenendo premuto continua). Un colpo su "Cerca" apre la tastiera a schermo.
  "Piccoli" e "Grandi" cambiano i riquadri. In pausa: punta lo schermo e tieni premuto il grilletto 1,5 s per riprendere.
  Restano finestre di Windows la scelta della cartella di MAME e la cartella dei log.
- **Tasti di gioco provvisori** (`app/game_keys.py`), sotto la mano sinistra: Spazio = sparo, V = ricarica / granata / pedale, C = Start,
  X = moneta, Esc = esci. Si aggiungono a quelli di MAME con un file `-ctrlr` in `mame/ctrlr` (la cartella di MAME non cambia). In vcop2,
  hotd, lethalen, area51, area51mx, maxforce e le2 V fa sparare l'app sul bordo alto dello schermo, anche se la pistola punta altrove.
- **Altri emulatori** (`app/emulators.py`, una scheda per sistema): per ora **SNES con Snes9x**. "Cartella" → SNES = cartella con `snes9x*.exe`
  e la sottocartella `ROMS`. I giochi stanno nello stesso elenco (id `snes/<nome file>`); i pulsanti MAME e SNES mostrano un solo sistema.
  Partono a schermo intero, 4:3, con il mirino sempre visibile; Esc chiude il gioco e torna alla finestra. V = secondo pulsante della
  pistola (Cursor) o ricarica (Lethal Enforcers), C = Start / Pausa. La cornice la disegna l'app nel nero attorno all'immagine.
  Le impostazioni stanno in `emulatori/snes9x.conf`, rifatto a ogni avvio da quello dell'utente, che non viene mai modificato. Con la scala
  intera Snes9x sbaglia la mira in verticale: la corregge `_snes_aim`. Anteprime in `copertine/snes/` da libretro-thumbnails (GitHub).
- **Giochi NES** (`app/nes_mesen.py`): Mesen (CE) 2.2.1, copia e impostazioni nostre in `emulatori/mesen` (quello dell'utente non cambia).
  Zapper su mouse, immagine 4:3 intera (960 righe su 1080), C = Start, V = A + B + Select, X = Select. Mira senza correzioni, fermata a 50 pixel
  dall'alto per non aprire il menu di Mesen.
- **Giochi Dreamcast** (`app/dc_flycast.py`): Flycast 2.7, copia, impostazioni e salvataggi nostri in `emulatori/flycast`. Pistola nella porta 1 con
  VMU, 4:3 a tutta altezza, mirino rosso, C = Start, V = ricarica (sparo fuori schermo), X = pulsante B, frecce = croce direzionale. Mira senza correzioni.
  BIOS cercato accanto a Flycast o in una cartella `BIOS` vicina (anche `BIOS/dc`); se manca, quello interno di Flycast.
- **Giochi PlayStation** (`app/psx_duckstation.py`): DuckStation, copia (circa 180 MB), impostazioni e memory card nostre in `emulatori/duckstation`.
  Pistola scelta per gioco secondo l'archivio di DuckStation: Justifier (Crypt Killer, Die Hard Trilogy, Lethal Enforcers, Project Horned Owl), GunCon per
  gli altri; Galaxian 3 e Moorhen 3 non hanno la pistola e usano il controller. V = sparo fuori schermo (Time Crisis: pulsante A, pedale), C = Start,
  frecce = croce direzionale. GunCon: Z = A, X = B; C preme A+B insieme (calibrazione, pausa) e Start su un controller nella porta 2.
  Resident Evil Survivor: il destro cammina con la mira al centro (sparo fuori schermo) e gira nel 30% di schermo a sinistra (A) o a destra (B):
  `action_key` in `psx_duckstation.py`, chiamata dal motore.
  4:3 a tutta altezza, mirino rosso, mira senza correzioni. Il doppio clic per uscire dallo schermo intero è spento. BIOS `scph*.bin` cercati nella
  cartella `BIOS` vicina.
- **Comandi sullo schermo**: nei giochi con comandi particolari (GunCon, NES, SNES da mouse) sono scritti in inglese in alto a sinistra, nella fascia nera
  accanto all'immagine. Voce `help` della scheda del sistema in `SYSTEMS`, disegno in `BorderOverlay.draw_help`; grigio scuro, così la webcam non
  li scambia per la cornice. Sui monitor 4:3 non c'è spazio e non compaiono.
  Pulsante **Hint** nella barra (`game.hints`, acceso di serie) per mostrarli o nasconderli.
- **Mouse nella pistola** (`app/gun_buttons.py`, `output/mouse_hook.py`, `output/windows_keys.py`): sinistro = sparo, destro = V, centrale breve =
  moneta e Start, centrale 1,5 s = Esc. Solo con un gioco in primo piano; lì i movimenti fisici del mouse sono fermati mentre si mira.
  MAME parte con `-keyboardprovider win32`: con rawinput ignora i tasti simulati. Prova dei pulsanti in `ui/button_test.py`.
- **Log** (`core/session_log.py`): in `logs` restano le ultime 20 sessioni, al massimo 2 MB per file (più la parte precedente in `.1`); le più
  vecchie si cancellano a ogni avvio. `latest.log` è sempre l'ultima.
- **Giochi SNES da mouse** (Operation Thunderbolt, Shien's Revenge; `app/snes_pointer.py`): mouse SNES nella porta 1. Il mouse della console dà
  solo spostamenti, quindi l'app scrive la posizione del puntatore nella memoria del gioco (indirizzi validi solo per Snes9x 1.63 a 64 bit,
  riconosciuto dal file; con un'altra versione il log lo segnala). V = pulsante destro, C = pausa dell'emulatore.
- **Sensor bar** (un solo pulsante acceso/spento, spenta di default, ricordato in `sensor_bar.enabled`): da spenta il suo semaforo sparisce e bastano i semafori webcam e monitor. La cornice si accende quando la
  webcam vede luce. Monitor verde con la cornice intera, oppure con il solo contorno se per 1 s ha la forma dello schermo in prospettiva
  (`looks_like_screen` in `core/geometry.py`). "Solo sensor bar" (mira dai soli LED) resta nel menu della tray e la accende.
- **Tema scuro** (`ui/theme.py`, unico posto dei colori): lo sfondo scuro fa vedere alla webcam la cornice intera anche nel menu.
- **Filtri dei giochi**: Preferiti, Tutti tranne nascosti (all'apertura), Ultimi giocati (30, dal più recente), Nascosti, Tutti, con il
  numero di giochi. I preferiti sono sempre in cima: si segnano con il pallino nel riquadro (pieno = preferito) o con la casella nella lista.
  "Nascondi / Mostra di nuovo" agisce sul gioco selezionato; i nascosti compaiono solo in "Nascosti" e "Tutti" (in grigio). Un gioco
  entra negli ultimi giocati dopo 10 s, o prima se MAME si chiude senza errori; se si chiude con un errore il motivo appare sotto
  l'anteprima. Dati in `config/giochi.json`.
- Moduli: `app/engine.py` (tracking in background), `core/lights.py`, `app/screen_border.py`, `app/focus.py`, `app/single_instance.py`, `app/games.py`, `app/games_panel.py` (`games_table.py` lista, `games_grid.py` griglia),
  `app/game_lists.py`, `ui/scroll_pad.py`, `ui/screen_keyboard.py`, `ui/big_dialog.py`, `app/covers.py`, `app/cover_download.py`, `app/mame_launcher.py`,
  `app/window.py`, `app/tray.py`, `ui/toolbar.py`, `ui/lights_view.py`; la logica di mira è condivisa con `main.py` in `core/pipeline.py`.
