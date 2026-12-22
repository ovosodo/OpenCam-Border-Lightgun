# Code reuse — preliminary analysis (2026-12-13)

Copies without git history in `references/` (local only). "Commit" = HEAD cloned that day.

| Project | Commit / date | Licence | Language | What it does | Reuse | Reason |
|---|---|---|---|---|---|---|
| hex-plex/Light-Gun | 1187b25 / 2021-06-11 | MIT | Python (Win), C (Raspberry) | LEDs/reference points + pose estimation | Study only, possibly the STL `light_gun.stl` | Physical references, small and dated code; OpenCV's homography covers our case |
| ali-raheem/WebCamLightGunAI | 29e5f6f / 2023-04-26 | MIT | Python | Detects the monitor with a Coral TPU model (box only, no perspective), pyautogui | Excluded | Depends on AI/TPU and does not compute perspective; against the requirements |
| zain-noman/OpenCV-ArUco-LightGun | 3433acc / 2020-09-14 | **no licence found** | Python | ArUco + calibration | Study only, no copying | Without a licence reuse is not allowed; the ArUco functions are in OpenCV anyway |
| TeamOpenFIRE/OpenFIRE-Firmware | 8b651a2 / 2026-04-19 | LGPL-2.1 | C++ (Arduino) | IR light gun firmware: calibration, HID, trigger, off screen | To evaluate in phase 5/7 | Useful for HID and trigger on Pro Micro/RP2040 |
| trzy/PixArt | 4abb867 / 2021-09-14 | **no licence at the root** | C/Python | PixArt IR sensor tracking | Study only | Different sensor, unclear licence |
| OpenCV | 4.10.0.84 (wheel) | Apache-2.0 | C++/Python | Contours, fitLine, homographies, calibration, ArUco | **Used** | Base library |
| NumPy | 2.1.3 (wheel) | BSD-3-Clause | Python/C | Numerical computing | **Used** | Base library |

Not cloned (too large, to be consulted only if a specific phase needs them): OpenCV sources, PowerToys, ReShade, OBS Studio, RetroArch,
MAME.

Written in-house, because short and without suitable ready alternatives: corner ordering, side refinement by line intersection, One Euro
Filter (from the paper by Casiez et al., 2012).

Projects using the same white-border principle, found later (none of their code was used): see "Related projects" in the README.
