# Roadmap — OpenCam Border Lightgun

Ordine rivisto rispetto al prompt originale: l'ottica (webcam) è il rischio maggiore,
quindi va validata **prima** di investire nell'overlay Win32 definitivo.

| Fase | Contenuto | Uscita | Stato |
|---|---|---|---|
| 0 | Ricerca repository, licenze, riuso | `docs/CODE_REUSE.md` | preliminare fatta |
| 0.5 | **PoC ottico**: bordo a schermo intero, rilevamento, omografia, griglia inclinata, mirino, FPS/tempi, CSV | `main.py` | **oggi** — da testare con la webcam |
| 1 | Overlay Win32 click-through, topmost persistente (4 finestre sottili vs finestra unica), watchdog, scorciatoia di emergenza, matrice di test Windows. Fullscreen esclusivo: documentare ReShade `border.fx` e RTSS (come fa la Sinden) | `overlay/` | da fare |
| 2 | Rilevamento robusto: bordo parziale (rette dei lati + intersezioni), falsi positivi, confidenza, confronto algoritmi A/B/C/D | `detectors/` | da fare |
| 3 | Confronto modalità del riferimento (bianco, bianco/nero, angoli, colori, ArUco, bordo con identificatori) | `docs/BENCHMARKS.md` | da fare |
| 4 | Calibrazione rapida a 1 punto (colpo al centro, come Sinden), poi ottica (ChArUco) e a 9 punti, area di gioco 4:3 dentro 16:9, preset camera giorno/standard/sera, parallasse, filtri | `core/calibration.py` | da fare |
| 5 | App Windows (PySide6 con tooltip), tray, profili, mouse assoluto (SendInput), minigioco | `ui/`, `output/` | da fare |
| 6 | MAME / RetroArch: bordo nativo via shader/bezel (preferito all'overlay: non copre il gioco e non aggiunge latenza), input | `docs/MAME.md`, `docs/RETROARCH.md` | da fare |
| 7 | Hardware: mini webcam, grilletto (Pro Micro HID), scocca 3D | `hardware/` | da fare |
| 8 | Due pistole | — | da fare |

## Criteri di accettazione Fase 0.5 (PoC ottico)
- [x] Test sintetico: 40 pose, 0 fallite, errore medio < 1 px schermo (misurato: 0,71 px, max 1,28 px).
- [ ] Con la webcam reale il bordo viene riconosciuto ("anello completo") alla distanza di gioco.
- [ ] La griglia inclinata segue i movimenti della webcam senza scatti evidenti.
- [ ] Il mirino cade dove punta il centro della webcam (verifica a occhio).
- [ ] FPS reali della webcam e tempo di elaborazione annotati in `PROGRESS.md`.
- [ ] Spessore minimo del bordo riconosciuto, annotato per 60 cm e 100 cm.

Decisione: sensor bar Wii (2 gruppi da 3 LED IR) sempre **sopra** il monitor, usata come riferimento aggiuntivo al bordo
(calibrata dal bordo; senza bordo mira "stile Wiimote" da 2 punti).

Vedi `docs/SINDEN.md` per come viene usata la Sinden e cosa ne adottiamo.

## Numeri da tenere a mente (teorici, da verificare)
- Monitor 20" 4:3 ≈ 40,6 × 30,5 cm. A 60 cm, mirando un angolo e volendo vedere tutto il
  bordo, servono circa 68° orizzontali e 54° verticali di campo visivo. Molte webcam hanno
  60–78° **diagonali**: agli angoli e da vicino la ricostruzione del bordo parziale (Fase 2) è necessaria.
- Sinden consiglia di giocare a 1,5–2× la larghezza dello schermo: per il 20" 4:3 circa 61–81 cm, in linea con il nostro obiettivo.
- La latenza delle webcam UVC economiche spesso supera i 50 ms: misurarla prima di fissare obiettivi.
