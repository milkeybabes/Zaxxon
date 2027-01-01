"""Linear input playback. Only joystick bits and Z80 idle counts are recorded."""
from .memory import m, SPINS
from .cabinet import STICK

class Replay:
    def __init__(self, directory, name):
        from struct import iter_unpack
        self.idle = [0] + [k for k, in iter_unpack('<H', (directory / (name+'.idle')).read_bytes())]
        self.sticks = [0] + list(map(int, (directory / (name+'.txt')).read_text().split())) + [0]*330
        self.frame = 4
        assert len(self.idle) == len(self.sticks)

    def advance(self, game):
        self.frame += 1
        n = self.frame
        m[SPINS] = self.idle[n]
        keys = {k for k,mask in STICK.items() if self.sticks[n-2] & mask}
        if n == 302:
            keys.add('coin')
        if 402 <= n < 407:
            keys.add('start1')
        game.controls(keys)
        game.tick()

    def done(self):
        return self.frame >= len(self.idle)-2
