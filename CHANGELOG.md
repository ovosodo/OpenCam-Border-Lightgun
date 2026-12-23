# Changelog

## Unreleased (after v0.7)
- **New systems**: NES with Mesen (Zapper), Dreamcast with Flycast, PlayStation with DuckStation (GunCon, Justifier). The app runs a private
  copy of each emulator with its own settings; the user's emulator settings are never changed.
- **Gun buttons from a USB mouse** inside the gun: left = trigger, right = reload / action, short middle = Start, long middle = exit.
  Button test panel in the window.
- **Per-game controls**: GunCon games press A+B together on Start; Resident Evil Survivor walks or turns with the right button depending
  on where you aim; Time Crisis pedal on the right button.
- **On-screen hints**: special controls written in the black bar next to the game, toggled by the **Hint** button.
- Optional sensor bar toggle, log rotation (last 20 sessions), clean release archive (`make_release.bat`).
- The aiming method is also available as a standalone library: [OpenCam](https://github.com/ovosodo/OpenCam).
- **Everything in English**: window, tooltips, messages, logs and code. Game lists move to `config/games.json` (the old
  `config/giochi.json` is copied over automatically on the first start and left in place); `--game` replaces `--gioco`.
- Real tests: Duck Hunt, House of the Dead 2, Point Blank, Resident Evil Survivor, about 93-99% valid frames.

## v0.7 — 2026-12-16
- **Three traffic lights** (webcam, sensor bar, monitor): with all three green the gun controls the mouse everywhere in Windows, not only in
  MAME. The white border turns on by itself when the sensor bar is seen; LEDs are recognised even without the border.
- **New window** modelled on RPCS3: icon toolbar, List or Grid view with covers, search, tile size; full screen inside the white border,
  with a thin black outline.
- **Games**: saved, instant list; scan only when the ROM folder changes or on request; covers downloaded from Arcade Database.
- **Reliability**: single app instance, webcam reconnected automatically; `build_exe.bat` keeps user data in `Dist`.

Real test: games started with the gun; average valid frames 99% in Point Blank and 81% in Alien 3. Covers are not included and can be
downloaded again with the Covers button.

## v0.6 — 2026-12-16
Tray application with a tooltip-rich window: MAME game list (double click = start), MAME folder chosen at first start, active only with MAME
in the foreground, Log tab, confirmation on exit. Executable via `build_exe.bat` (`Dist\OpenCamLightgun\`). Code reorganised in `src/`,
scripts in `scripts/`. BIOS and hardware sets hidden from the game list. Tested for real with Time Crisis II and Point Blank 2: 100% valid
frames for most of the game.

## v0.5 — 2026-12-13
MAME working: border drawn by MAME itself (artwork layout with a black band, also in exclusive full screen),
`-lightgun -lightgunprovider win32`, `game_mame.bat` starts MAME + tracking; ReShade preset for other games.

## v0.4 — 2026-12-13
Game mode (`game.bat`): transparent click-through border overlay, absolute mouse, space bar trigger, Pause = emergency stop. Border
interior ignored (band around the expected border, artificial holes discarded), hole area check, outer-only detection confirmed by
continuity or stability, consistent sensor bar locking, jump confirmation. Real test with windows open: 94% valid frames on average, 25 of
27 intervals above 90%, never aiming off screen.

## v0.3 — 2026-12-13
v0.2 + Wii sensor bar above the monitor: automatic calibration from the border (with outlier rejection), saving, "sensor bar only" mode
`v` like a Wiimote; faster LED search and top-hat; diagnostics crash fixed.

## v0.2 — 2026-12-13
v0.1 without coloured corners + short exposure preferred (second darkest among the good ones) + greyscale detector (top-hat + absolute
threshold), contours touching the image edges discarded, step-by-step guide with ENTER = skip. Real tests: 100% valid frames with the lights
on, 97-100% with the lights off (after the exposure search).

## v0.1 — 2026-12-13
Optical proof of concept: full-screen white border with coloured "L" corners (red, green, magenta, blue), multi-threshold detection,
8-point homography with RANSAC, red crosshair, automatic webcam format probing (MSMF MJPG ~30 fps), automatic exposure search with
check, step-by-step guide, session log and snapshots, synthetic test.
Real result: good tracking (up to 90% valid frames), coloured corners only partly recognised (2/4).
