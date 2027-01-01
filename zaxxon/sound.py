"""The sound board: no chip, only circuits, each switched by one wire. Here every wire plays a recording of its circuit, the way MAME does it.

A wire is active when it is 0. Some sounds go on for as long as the wire is held, the others play once.
"""
import numpy as np

# port, bit: recording, goes on and on, may start again while it still plays
WIRES = {(0, 2): ('05', True, True), (0, 3): ('04', True, True),                # the ship's engine, in space and over the ground
         (0, 4): ('03', True, True), (0, 5): ('02', False, True),               # homing missile, missile from a silo
         (0, 6): ('01', True, True), (0, 7): ('00', True, True),                # electric barrier, robot
         (1, 4): ('11', False, True), (1, 5): ('10', False, False), (1, 7): ('08', False, True),      # small and big explosion, your shot
         (2, 0): ('23', False, True), (2, 2): ('21', False, True), (2, 3): ('20', False, False)}      # enemy shot, target, fuel alarm


class Sound:
    def __init__(self, samples, volume=100):
        self.samples = samples
        self.gain = volume / 100 * 0.25  # Match the reference sample mixer at 100%.
        self.ports = [0, 0, 0]
        self.playing = {}                            # wire -> position
        self.engine = 1.0

    def write(self, port, v):
        v &= 0xFF
        old, self.ports[port] = self.ports[port], v
        if port == 0:
            self.engine = 0.5 + 0.157 * (v & 3)
        for bit in range(8):
            if (old ^ v) >> bit & 1 and (port, bit) in WIRES:
                name, loop, again = WIRES[port, bit]
                if v >> bit & 1:
                    if loop:
                        self.playing.pop((port, bit), None)
                elif name in self.samples and (again or (port, bit) not in self.playing):
                    self.playing[port, bit] = 0

    def make(self, n):
        """the next n samples, for both sides"""
        mix = np.zeros(n, np.float32)
        for wire, at in list(self.playing.items()):
            name, loop, _ = WIRES[wire]
            s = self.samples[name]
            g = self.engine if wire in ((0, 2), (0, 3)) else 1.0
            if loop:
                mix += s[(np.arange(n) + at) % len(s)] * g
                self.playing[wire] = (at + n) % len(s)
            else:
                k = min(n, len(s) - at)
                mix[:k] += s[at:at + k] * g
                if at + n >= len(s):
                    del self.playing[wire]
                else:
                    self.playing[wire] = at + n
        x = np.clip(mix * self.gain, -32767, 32767).astype(np.int16)
        return np.repeat(x[:, None], 2, 1)
