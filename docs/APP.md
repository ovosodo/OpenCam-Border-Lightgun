# OpenCam Lightgun application

`OpenCamLightgun.py` (from source: `start_app.bat`) / `OpenCamLightgun.exe` (built by `build_exe.bat` in `Dist\OpenCamLightgun\`).

- **First start**: asks for the folder containing `mame.exe`, looks for games in its `roms` subfolder and lists them; the choice is
  remembered ("Folder" button to change it).
- **Game list**: BIOS and hardware sets in `roms` are hidden, because they are not playable games. **List** view (Title | ROM name,
  click on a header = sort) or **Grid** view (tiles with cover); tile size can be changed, "Search..." filters by title or ROM name. View
  and size are remembered.
- **Scan**: the list is saved in `config\games_cache.json` and appears immediately at start-up; MAME is queried only if files were added
  to or removed from the ROM folder (and only for the new ones). "Scan" button = full rescan.
- **Covers**: "Covers" button = looks for and downloads the missing ones (title screen; if missing, gameplay, flyer or marquee) into
  `covers\<rom name>.png`; another click stops. Source: [Arcade Database](https://adb.arcadeitalia.net) by motoschifo. They can also be
  added or replaced by hand (.png, .jpg, .jpeg, .webp; to replace one, delete the old file). Without an image the ROM name is shown.
- **Use**: select the game, double click → MAME starts; the gun controls the mouse as soon as the three lights are green.
- **Self-contained folder**: `build_exe.bat` creates `Dist\OpenCamLightgun\` with exe, libraries, configuration, calibration, ReShade
  and licences; it can be moved anywhere. Running it again updates the program and keeps logs, settings, list and covers (close the app
  first).
- **Single instance**: if the app is already open (also in the tray), opening it again shows the existing window.
- **Webcam disconnected**: red status "Webcam not connected"; the app retries every 2 seconds and restarts by itself, with the same
  format and exposure. It also works if the webcam is missing at start-up.
- **Tray icon**: green = aim from the border, yellow = sensor bar only, red = border lost, grey = paused or gun not pointed at the
  screen. Menu: show window, pause, sensor bar only, exposure search, exit.
- **Three lights** (`core/lights.py`), in any program and not only in MAME:
  1. *Webcam*: connected and seeing light (yellow = sees black, red = disconnected);
  2. *Sensor bar*: sees both LED groups. When it is green the app turns on the **white border** on the screen;
  3. *Monitor*: screen recognised from the border, with the LEDs in the right place (yellow = checking).

  Three greens for 0.4 s = the gun controls the mouse (space bar = left click). It then keeps control while it sees the screen, even if
  the LEDs leave the frame when aiming low; after 1 s without the screen the mouse is released and after 3 s the border turns off.
  **Pause/Break** key = mouse released immediately. With MAME in the foreground MAME draws the border
  (`"app": {"focus_processes": ["mame.exe"]}` = programs that draw it themselves).
- **Window** (full screen on a black background: the interface sits inside the white border, with a thin 3 px black outline; Minimise
  and Close buttons at the top right; when closed it can stay in the tray), laid out like RPCS3: at the top the bar with MAME folder,
  scan, covers, start, pause, sensor bar, hint, exposure search, save, log files, view, size and search; on the left the webcam preview
  (detected border and LEDs), the three lights and the status; on the right the Games and Log tabs. Active toggles are highlighted in
  blue. Every element has a tooltip (Windows tray menus do not support them).
- **All by gun**: 84 px square buttons, single shots only. Games: first shot = select, second shot (no hurry) = start. Tall buttons on
  the right = page up/down (holding keeps scrolling). A shot on "Search" opens the on-screen keyboard. "Smaller" and "Larger" change the
  tiles. When paused: point at the screen and hold the trigger for 1.5 s to resume. The MAME folder picker and the log folder are still
  Windows windows.
- **Game keys** (`app/game_keys.py`), under the left hand: Space = shoot, V = reload / grenade / pedal, C = Start, X = coin, Esc = quit.
  They are added to MAME's own with a `-ctrlr` file in `mame/ctrlr` (the MAME folder does not change). In vcop2, hotd, lethalen, area51,
  area51mx, maxforce and le2, V makes the app shoot at the top edge of the screen, wherever the gun points.
- **Other emulators** (`app/emulators.py`, one entry per system). **SNES with Snes9x**: "Folder" → SNES = folder with `snes9x*.exe` and
  the `ROMS` subfolder. Games are in the same list (id `snes/<file name>`); the system buttons show one system only. They start full
  screen, 4:3, with the crosshair always visible; Esc closes the game and goes back to the window. V = second gun button (Cursor) or
  reload (Lethal Enforcers), C = Start / Pause. The app draws the border in the black area around the picture. Settings live in
  `emulators/snes9x.conf`, rebuilt at every start from the user's own, which is never modified. With integer scaling Snes9x gets the
  vertical aim wrong: `_snes_aim` corrects it. Covers in `covers/snes/` from libretro-thumbnails (GitHub).
- **NES games** (`app/nes_mesen.py`): Mesen (CE) 2.2.1, our own copy and settings in `emulators/mesen` (the user's does not change).
  Zapper on the mouse, full 4:3 picture (960 lines out of 1080), C = Start, V = A + B + Select, X = Select. Aim without corrections,
  stopped 50 pixels from the top so as not to open Mesen's menu.
- **Dreamcast games** (`app/dc_flycast.py`): Flycast 2.7, our own copy, settings and saves in `emulators/flycast`. Gun in port 1 with a
  VMU, 4:3 at full height, red crosshair, C = Start, V = reload (off-screen shot), X = button B, arrows = D-pad. Aim without corrections.
  BIOS searched next to Flycast or in a nearby `BIOS` folder (also `BIOS/dc`); if missing, Flycast's built-in one.
- **PlayStation games** (`app/psx_duckstation.py`): DuckStation, our own copy (about 180 MB), settings and memory cards in
  `emulators/duckstation`. Gun chosen per game from DuckStation's database: Justifier (Crypt Killer, Die Hard Trilogy, Lethal Enforcers,
  Project Horned Owl), GunCon for the others; Galaxian 3 and Moorhen 3 have no gun and use the controller. V = off-screen shot (Time
  Crisis: button A, pedal), C = Start, arrows = D-pad. GunCon: Z = A, X = B; C presses A+B together (calibration, pause) and Start on a
  controller in port 2. Resident Evil Survivor: the right button walks with the aim in the centre (off-screen shot) and turns in the 30%
  of the screen on the left (A) or right (B): `action_key` in `psx_duckstation.py`, called by the engine. 4:3 at full height, red
  crosshair, aim without corrections. Double click to leave full screen is disabled. BIOS `scph*.bin` searched in the nearby `BIOS` folder.
- **On-screen controls**: games with special controls (GunCon, NES, SNES mouse games) show them in English at the top left, in the black
  bar next to the picture. `help` entry of the system in `SYSTEMS`, drawn by `BorderOverlay.draw_help`; dark grey, so the webcam does not
  mistake them for the border. On 4:3 monitors there is no room and they do not appear. **Hint** button in the bar (`game.hints`, on by
  default) to show or hide them.
- **Mouse inside the gun** (`app/gun_buttons.py`, `output/mouse_hook.py`, `output/windows_keys.py`): left = shoot, right = V, short
  middle = coin and Start, middle 1.5 s = Esc. Only with a game in the foreground; there the physical mouse movements are blocked while
  aiming. MAME starts with `-keyboardprovider win32`: with rawinput it ignores simulated keys. Button test in `ui/button_test.py`.
- **Logs** (`core/session_log.py`): `logs` keeps the last 20 sessions, at most 2 MB per file (plus the previous part in `.1`); older ones
  are deleted at every start. `latest.log` is always the last one.
- **SNES mouse games** (Operation Thunderbolt, Shien's Revenge; `app/snes_pointer.py`): SNES mouse in port 1. The console mouse only
  reports movements, so the app writes the pointer position into the game's memory (addresses valid only for Snes9x 1.63 64-bit,
  recognised from the file; with another version the log says so). V = right button, C = emulator pause.
- **Sensor bar** (a single on/off button, off by default, remembered in `sensor_bar.enabled`): when off, its light disappears and the
  webcam and monitor lights are enough. The border turns on when the webcam sees light. Monitor green with the whole border, or with
  the outer edge only if for 1 s it has the shape of a screen in perspective (`looks_like_screen` in `core/geometry.py`). "Sensor bar
  only" (aim from the LEDs only) stays in the tray menu and turns it on.
- **Dark theme** (`ui/theme.py`, the only place for colours): the dark background lets the webcam see the whole border in the menu too.
- **Game filters**: Favourites, All except hidden (at start-up), Recently played (30, most recent first), Hidden, All, with the number of
  games. Favourites are always at the top: mark them with the dot on the tile (filled = favourite) or the check box in the list.
  "Hide / Show again" acts on the selected game; hidden games appear only in "Hidden" and "All" (in grey). A game enters the recently
  played list after 10 s, or earlier if MAME closes without errors; if it closes with an error the reason appears below the preview.
  Data in `config/games.json`.
- Modules: `app/engine.py` (background tracking), `core/lights.py`, `app/screen_border.py`, `app/focus.py`, `app/single_instance.py`,
  `app/games.py`, `app/games_panel.py` (`games_table.py` list, `games_grid.py` grid), `app/game_lists.py`, `ui/scroll_pad.py`,
  `ui/screen_keyboard.py`, `ui/big_dialog.py`, `app/covers.py`, `app/cover_download.py`, `app/mame_launcher.py`, `app/window.py`,
  `app/tray.py`, `ui/toolbar.py`, `ui/lights_view.py`; the aiming logic is shared with `main.py` in `core/pipeline.py`.
