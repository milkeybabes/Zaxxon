"""The picture: the slanted playfield, 32 sprites, and the text on top.

The machine used an ordinary monitor, standing on its side. The map is stored as a straight strip, 256 dots wide and 4096 lines long. Every
line of the monitor starts half a dot further than the one before (`SLANT` below); turned upright, that is Zaxxon's famous slant.
"""
import numpy as np

W, H = 224, 256                                      # as you see it, upright


def tiles(rom, planes):
    """8 x 8 dots each; every plane gives one bit of the colour"""
    bits = np.unpackbits(rom.reshape(planes, -1, 1), axis=2).reshape(planes, -1, 8, 8)
    return sum(bits[i] << i for i in range(planes)).astype(np.uint8)


class Video:
    def __init__(self, rom, m):
        self.m = np.frombuffer(m, np.uint8)
        self.letters = tiles(rom['letters'], 2)
        blocks = tiles(rom['blocks'], 3)
        s = tiles(rom['sprites'], 3).reshape(-1, 4, 4, 8, 8).transpose(0, 1, 3, 2, 4).reshape(-1, 32, 32)
        self.sprites = [[(p, p > 0) for p in (q, q[:, ::-1], q[::-1], q[::-1, ::-1])] for q in s.astype(np.int16)]
        a = rom['map']
        n = len(a) // 2
        code = a[:n] | (a[n:] & 3).astype(int) << 8
        colour = (a[n:] >> 4) * 8
        self.strip = (blocks[code] + colour[:, None, None]).reshape(512, 32, 8, 8).transpose(0, 2, 1, 3).reshape(4096, 256).astype(np.int16)
        c = rom['colours'][:256].astype(int)
        r = (c & 1) * 33 + (c >> 1 & 1) * 71 + (c >> 2 & 1) * 151         # what the resistors make of each bit
        g = (c >> 3 & 1) * 33 + (c >> 4 & 1) * 71 + (c >> 5 & 1) * 151
        b = (c >> 6 & 1) * 79 + (c >> 7) * 168
        self.palette = (r << 16 | g << 8 | b).astype(np.uint32)
        k = np.arange(1024)
        self.text_colour = np.kron((rom['colours'][256:][k % 32 + k // 128 * 32] & 15).reshape(32, 32) * 8, np.ones((8, 8), np.int16))
        self.setup_scanlines()

    @classmethod
    def restored(cls, data, m):
        v = cls.__new__(cls)
        v.m = np.frombuffer(m, np.uint8)
        v.letters, v.strip = data['letters'], data['strip']
        v.palette, v.text_colour = data['palette'], data['text_colour']
        v.sprites = [[(p, p > 0) for p in (q, q[:, ::-1], q[::-1], q[::-1, ::-1])]
                     for q in data['pictures']]
        v.setup_scanlines()
        return v

    def setup_scanlines(self):
        y, x = np.mgrid[0:256, 0:256]
        self.lines = np.arange(256)
        self.slant = x + 0x40 - (y >> 1) - 1 & 255

    def draw(self):
        """the picture as it hangs in the cabinet, 0x00RRGGBB"""
        m = self.m
        if m[0xFFFB] & 1:
            place = (int(m[0xFFF9]) & 7) << 8 | int(m[0xFFF8])
            first = (place << 1 ^ 0xFFF) + 1
            p = np.take_along_axis(self.strip[self.lines + first & 4095], self.slant, 1)
            if m[0xFFFA] & 1:
                p = p + 128                                              # the red flashes of a crash
        else:
            p = np.zeros((256, 256), np.int16)
        for a in range(0xA07C, 0x9FFF, -4):
            y, code, colour, x = m[a:a + 4].tolist()
            y, x = -y - 17 & 255, x - 16 & 255
            s, on = self.sprites[code & 63][code >> 6]
            s = s + (colour & 31) * 8
            for top in (y, y - 256):                                     # what leaves on one side comes in again on the other
                for left in (x, x - 256):
                    a0, b0 = max(0, -top), max(0, -left)
                    a1, b1 = min(32, 256 - top), min(32, 256 - left)
                    if a1 > a0 and b1 > b0:
                        np.copyto(p[top + a0:top + a1, left + b0:left + b1], s[a0:a1, b0:b1], where=on[a0:a1, b0:b1])
        t = self.letters[m[0x8000:0x8400]].reshape(32, 32, 8, 8).transpose(0, 2, 1, 3).reshape(256, 256)
        np.copyto(p, t + self.text_colour + (128 if m[0xFFF1] & 1 else 0), where=t > 0, casting='unsafe')
        return self.palette[p[16:240][::-1]]              # turned upright: first index across, second down
