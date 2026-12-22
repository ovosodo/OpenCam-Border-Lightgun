# Border in exclusive full screen with ReShade

In exclusive full screen the game writes directly to the screen and Windows shows no window on top of it: our border window
(`scripts\game.bat`) disappears. A solution also used by the Sinden community: have **ReShade** (open source) draw the border **inside the
game** with the **Border.fx** effect (SweetFX by CeeJay, MIT licence; copy in `reshade/Shaders/Border.fx`, from SweetFX commit 93ddf39).

**Emulators and offline games only.** ReShade hooks into the game's rendering: in online games with anti-cheat it can get you banned.

## Installation (once per emulator)
1. Download ReShade from the official site https://reshade.me and run the installer.
2. Choose the emulator executable (e.g. `mame.exe` or `retroarch.exe`).
3. Choose the graphics API used by the emulator:
   - MAME: depends on the `video` option (`bgfx` → usually Direct3D 11; `d3d` → Direct3D 9; `opengl` → OpenGL).
   - RetroArch: depends on the video driver (`d3d11`, `gl`, `vulkan`).
4. Among the effect packages select **SweetFX by CeeJay.dk** (it contains Border.fx). Alternatively copy this project's
   `reshade\Shaders\Border.fx` into the emulator's `reshade-shaders\Shaders` folder.
5. Run `scripts\make_reshade_preset.bat`: it creates `reshade\OpenCamBorder.ini` with the border thickness and colour from the
   configuration. Copy it into the emulator folder.
6. Start a game, press **Home** to open ReShade, choose the `OpenCamBorder.ini` preset at the top and check that **Border** is active.
   Close the panel with Home: ReShade remembers it.

## Use
- Start `scripts\game_reshade.bat` (game mode without the border window: the border is already in the game).
- If you change the border thickness, run `scripts\make_reshade_preset.bat` again and copy the preset again.
- The Border.fx border is in pixels of the game resolution: keep the emulator at the desktop resolution (in MAME no resolution change),
  otherwise the thickness does not match the configured one.
