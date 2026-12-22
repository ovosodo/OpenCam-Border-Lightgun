# MAME

`scripts\game_mame.bat` starts everything:
1. generates `mame/artwork/<game>/default.lay`: a view as large as the monitor with the white OpenCam border on the sides and the game
   screen (4:3) centred inside the border with a black separating band; the border is part of MAME's picture, so it is visible in
   **exclusive full screen** too, without ReShade or hooks;
2. starts MAME with `-artpath` (the MAME folder is not modified), `-view "OpenCam Border"` and `-lightgun -lightgunprovider win32`
   (active light gun following the Windows cursor);
3. starts tracking in game mode without the border window (absolute mouse, space bar = trigger, Pause = emergency stop).

Configuration (`config/default.json`, `"mame"` entry): path of `mame.exe`, game name (e.g. `ptblank`), extra arguments. The layout uses
the configured border thickness and colour. Vertical games: the layout is designed for horizontal 4:3 games.

The application (`start_app.bat`) does the same for every MAME game in the list.
