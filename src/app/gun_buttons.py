"""Buttons of a mouse mounted in the gun. The left one shoots by itself (it is a real Windows click). In games right and middle
become the keys of app/game_keys.py: right = reload / action; short middle = coin and Start; long middle = quit.
It works with any connected mouse, but only with a game in the foreground: elsewhere the buttons stay the normal ones."""
from app.game_keys import ACTION_VK, COIN_VK, EXIT_VK, START_VK

LONG_S = 1.5                          # middle held this long = quit the game
PRESS_S = 0.20                        # duration of the keys sent to the game
CREDIT_S = 0.6                        # from coin to Start: the game must count the credit first


class GunButtons:
    """From the button state to the keys to hold down."""

    def __init__(self):
        self.since, self.done, self.queue = None, False, []          # queue: (key, start, end)

    def step(self, now, right, middle, coin):
        """Set of keys to hold down now. coin: the game wants a coin before Start (MAME)."""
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
