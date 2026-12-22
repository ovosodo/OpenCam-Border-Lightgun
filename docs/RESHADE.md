# Bordo in schermo intero esclusivo con ReShade

In schermo intero esclusivo il gioco scrive direttamente sullo schermo e Windows non mostra nessuna finestra sopra:
il nostro bordo a finestra (`scripts\game.bat`) sparisce. Soluzione usata anche dalla community Sinden: far disegnare il
bordo **dentro il gioco** da ReShade (open source) con l'effetto **Border.fx** (SweetFX di CeeJay, licenza MIT;
copia in `reshade/Shaders/Border.fx`, dal commit SweetFX 93ddf39).

**Solo emulatori e giochi offline.** ReShade si aggancia al rendering del gioco: sui giochi online con anti-cheat può
causare un ban.

## Installazione (una volta per emulatore)
1. Scarica ReShade dal sito ufficiale https://reshade.me ed esegui l'installer.
2. Scegli l'eseguibile dell'emulatore (es. `mame.exe` o `retroarch.exe`).
3. Scegli la grafica usata dall'emulatore:
   - MAME: dipende dall'opzione `video` (`bgfx` → di solito Direct3D 11; `d3d` → Direct3D 9; `opengl` → OpenGL).
   - RetroArch: dipende dal driver video (`d3d11`, `gl`, `vulkan`).
4. Tra i pacchetti di effetti seleziona **SweetFX by CeeJay.dk** (contiene Border.fx). In alternativa copia
   `reshade\Shaders\Border.fx` di questo progetto nella cartella `reshade-shaders\Shaders` dell'emulatore.
5. Esegui `scripts\make_reshade_preset.bat`: crea `reshade\OpenCamBorder.ini` con lo spessore e il colore del bordo della
   configurazione. Copialo nella cartella dell'emulatore.
6. Avvia un gioco, premi **Home** per aprire ReShade, scegli il preset `OpenCamBorder.ini` in alto e verifica che
   **Border** sia attivo. Chiudi il pannello con Home: ReShade se lo ricorda.

## Uso
- Avvia `scripts\game_reshade.bat` (modalità gioco senza bordo a finestra: il bordo c'è già nel gioco).
- Se cambi lo spessore del bordo, rilancia `scripts\make_reshade_preset.bat` e ricopia il preset.
- Il bordo di Border.fx è in pixel della risoluzione del gioco: tieni l'emulatore alla risoluzione del desktop
  (in MAME niente cambio di risoluzione), altrimenti lo spessore non corrisponde a quello configurato.
