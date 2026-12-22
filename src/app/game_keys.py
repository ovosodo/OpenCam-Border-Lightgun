"""Temporary game keys on the keyboard, handy with the left hand alone next to the space bar.
V = reload / action, C = Start, X = coin: they are added to the normal MAME ones with a -ctrlr file.
In games that reload by shooting off screen the app does it: aim at the edge, shot, back to the aim."""
from core.config import ROOT

ACTION_VK, START_VK, COIN_VK, EXIT_VK = 0x56, 0x43, 0x58, 0x1B          # V, C, X, Esc
# key, button of the mouse mounted in the gun (app/gun_buttons.py), action
KEYS_TEXT = (("Space", "left", "shoot"), ("V", "right", "reload, grenade, pedal"), ("C", "middle", "Start, pause"),
             ("X", "middle", "coin"), ("Esc", "middle 1.5 s", "quit the game"))
# reload = shot off screen (from the MAME drivers and the game guides, see docs/GUN_CONTROLS.md)
EDGE_RELOAD = {"vcop2", "hotd", "lethalen", "area51", "area51mx", "maxforce", "le2"}
CTRLR = "opencam"
PORTS = (("P1_BUTTON2", "KEYCODE_LALT OR MOUSECODE_1_BUTTON3 OR GUNCODE_1_BUTTON2 OR KEYCODE_V"),
         ("START1", "KEYCODE_1 OR JOYCODE_1_START OR KEYCODE_C"),
         ("COIN1", "KEYCODE_5 OR JOYCODE_1_SELECT OR KEYCODE_X"))
AIM_S, DOWN_S, END_S = 0.05, 0.13, 0.17                   # timing of the shot at the edge: aim, press, release, end


def write_ctrlr():
    """Writes the key file for MAME; returns the parameters to add at start-up."""
    folder = ROOT / "mame" / "ctrlr"
    folder.mkdir(parents=True, exist_ok=True)
    ports = "".join(f'<port type="{t}"><newseq type="standard">{seq}</newseq></port>\n' for t, seq in PORTS)
    (folder / f"{CTRLR}.cfg").write_text(
        f'<?xml version="1.0"?>\n<mameconfig version="10">\n<system name="default">\n<input>\n{ports}</input>\n</system>\n'
        "</mameconfig>\n", encoding="utf-8")
    return ["-ctrlrpath", str(folder), "-ctrlr", CTRLR]


class EdgeReload:
    """Automatic shot at the top edge of the screen. step() returns None if no shot is in progress."""
    def __init__(self, monitor):
        self.x, self.start, self.was_down = monitor["w"] / 2.0, None, False

    def step(self, now, key_down, allowed):
        """(aim, pressed) during the shot. One shot per key press."""
        if allowed and key_down and not self.was_down and self.start is None:
            self.start = now
        self.was_down = key_down
        if self.start is None:
            return None
        t = now - self.start
        if t >= END_S:
            self.start = None
            return None
        return (self.x, 0.0), AIM_S <= t < DOWN_S
