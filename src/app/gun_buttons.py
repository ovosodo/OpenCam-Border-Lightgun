"""Pulsanti di un mouse montato nella pistola. Il sinistro spara da sé (è un vero clic di Windows). Nei giochi destro e centrale
diventano i tasti di app/game_keys.py: destro = ricarica / azione; centrale breve = moneta e Start; centrale lungo = esci.
Vale per qualunque mouse collegato, ma solo con un gioco in primo piano: altrove i pulsanti restano quelli normali."""
from app.game_keys import ACTION_VK, COIN_VK, EXIT_VK, START_VK

LONG_S = 1.5                          # centrale tenuto così a lungo = esci dal gioco
PRESS_S = 0.20                        # durata dei tasti mandati al gioco
CREDIT_S = 0.6                        # dalla moneta allo Start: il gioco deve prima contare il credito


class GunButtons:
    """Dallo stato dei pulsanti ai tasti da tenere premuti."""

    def __init__(self):
        self.since, self.done, self.queue = None, False, []          # queue: (tasto, inizio, fine)

    def step(self, now, right, middle, coin):
        """Insieme dei tasti da tenere premuti adesso. coin: il gioco vuole la moneta prima dello Start (MAME)."""
        if middle:
            if self.since is None:
                self.since, self.done = now, False
            elif not self.done and now - self.since >= LONG_S:
                self.done = True
                self.queue = [(EXIT_VK, now, now + PRESS_S)]
        elif self.since is not None:
            if not self.done:
                start = now + (CREDIT_S if coin else 0.0)
                self.queue = [(START_VK, start, start + PRESS_S)] + ([(COIN_VK, now, now + PRESS_S)] if coin else [])
            self.since = None
        self.queue = [q for q in self.queue if now < q[2]]
        return {vk for vk, a, _ in self.queue if a <= now} | ({ACTION_VK} if right else set())

    def reset(self):
        self.__init__()
