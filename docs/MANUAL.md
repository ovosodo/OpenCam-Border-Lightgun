# OpenCam Lightgun: a light gun made from a webcam

> DRAFT. Items in [square brackets] are still to be completed.

Files included:

| File or folder | Purpose |
|---|---|
| `OpenCamLightgun.exe` | the program |
| `_internal\` | libraries: do not touch, it must stay next to the exe |
| `config\` | settings, game list, favourites |
| `licenses\` | licences of the bundled libraries |
| `README.md` | this file |
| `THIRD_PARTY_NOTICES.md` | programs and services by other authors used here |

Other folders are created by the program when needed:

| Folder | Purpose |
|---|---|
| `covers\` | covers downloaded with the Covers button |
| `mame\` | game keys and white border for MAME |
| `emulators\` | private copies and settings of the emulators |
| `logs\` | session logs, useful when something goes wrong |

Version: [number and date]
Project page: https://github.com/ovosodo/OpenCam-Border-Lightgun

## Contents

1. Introduction
2. Getting started
3. Requirements
4. Controls
5. The window
6. Emulators and games
7. Sensor bar
8. Saves and settings
9. Compatibility
10. Troubleshooting
11. Technical information
12. Credits and licences
13. How it knows where you aim

---

## 1. Introduction

### What is OpenCam Lightgun?

Classic light guns only worked on CRT televisions. They do not work on today's screens.

OpenCam Lightgun does it with an ordinary webcam mounted on the gun. The program draws a white border on the screen, the webcam
frames it, and from the shape it sees the program computes the point you are aiming at. Then it moves the Windows mouse there.

It is also the game menu: it lists the games, starts them, and almost everything can be done by shooting, without putting the gun down.

### Strengths and limits

Strengths:
- a webcam is all you need: no special sensor to buy;
- aiming is absolute: the shot goes where you point, there is no cursor to drag;
- no recalibration when you move, get closer or tilt the gun;
- it works across Windows, not only in games.

Limits:
- the webcam must see the **whole** border, so you need some distance from the screen;
- with a 30 frames per second webcam very fast movements are followed with a small delay;
- one gun only, for now;
- the buttons are the three buttons of a USB mouse mounted in the gun, or the keyboard keys.

## 2. Getting started

1. Connect the webcam and start `OpenCamLightgun.exe`.
2. On first start choose the MAME folder (the one with `mame.exe`). The ROMs must be in its `roms` subfolder.
3. For the other games: **Folder** → **SNES**, **NES**, **Dreamcast** or **PlayStation**, then choose the Snes9x, Mesen, Flycast or
   DuckStation folder, which must contain the `ROMS` subfolder.
4. Point the webcam at the screen. The white border appears; when the lights are green the gun controls the mouse.
5. First shot on a game: selects it. Second shot: starts it.
6. **Esc** closes the game and goes back to the list.

If aiming does not lock, frame the whole monitor, hold the webcam still and press **Exposure**: in about 15 seconds it finds the best
setting. Then press **Save**.

## 3. Requirements

### Computer
- Windows 10 64-bit (tested). Windows 11: [to be tested].
- One monitor. Tests were done at 1920x1080.

### Webcam
- A USB webcam recognised by Windows, preferably 1280x720.
- 30 frames per second are enough to play; 60 are better, because the aim is updated twice as often.
- Preferably fixed focus and a fairly wide field of view: the wider it is, the closer you can stand to the screen.

### Programs
- MAME (tested with 0.289) and, for SNES games, Snes9x for Windows (tested with 1.63 64-bit). For NES games, Mesen CE 2.2.1. For Dreamcast
  games, Flycast 2.7. For PlayStation games, DuckStation and a console BIOS, which is not included.
- Emulators and games are **not included**.

## 4. Controls

| Key | MAME | SNES with gun | SNES with mouse |
|---|---|---|---|
| Space | shoot | shoot | shoot |
| V | reload, grenade or pedal | second button (Cursor); reload in Lethal Enforcers | right button |
| C | Start | Start or pause | pause |
| X | coin | - | - |
| Esc | quit the game | quit the game | quit the game |
| Pause/Break | release the mouse immediately | release the mouse immediately | release the mouse immediately |

With a mouse mounted in the gun, inside games:

| Button | Action |
|---|---|
| left | shoot |
| right | like V |
| middle, short | coin and Start together (other systems: Start or pause only) |
| middle, 1.5 seconds | quit the game |

The **Gun button test** panel lights up when you press them. It works with any connected mouse.

The SNES games with the mouse are Operation Thunderbolt and Shien's Revenge.

In NES games, V is used for grenades and actions and also scrolls the menu items; C is Start.

In Dreamcast games, V reloads, C is Start and X is button B.

In PlayStation games, V reloads (in Time Crisis it is the pedal), C is Start and, in GunCon games, also presses A and B together; Z and X
are A and B alone. In Resident Evil Survivor the right gun button walks if you aim at the centre and turns if you aim towards a side.

Games with special controls show them in English at the top left, in the black bar next to the picture. The **Hint** button turns them
on and off.

**Resuming from pause with the gun:** point at the screen and hold the trigger for a second and a half.

**Getting the mouse back:** lower the gun. After one second without seeing the screen the mouse is released.

## 5. The window

### Lights
- **Webcam**: green = sees light, yellow = sees black, red = not connected.
- **Monitor**: green = screen recognised, yellow = checking, red = not found.
- **Sensor bar**: shown only when in use (section 7).

When all are green the message becomes "THE GUN CONTROLS THE MOUSE".

### Game list
- **List** or **Grid**, with small or large tiles.
- Filters: Favourites, All except hidden, Recently played, Hidden, All.
- **MAME**, **SNES**, **NES**, **Dreamcast** and **PlayStation** show one system only; another shot shows them all again.
- The dot on a tile adds the game to the favourites, which always stay at the top.
- A shot on **Search** opens the on-screen keyboard.

### Other buttons
- **Scan** reads the ROM folder again. It happens by itself at start-up if files were added or removed.
- **Covers** downloads the missing images from the internet. Only the ROM names are sent.
- **Exposure** tunes the webcam; **Save** remembers the setting.
- **Hint** shows or hides the controls of games with special controls.
- **Log files** opens the log folder.

Every element has an explanation: hover over it with the pointer.

## 6. Emulators and games

### MAME
MAME itself draws the white border, around the game. The MAME folder is not modified. BIOS sets do not appear in the list.

### Snes9x (SNES)
Games start full screen, in 4:3, with the border in the black space around the picture. The program picks the right accessory by itself:
Super Scope, Justifier, M.A.C.S. rifle or mouse. It uses a copy of your settings: your `snes9x.conf` is not modified.

In **Lethal Enforcers** the game first asks you to calibrate the aim: shoot the centre of the target, then EXIT, then press C. Aim the
first shot carefully, because the game calibrates on it.

### Mesen, Flycast and DuckStation (NES, Dreamcast, PlayStation)
The program runs its own copy of each emulator, with its own settings, in the `emulators\` folder. Your emulator and its settings are
never changed.

### Other programs
Outside the emulators OpenCam Lightgun draws the border over the screen. Some Windows games, however, ignore the simulated mouse.

## 7. Sensor bar

It is optional and **off by default**. It is the Wii bar with infrared lights, placed above the monitor.

The **Sensor bar** button turns it on and off; the choice is remembered.

### How much does it improve accuracy?

In practice **0%**. With the border visible the aim is computed from the border only, with or without the sensor bar.

The pixel offset with the bar on and off was never measured. In the game logs, however, the moments when the webcam saw the LEDs were
compared with those when it did not: valid frames were 99.5% in one case and 99.7% in the other. The difference is negligible.

### So what is it for?

- **Backup:** if the border leaves the frame, aiming can continue as long as the webcam sees the LEDs. It is less accurate, though,
  especially at the sides, because two points give less information than four corners (section 13).
- **Confirmation:** it helps to recognise that this really is the monitor and not some other bright rectangle.

## 8. Saves and settings

- Game saves stay with the emulators, in their folders.
- `config\local.json`: folders, webcam, exposure and choices made in the window.
- `config\games.json`: favourites, hidden and recently played games.
- `logs\`: only the logs of the last 20 sessions are kept, older ones are deleted automatically.
- To move the program copy the whole folder. To reset the settings close the program and delete `config\local.json`.

## 9. Compatibility

### SNES
The 13 games tested:

| Accessory | Games |
|---|---|
| Super Scope | Battle Clash, Bazooka Blitzkrieg, Lamborghini American Challenge, Metal Combat, Super Scope 6, T2, Tin Star, X Zone, Yoshi's Safari |
| Justifier | Lethal Enforcers |
| M.A.C.S. rifle | M.A.C.S. Basic Rifle Marksmanship |
| Mouse | Operation Thunderbolt, Shien's Revenge |

The two mouse games work **only** with Snes9x 1.63 64-bit: the program must know where the game keeps its pointer in memory, and that
location changes from one version to another.

### MAME
Tested with the gun: Lethal Enforcers, Point Blank, Point Blank 2, Alien 3: The Gun. [Complete the list.]
Still to test: reload in Virtua Cop 2 and House of the Dead, and the pedal in Time Crisis II.

### NES, Dreamcast, PlayStation
Tested with the gun: Duck Hunt (NES), The House of the Dead 2 (Dreamcast), Point Blank and Resident Evil Survivor (PlayStation).
[Complete the list.]

## 10. Troubleshooting

**The Monitor light stays red.** Move back until the whole border is visible in the preview. If the picture is too bright or too dark,
press Exposure.

**Aiming is lost now and then.** Usually part of the border leaves the frame or is covered by a hand or a reflection. Watch out for lamps
and windows near the monitor.

**The shot is always offset to the same side.** The webcam does not look exactly where the barrel points. Straighten it; a calibration
inside the program is planned.

**The Webcam light is red.** Check the cable and close other programs using the webcam. The program retries by itself every 2 seconds.

**A game does not start.** The reason appears below the webcam preview. With MAME, files are almost always missing from the ROM.

**In Operation Thunderbolt or Shien's Revenge the gun does not move the pointer.** Make sure you use Snes9x 1.63 64-bit.

**Anything else.** Look at `logs\latest.log` and `logs\frame_latest.png`, the last image seen by the webcam. Note: the image shows your
room, look at it before sending it to anyone.

## 11. Technical information

- Written in Python, with OpenCV and NumPy for detection and Tkinter for the window.
- Processing: usually 6-19 milliseconds per frame on the test computer.
- Webcam images stay on the computer. The program uses the internet only when you press Covers.
- In games the webcam saw the whole border in almost all checks, with about 99% valid frames.

## 12. Credits and licences

- Concept and testing: Andrea Giarrizzo (@ovosodo).
- Program written with the help of Claude (Anthropic).
- 3D-printed gun: based on the LightGun model by Ptiwee (CC BY 4.0).
- Program licence: MIT.
- Libraries, covers and other works used: see `THIRD_PARTY_NOTICES.md`.

MAME, Snes9x, the other emulators and the game titles belong to their respective owners. This project is not affiliated with them.

---

## 13. How it knows where you aim

It is tempting to call it "triangulation", but the right name is **homography**, or perspective transform. Triangulation finds a point
by measuring it from two different positions. Here there is only one position, the webcam's, and the work is done by **perspective**.

### The idea

Look at a door from the front: it is a rectangle. Look at it from the side: the nearer edge looks taller and the farther one shorter. The
door is the same, what changed is the point you look from.

It also works the other way round: if you know the object is a rectangle, from its distortion you can tell **where you are looking from**.
That is what the program does with the white border.

```
   The screen, as it really is          As the webcam sees it

   A ------------------- B              A --___
   |                     |              |      ---___ B
   |                     |              |             |
   |        x            |              |      +      |
   |                     |              |       ___---  C
   D ------------------- C              D ---
                                              + = centre of the image
```

### The steps, for every frame

1. **Find the border.** It is a white band with black around it, easy to tell apart.
2. **Find the four corners.** It does not just look for the corner: it fits a line along each side and takes the points where they
   cross. Using hundreds of points per side, the result is finer than a single pixel. When it also sees the inner edge of the border
   there are eight corners, and it can discard the wrong ones.
3. **Compute the transform.** It knows the real position of the corners on the screen, for example 0,0 at the top left and 1920,1080 at
   the bottom right. Four pairs of points are enough to derive the formula that maps **any** point of the image to the matching point of
   the screen.
4. **Apply the formula to the centre of the image.** The webcam is fixed to the gun, so the centre of what it sees is the aim point.
5. **Move the mouse there.**

### An example with numbers

The webcam produces 1280x720 images, so the centre is always (640, 360). Suppose it sees the screen corners here:

| Corner | In the image | On the screen |
|---|---|---|
| top left | 420, 170 | 0, 0 |
| top right | 900, 215 | 1920, 0 |
| bottom right | 890, 510 | 1920, 1080 |
| bottom left | 435, 545 | 0, 1080 |

The left side looks taller than the right: you are looking at the screen from the left. The formula says that the centre of the image
corresponds to point **760, 526** of the screen, and the shot goes there.

With a simple proportion, ignoring perspective, you would get about 874, 542: an error of more than 110 pixels. That is why the
homography is needed.

### Why you do not have to say where you are

Distance, angle and tilt of the gun are already in the shape the webcam sees. If you move, the corners change and so does the formula,
but the result is still the aim point. And it is computed from scratch for every frame, so errors do not add up.

### What the formula cannot know

The formula tells where the **webcam** looks, not the **barrel**. If the two do not match, two different errors appear:

- **Angle:** the webcam is mounted slightly crooked. The farther you are, the more the shot is offset.
- **Offset:** the webcam sits a few centimetres above or beside the barrel. The offset on the screen stays about the same at any distance.

Both can be corrected, but they have to be measured with the gun assembled. That is the job of the planned calibration.
