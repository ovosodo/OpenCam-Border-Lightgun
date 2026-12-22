# Roadmap — OpenCam Border Lightgun

Order revised from the original plan: the optics (webcam) are the biggest risk, so they had to be validated **before** investing in the
final Win32 overlay.

| Phase | Contents | Output | Status |
|---|---|---|---|
| 0 | Repository, licence and reuse research | `docs/CODE_REUSE.md` | preliminary done |
| 0.5 | **Optical PoC**: full-screen border, detection, homography, skewed grid, crosshair, FPS/timings, CSV | `main.py` | done |
| 1 | Click-through Win32 overlay, persistent topmost, watchdog, emergency shortcut, Windows test matrix. Exclusive full screen: document ReShade `border.fx` and RTSS (as the Sinden does) | `overlay/` | done (overlay, ReShade) |
| 2 | Robust detection: partial border (side lines + intersections), false positives, confidence, comparison of algorithms | `detectors/` | largely done |
| 3 | Comparison of reference modes (white, white/black, corners, colours, ArUco, border with identifiers) | `docs/BENCHMARKS.md` | to do |
| 4 | Quick one-point calibration (shot at the centre, like the Sinden), then optical (ChArUco) and 9-point, 4:3 play area inside 16:9, camera presets, parallax, filters | `core/calibration.py` | to do |
| 5 | Windows app with tooltips, tray, profiles, absolute mouse (SendInput) | `app/`, `ui/`, `output/` | done (Tkinter) |
| 6 | MAME / RetroArch: native border via shader/bezel (preferred to the overlay: it does not cover the game and adds no latency), input | `docs/MAME.md` | MAME done; other emulators added |
| 7 | Hardware: mini webcam, trigger, 3D-printed shell | `docs/lightgun-model_files/` | in progress (USB mouse inside the gun) |
| 8 | Two guns | — | to do |

## Acceptance criteria for phase 0.5 (optical PoC)
- [x] Synthetic test: 40 poses, 0 failures, mean error < 1 screen px (measured: 0.71 px, max 1.28 px).
- [x] With the real webcam the border is recognised ("full ring") at playing distance.
- [x] The skewed grid follows the webcam movements without visible jumps.
- [x] The crosshair falls where the centre of the webcam points (visual check).
- [x] Real webcam FPS and processing time recorded.
- [ ] Minimum recognised border thickness, recorded for 60 cm and 100 cm.

Decision: the Wii sensor bar (2 groups of 3 IR LEDs) always goes **above** the monitor, used as an extra reference besides the border
(calibrated from the border; without the border, "Wiimote-style" aiming from 2 points). It is optional and off by default.

See `docs/SINDEN.md` for how the Sinden is used and what we adopt.

## Numbers to keep in mind (theoretical, to verify)
- 20" 4:3 monitor ≈ 40.6 × 30.5 cm. At 60 cm, aiming at a corner and wanting to see the whole border, you need about 68° horizontal and
  54° vertical field of view. Many webcams have 60-78° **diagonal**: at the corners and up close, reconstructing a partial border
  (phase 2) is necessary.
- The Sinden recommends playing at 1.5-2× the screen width: for the 20" 4:3 about 61-81 cm, in line with our target.
- The latency of cheap UVC webcams often exceeds 50 ms: measure it before setting targets.
