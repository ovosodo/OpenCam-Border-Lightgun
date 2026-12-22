# OpenCam Border Lightgun

**An ordinary webcam becomes a light gun, thanks to a white border around the screen.**

Classic light guns only worked on CRT televisions. Modern alternatives rely on infrared sensors, LEDs mounted around the screen or
dedicated hardware. This project tries a different route: any USB webcam, fixed to the gun, and a **white border drawn around the game
image**. Nothing else.

![The idea: white border, webcam view, homography](docs/img/idea.svg)

## The idea

The border is a rectangle whose exact position on screen the program knows. The webcam sees it distorted by perspective: the more it is
tilted, the more the rectangle turns into a skewed quadrilateral. That distortion tells **where** the webcam is looking from.

For every webcam frame:

1. **find the border**: a white band surrounded by black, easy to isolate even in changing light;
2. **find the four corners** with sub-pixel accuracy, by intersecting lines fitted to hundreds of points per side (with the inner edge of
   the border there are eight corners, and inconsistent ones are discarded);
3. **compute the homography**, the perspective transform that maps the corners as seen to the real ones;
4. **apply it to the centre of the frame**: the webcam is fixed to the barrel, so that point is where the gun aims;
5. **move the Windows mouse** there, in absolute position.

Distance, angle and tilt of the gun are already contained in the shape the webcam sees. That is why there is no need to recalibrate when
you move, and every frame is computed from scratch: errors do not add up.

**Why a border and not the screen itself?** Game content changes all the time and can be dark or full of white areas. The border is always
the same, high-contrast, and sits in the black bars that 4:3 games leave free on a 16:9 monitor. It is a reference the program controls,
not one it has to guess.

### Results

Measured in real play sessions with an HP TrueVision HD webcam at 30 frames per second, on a 1920x1080 monitor:

- about **99% valid frames** (border found and aim computed) in the games tested;
- **6-19 ms** of processing per frame;
- in synthetic tests, mean on-screen error below half a pixel.

## What the program does

Around the idea there is a complete application, designed to play **without putting the gun down**:

- **aiming and absolute mouse** across Windows, with three "traffic lights" (webcam, monitor, optional sensor bar) showing when the gun
  controls the mouse; lowering the gun gives the mouse back;
- **full-screen game menu**, with list or cover grid, favourites, filters and on-screen keyboard, all usable by shooting;
- **game launching** with the right emulator and accessory, already configured:

| System | Emulator | Accessories handled |
|---|---|---|
| Arcade | MAME | arcade guns; MAME itself draws the border |
| Super Nintendo | Snes9x | Super Scope, Justifier, M.A.C.S. rifle, SNES mouse |
| NES | Mesen | Zapper |
| Dreamcast | Flycast | Dreamcast gun |
| PlayStation | DuckStation | GunCon, Justifier |

- **gun buttons**: a USB mouse taken apart inside the gun gives trigger (left), reload or action (right), Start and exit (short and long
  middle press); games with special controls show them next to the picture;
- **private emulator copies**: the user's own emulator settings are never changed;
- **diagnostics**: session log, last frame seen by the webcam, automatic exposure tuning.

## Requirements

- Windows 10 64-bit (tested); Windows 11 not tested yet.
- A USB webcam, preferably 1280x720 with fixed focus. 30 frames per second are enough, 60 are better.
- Python 3.10-3.14 to run from source.
- The emulators you want to use. **Emulators, ROMs and BIOS files are not included** and must be obtained legally.

## Install and run from source

```powershell
git clone https://github.com/ovosodo/OpenCam-Border-Lightgun.git
cd OpenCam-Border-Lightgun
.\install.bat
.\start_app.bat
```

- `install.bat` creates the `.venv` environment, installs OpenCV and NumPy and runs the synthetic test, which must print `SUPERATO`
  (passed).
- `start_app.bat` installs pystray and Pillow if missing and starts the application.
- `build_exe.bat` builds `Dist\OpenCamLightgun\` with PyInstaller: a self-contained folder with the executable.

On first start you choose the MAME folder; **Cartella** (Folder) adds the other emulators, each with its games in a `ROMS` subfolder.
Then point the webcam at the screen: when the lights are green the gun controls the mouse. If aiming does not lock, **Esposizione**
(Exposure) tunes the webcam in about 15 seconds and **Salva** (Save) remembers it.

The application interface and the detailed documentation in `docs/` are currently in Italian.

## Main controls

| Gun (mouse) | Keyboard | Action |
|---|---|---|
| left | Space | shoot |
| right | V | reload, grenade or pedal, depending on the game |
| short middle | C | Start (coin as well in MAME) |
| middle 1.5 s | Esc | quit the game |
| - | Pause/Break | release the mouse immediately |

## The gun

The hardware is deliberately simple: a webcam, a three-button USB mouse taken apart and a 3D-printed shell. The starting shell is the
[LightGun model by Ptiwee](https://www.printables.com/model/1622320-lightgun) (CC BY 4.0), in
[docs/lightgun-model_files](docs/lightgun-model_files/), with printing and assembly notes in
[PRINTING.md](docs/lightgun-model_files/PRINTING.md). Adaptations for the webcam are in progress.

## Structure

| Path | Contents |
|---|---|
| `src/core/` | geometry, homography, filtering, exposure, processing pipeline |
| `src/detectors/` | border and sensor bar detection |
| `src/camera/`, `src/output/`, `src/overlay/` | webcam, Windows mouse and keyboard, border drawn over the screen |
| `src/app/` | application: engine, window, game list, one module per emulator |
| `src/ui/` | UI components (toolbar, on-screen keyboard, traffic lights, button test) |
| `src/tests/` | synthetic detection test |
| `src/tools/` | MAME layouts, ReShade preset, release archive |
| `scripts/` | test and diagnostic tools |
| `reshade/` | border effect for games that cannot draw it themselves |
| `config/default.json` | default settings |
| `docs/` | manual, technical notes, third-party notices, 3D model (Italian) |

## Known limitations

- The webcam must see the **whole** border: you need some distance from the screen, more with a narrow field of view.
- At 30 frames per second very fast movements are followed with a small delay.
- One gun only, for now.
- The maths knows where the webcam looks, not the barrel: if the webcam is mounted crooked the shot is offset. Calibration is planned.
- Reflections, lamps or windows near the monitor can disturb detection.
- Some Windows games ignore the simulated mouse.

## Credits and licences

- Concept and testing: Andrea Giarrizzo ([@ovosodo](https://github.com/ovosodo)).
- Code written with the help of Claude (Anthropic).
- Libraries: [OpenCV](https://github.com/opencv/opencv) (Apache-2.0), [NumPy](https://github.com/numpy/numpy) (BSD-3-Clause),
  [Pillow](https://github.com/python-pillow/Pillow) (MIT-CMU), [pystray](https://github.com/moses-palmer/pystray) (LGPL-3.0),
  [PyInstaller](https://github.com/pyinstaller/pyinstaller) for the executable.
- Supported emulators, not included: [MAME](https://www.mamedev.org/), [Snes9x](https://github.com/snes9xgit/snes9x),
  [Mesen](https://github.com/nesdev-org/MesenCE), [Flycast](https://github.com/flyinghead/flycast),
  [DuckStation](https://github.com/stenzek/duckstation).
- Border effect for ReShade: Border.fx from SweetFX (MIT).
- Game covers, downloaded by the program and not included: [Arcade Database](https://adb.arcadeitalia.net) by motoschifo and
  [libretro-thumbnails](https://github.com/libretro-thumbnails).
- One Euro Filter: algorithm by Casiez, Roussel and Vogel (CHI 2012), reimplemented.

Details in [THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md).

The code is released under the **MIT License** ([LICENSE](LICENSE)). The 3D model remains Ptiwee's work, under CC BY 4.0
([details](docs/lightgun-model_files/LICENSE.md)).

MAME, the emulators and game titles belong to their respective owners; this project is not affiliated with them.
