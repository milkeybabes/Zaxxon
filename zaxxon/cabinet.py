"""The cabinet: puts the game, the picture, the sound and the best scores together."""
import random
from pathlib import Path

from . import config, frame, roms
from .memory import m, sounds, SHIP, TOP, MODE, STEP
from .ship import FUEL
from .sound import Sound
from .video import Video

STICK = {'right': 1, 'left': 2, 'down': 4, 'up': 8, 'fire': 16}
KEYS = {'start1': 4, 'start2': 8}
SCORES = 0x6100, 0x617E


class Game:
    def __init__(self, path, cfg, scores=None, samples=None, initial_spins=0):
        rom = path if isinstance(path, dict) else roms.load(path)
        m[:0x5000] = rom['program'].tobytes()
        self.video = Video.restored(rom, m) if 'strip' in rom else Video(rom, m)
        self.sound = Sound(roms.load_samples(samples, int(cfg['sound']['rate'])) if samples else {}, float(cfg['sound']['volume']))
        self.samples_per_picture = int(cfg['sound']['rate']) / 60
        self.left_over = 0.0
        self.climb = bool(cfg['game']['up_means_climb'])
        self.invincible = bool(cfg['game']['invincible'])
        self.stick = self.keys = 0
        self.coin = self.handover = False
        self.scores = scores
        frame.power_on()
        m[frame.SPINS] = initial_spins
        m[0xC002], m[0xC003] = config.switches(cfg['game'])
        self.play_sounds()
        self.tick()
        self.load()

    def controls(self, held):
        if self.climb:
            held = {{'up': 'down', 'down': 'up'}.get(n, n) for n in held}
        self.stick = sum(v for n, v in STICK.items() if n in held)
        self.keys = sum(v for n, v in KEYS.items() if n in held)
        coin = 'coin' in held
        self.new_coin = self.new_coin or (coin and not self.coin)
        self.coin = coin

    new_coin = False

    def tick(self):
        """one picture"""
        # The double clear on a two-player life loss crosses one vblank on Rev D.
        if self.handover:
            self.handover = False
            return
        lost = m[MODE] == 3 and m[STEP] == 17
        frame.picture(self.stick, self.stick, self.keys, 32 if self.new_coin else 0)
        self.handover = lost and m[STEP] == 20
        self.new_coin = False
        if self.invincible:
            if m[SHIP + 7] in (1, 2):
                m[SHIP + 7] = 0
            if m[FUEL] < 0x20:
                m[FUEL] = 0x7F
        self.play_sounds()
        # the original counted its idle rounds until the next picture came, and made its luck from that
        frame.between_pictures(random.randrange(256))

    def play_sounds(self):
        for port, v in sounds:
            self.sound.write(port, v)

    def hear(self, drift=0.0):
        n = self.samples_per_picture * (1 + drift) + self.left_over
        self.left_over = n - int(n)
        return self.sound.make(int(n))

    # ------------------------------------------------------------------------- the best scores
    def load(self):
        try:
            d = Path(self.scores).read_bytes() if self.scores else b''
        except OSError:
            return
        n = SCORES[1] - SCORES[0]
        if len(d) == n + 3:
            m[SCORES[0]:SCORES[1]] = d[:n]
            m[TOP:TOP + 3] = d[n:]
            frame.task(2, 2)

    def save(self):
        if self.scores and not any(m[0x610F + 21 * i] for i in range(6)):            # not while a name is being written
            d = bytes(m[SCORES[0]:SCORES[1]] + m[TOP:TOP + 3])
            try:
                p = Path(self.scores)
                if not p.exists() or p.read_bytes() != d:
                    p.write_bytes(d)
            except OSError:
                pass
