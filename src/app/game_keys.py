"""Tasti di gioco provvisori sulla tastiera, comodi con la sola mano sinistra accanto alla barra spaziatrice.
V = ricarica / azione, C = Start, X = moneta: si aggiungono a quelli normali di MAME tramite un file -ctrlr.
Nei giochi che si ricaricano sparando fuori schermo è l'app a farlo: mira sul bordo, colpo, ritorno alla mira."""
from core.config import ROOT

ACTION_VK, START_VK, COIN_VK, EXIT_VK = 0x56, 0x43, 0x58, 0x1B          # V, C, X, Esc
# tasto, pulsante del mouse montato nella pistola (app/gun_buttons.py), azione
KEYS_TEXT = (("Spazio", "sinistro", "sparo"), ("V", "destro", "ricarica, granata, pedale"), ("C", "centrale", "Start, pausa"),
             ("X", "centrale", "moneta"), ("Esc", "centrale 1,5 s", "esci dal gioco"))
# ricarica = sparo fuori schermo (dai driver di MAME e dalle guide dei giochi, vedi docs/COMANDI_PISTOLA.md)
EDGE_RELOAD = {"vcop2", "hotd", "lethalen", "area51", "area51mx", "maxforce", "le2"}
CTRLR = "opencam"
PORTS = (("P1_BUTTON2", "KEYCODE_LALT OR MOUSECODE_1_BUTTON3 OR GUNCODE_1_BUTTON2 OR KEYCODE_V"),
         ("START1", "KEYCODE_1 OR JOYCODE_1_START OR KEYCODE_C"),
         ("COIN1", "KEYCODE_5 OR JOYCODE_1_SELECT OR KEYCODE_X"))
AIM_S, DOWN_S, END_S = 0.05, 0.13, 0.17                   # tempi del colpo sul bordo: mira, premi, rilascia, fine


def write_ctrlr():
    """Scrive il file dei tasti per MAME; restituisce i parametri da aggiungere all'avvio."""
    folder = ROOT / "mame" / "ctrlr"
    folder.mkdir(parents=True, exist_ok=True)
    ports = "".join(f'<port type="{t}"><newseq type="standard">{seq}</newseq></port>\n' for t, seq in PORTS)
    (folder / f"{CTRLR}.cfg").write_text(
        f'<?xml version="1.0"?>\n<mameconfig version="10">\n<system name="default">\n<input>\n{ports}</input>\n</system>\n'
        "</mameconfig>\n", encoding="utf-8")
    return ["-ctrlrpath", str(folder), "-ctrlr", CTRLR]


class EdgeReload:
    """Colpo automatico sul bordo alto dello schermo. step() restituisce None se non c'è un colpo in corso."""
    def __init__(self, monitor):
        self.x, self.start, self.was_down = monitor["w"] / 2.0, None, False

    def step(self, now, key_down, allowed):
        """(mira, premuto) durante il colpo. Un colpo per ogni pressione del tasto."""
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
