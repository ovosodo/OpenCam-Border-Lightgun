# Riuso del codice — analisi preliminare (2026-12-13)

Copie senza cronologia git in `references/`. "Commit" = HEAD clonato oggi.

| Progetto | Commit / data | Licenza | Linguaggio | Cosa fa | Riuso | Motivazione |
|---|---|---|---|---|---|---|
| hex-plex/Light-Gun | 1187b25 / 2021-06-11 | MIT | Python (Win), C (Raspberry) | LED/punti di riferimento + stima posa | Solo studio, eventuale STL `light_gun.stl` | Riferimenti fisici, codice piccolo e datato; l'omografia OpenCV copre il nostro caso |
| ali-raheem/WebCamLightGunAI | 29e5f6f / 2023-04-26 | MIT | Python | Rileva il monitor con un modello Coral TPU (solo riquadro, senza prospettiva), pyautogui | Escluso | Dipende da AI/TPU e non calcola la prospettiva; contrario ai requisiti |
| zain-noman/OpenCV-ArUco-LightGun | 3433acc / 2020-09-14 | **nessuna licenza trovata** | Python | ArUco + calibrazione | Solo studio, niente copia | Senza licenza il riuso non è consentito; le funzioni ArUco sono comunque in OpenCV |
| TeamOpenFIRE/OpenFIRE-Firmware | 8b651a2 / 2026-04-19 | LGPL-2.1 | C++ (Arduino) | Firmware lightgun IR: calibrazione, HID, grilletto, fuori schermo | Da valutare in Fase 5/7 | Utile per HID e grilletto su Pro Micro/RP2040 |
| trzy/PixArt | 4abb867 / 2021-09-14 | **nessuna licenza nella radice** | C/Python | Tracking sensore PixArt IR | Solo studio | Sensore diverso, licenza non chiara |
| OpenCV | 4.10.0.84 (wheel) | Apache-2.0 | C++/Python | Contorni, fitLine, omografie, calibrazione, ArUco | **Usato** | Libreria di base |
| NumPy | 2.1.3 (wheel) | BSD-3-Clause | Python/C | Calcolo numerico | **Usato** | Libreria di base |

Non clonati (troppo grandi, consultati solo se servirà in fase specifica): OpenCV sorgenti,
PowerToys, ReShade, OBS Studio, RetroArch, MAME.

Scritti in proprio, perché brevi e senza alternative pronte adatte: ordinamento angoli,
raffinamento dei lati per intersezione di rette, One Euro Filter (dal paper di Casiez et al., 2012).

Da completare in Fase 0: ricerca con le parole chiave della sezione 5 del prompt.
