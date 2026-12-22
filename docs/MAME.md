# MAME

`scripts\game_mame.bat` avvia tutto:
1. genera `mame/artwork/<gioco>/default.lay`: vista grande quanto il monitor con il bordo bianco OpenCam sui lati e
   lo schermo del gioco (4:3) centrato dentro il bordo con una fascia nera di separazione; il bordo fa parte dell'immagine di MAME, quindi si vede anche
   in **schermo intero esclusivo**, senza ReShade né agganci;
2. avvia MAME con `-artpath` (la cartella di MAME non viene modificata), `-view "OpenCam Border"` e
   `-lightgun -lightgunprovider win32` (pistola attiva che segue il cursore di Windows);
3. avvia il tracking in modalità gioco senza bordo a finestra (mouse assoluto, barra spaziatrice = grilletto,
   Pausa = emergenza).

Configurazione (`config/default.json`, voce `"mame"`): percorso di `mame.exe`, nome del gioco (es. `ptblank`),
argomenti aggiuntivi. Il layout usa lo spessore e il colore del bordo configurati.
Giochi verticali: il layout è pensato per giochi orizzontali 4:3.
