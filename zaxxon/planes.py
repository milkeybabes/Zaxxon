"""The enemy planes in space, their shots, and the homing missile and the robot, which steer in the same way.

A plane (at 66E0, 32 bytes each): +2 +5 place on the screen, +3 picture, +6 height in steps, +7 what it is doing, +8 +9 place along the
course (fraction, dots), +10 +11 place across, +12 height, +13 its number in a group (1, 2, 4), +16 how it steers now, +17 how it wants to
steer, +18 +19 +20 how fast for the three axes, +27 +28 +29 their timers, +30 its box.
Steering bits: 0 1 away from or towards us, 2 3 left or right, 4 5 up or down.
"""
from .memory import *

ACTIVE = 0x620B                 # planes in the air
NUMBERS = 0x620E                # which of the numbers 1, 2, 4 are taken
SHOTS_OUT = 0x6287
STEPS = 0x1E0E                  # waiting times while something gets faster


class Flight:
    """position and steering of one object, in 1/256 dots"""
    __slots__ = 'x', 'along', 'across', 'now', 'want'

    def __init__(self, x):
        self.x = x
        self.along = word(x + 8)
        self.across = word(x + 10)
        self.now = m[x + 16]
        self.want = m[x + 17]

    def lost(self):
        """over the edge of the world"""
        self.along = self.along & 0xFF | 0xFF00
        self.across &= 0xFF
        leave(self.x)

    def store(self):
        x = self.x
        setword(x + 8, self.along)
        setword(x + 10, self.across)
        m[x + 2] = m[x + 9]
        m[x + 5] = m[x + 11]

    # each axis gets faster in 8 steps, and slower again before it changes its direction
    def _speed(self, bits, speed, timer):
        """true if it moves in this picture"""
        x = self.x
        v = self.want & bits
        if (self.now ^ v) & bits:
            if m[x + timer]:
                if v and dec(x + timer) == 0:
                    pass
                else:
                    dec(x + timer)
                    return False
            if inc(x + speed) > 7:
                m[x + speed] = 8
                m[x + timer] = 7
                self.now = self.now & (0x3F if bits != 0x30 else 0x0F) & ~bits | self.want & (0xF0 if bits == 0x30 else bits)
                return False
        else:
            if not self.now & (0xF0 if bits == 0x30 else bits):
                return False
            if m[x + timer] and dec(x + timer):
                return False
            if m[x + speed] == 0:
                return True
            dec(x + speed)
        m[x + timer] = m[STEPS + m[x + speed]]
        return True

    def fore_and_aft(self):
        if not self._speed(3, 18, 27):
            return
        if self.now & 1:
            v = m[0x1DCE + (m[self.x + 12] >> 3 & 7)]
            self.across = self.across + v & 0xFFFF
            if self.across >= 0xF000:
                return self.lost()
            self.along -= 0x100 | v << 1 & 0xFF
            if self.along < 0:
                self.lost()
        else:
            self.across = self.across - 0x100 & 0xFFFF
            self.along += 0x200
            if self.along > 0xFFFF:
                self.lost()

    def sideways(self):
        if not self._speed(12, 19, 28):
            return
        if self.now & 4:
            self.across = self.across + 0x80 & 0xFFFF
            self.along += 0xC0
        else:
            self.across -= 0x80
            self.along -= 0x100 + (self.across < 0)
            self.across &= 0xFFFF
        if not 0 <= self.along < 0x10000:
            self.lost()

    def up_and_down(self):
        x = self.x
        h = m[x + 12]
        if h < 8 or h >= 0x38:                        # not lower, not higher
            self.want &= 0x1F if h < 8 else 0x2F
            if not self.want:
                self.want = 1
                m[x + 3] = m[x + 6] + 0x10
                return
        if not (self.now ^ self.want) & 0x30 and not self.now & 0xF0:
            m[x + 3] = m[x + 6] + 0x10
            return
        if not self._speed(0x30, 20, 29):
            return
        m[x + 15] = ~m[x + 15] & 1
        if m[x + 15]:
            return
        up = self.now & 16
        n = h + 1 if up else h - 1
        if n < 0 or n > 0x3F:
            return
        m[x + 12] = n
        if n & 0xF0 != h & 0xF0:                      # the picture gets bigger or smaller, and so does the box
            setword(x + 30, word(x + 30) + (8 if up else -8))
        self.across = self.across + (0x100 if up else -0x100) & 0xFFFF
        m[x + 6] = n >> 4
        m[x + 3] = (n >> 4) + (0x14 if up else 0x10)
        if m[PLANES] < 3:                             # the last ones are always at your height
            m[x + 6] = m[SHIP + 6]


def leave(x):
    m[x + 7] = 17
    if m[PART]:
        m[LOOPS] &= ~0x10
        robot_off(x)


def robot_off(x):
    hide(x)
    m[x + 13] = m[0x628B] = m[x + 7] = 0


def fly(x):
    f = Flight(x)
    f.fore_and_aft()
    f.sideways()
    f.up_and_down()
    m[x + 16] = f.now
    f.store()
    return f


# ----------------------------------------------------------------------------- once in every picture
def planes():
    k = m[PART] & 3
    if k == 0:
        SATELLITE[m[0x64E7]]()
        waves()
        for a in (0x62BE, 0x62C0):
            if m[a]:
                dec(a)
        special_timer()
        group_timer()
        next_plane()
        for i in range(6):
            x = 0x66E0 + 32 * i
            STATES[m[x + 7]](x, 0x65F0 + 32 * i)
        plane_shots()
    elif k == 1:
        if m[0x6201] != 3:
            return
        m[ACTIVE] = m[NUMBERS] = 0
        for i in range(6):                            # the fortress is near: the rest flies away
            x = 0x66E0 + 32 * i
            if not m[x] & 1:
                continue
            s = m[x + 7]
            if s in (1, 2, 17):
                STATES[s](x, 0)
            else:
                m[x + 17] = 1
                fly(x)
                fly(x)
                if m[x + 9] <= 2 or m[x + 9] == 0xFF or m[x + 11] > 0xF0:
                    hide(x)
        plane_shots()
        plane_shots()
    else:
        if k == 3:
            for i in range(6):
                if not m[0x66E0 + 32 * i] & 1:
                    m[0x66E7 + 32 * i] = 0
            attack_time()
            special_time()
        m[0x6209] = 0x1E
        m[0x6207] = 0xB4 - 0x1E * (m[DIFFICULTY] or 256) & 0xFF
        start_waves()


def waves():
    if m[0x62C4]:
        if m[CLOCK] & 1 and m[0x62C5]:
            dec(0x62C5)
    elif word(0x62C2):
        setword(0x62C2, word(0x62C2) - 1)
    else:
        start_waves()


def start_waves():
    copy(0x1B8A, 0x62C2, 8)
    n = m[0x62E1] & 3
    if not n:
        n = m[0x62E1] = 1
    m[0x62C4] = n
    m[0x62BD] = 1


def attack_time():
    if m[PLANES] < 6:
        m[0x6284] = 5
    else:
        copy(0x28A0 + 2 * m[DIFFICULTY], 0x6284, 2)


def special_time():
    copy(0x28AE + 2 * m[DIFFICULTY], 0x6288, 2)


def special_timer():
    if word(0x6284):
        setword(0x6284, word(0x6284) - 1)
        if word(0x6288):
            setword(0x6288, word(0x6288) - 1)
            return
    m[0x6286] = 1


def group_timer():
    if dec(0x6207) == 0:
        m[0x6207] = 0xB4 - 0x1E * (m[DIFFICULTY] or 256) & 0xFF
        m[0x6208] = 8 >> (random() & 3 or 3)


def next_plane():
    if m[PLANES] and m[PLANES] > m[ACTIVE] and dec(0x6209) == 0:
        m[0x6209] = 0x1E
        for b in (1, 2, 4):
            if not m[NUMBERS] & b:
                m[0x620A] = b
                break


# ----------------------------------------------------------------------------- a new plane
def new_plane(x, t):
    """t: four bytes with place, picture, place across and height"""
    m[x + 2] = m[x + 9] = m[t]
    m[x + 8] = m[x + 10] = 0
    m[x + 4] = m[0x28E2 + (m[ROUND] & 7)]
    m[x + 3] = m[t + 1]
    m[x + 5] = m[x + 11] = m[t + 2]
    h = m[t + 3]
    m[x + 6] = h
    m[x + 12] = h << 4 & 0xFF | h >> 4
    setword(x + 30, 0x188B + (h << 3 & 0xFF | h >> 5))
    m[x] = 1
    random()
    shot_places(x)


def shot_places(x):
    """where this plane likes to shoot"""
    n = m[x + 13]
    m[x + 24] = (2 if n == 2 else 4 if n < 2 else 0) + (not m[CLOCK] & 1)


def blank(x):
    copy(0x1FAF, x + 16, 16)


def aims_high():
    """is the ship in the upper half?"""
    return int((m[SHIP + 2] >> 1) + m[SHIP + 5] < 0xC0)


def waiting(x, y):
    if m[0x62BD]:
        return column(x, y)
    if m[0x62C4]:
        return wave(x, y)
    n = m[0x620A]
    if not n:
        return
    d = m[DIFFICULTY]
    if m[PLANES] <= m[ACTIVE] or m[ACTIVE] >= (5 if d == 4 else 6 if d > 4 else 4 if d == 3 else 3):
        m[0x620A] = 0
        return
    if n & m[NUMBERS]:
        for n in (1, 2, 4):
            if not n & m[NUMBERS]:
                break
        else:
            return
    m[x + 13] = n
    m[NUMBERS] |= n
    blank(x)
    m[x + 7] = 3
    if d >= 4 and random() >= 7:
        t, m[x + 14] = (0x2868, 0xE0) if n == 2 else (0x2880, 0xE0) if n < 2 else (0x2850, 0xC0)
        b = m[CLOCK] & 1
        m[x + 17] = 2
    else:
        b = random() & 3
        if n == 2:
            t, m[x + 14], m[x + 17] = 0x2858, 0xE0, 1
        elif n < 2:
            t, m[x + 14], m[x + 17] = 0x2870, 0xE7, 8 if b < 2 else 1
        else:
            t, m[x + 14], m[x + 17] = 0x2840, 0xD0, 1 if b else 4
    inc(ACTIVE)
    m[0x620A] = 0
    new_plane(x, t + 4 * b)


def wave(x, y):
    """two or three planes one after the other, all on the same way"""
    n = m[0x62C4]
    if m[PLANES] < 4 or m[PLANES] <= m[ACTIVE]:
        return wave_over()
    m[0x6208] = m[NUMBERS]
    if m[NUMBERS] or m[0x62C5]:
        return
    if n != 1 and not m[0x62E0]:
        if m[ACTIVE] <= 3:
            inc(0x62E0)
        return
    blank(x)
    if inc(0x62C6) >= 4:
        return wave_over()
    b = m[x + 26] = m[0x62C7]
    m[0x62C7] = 0 if b == 2 else b + 1
    m[0x62C5] = 0 if n == 3 else 0x0F
    inc(ACTIVE)
    if n == 1:
        t = 0x20BB + 6 * b
        m[x + 7] = 4
        m[x + 25], m[x + 14] = m[t], m[t + 1]
        m[x + 17] = 1
        return new_plane(x, t + 2)
    t = (0x2073 if n == 2 else 0x2097) + 12 * b
    follow_steps(x, y, t)
    new_plane(x, t + 8)


def wave_over():
    m[0x62C4] = m[0x62E0] = 0
    inc(0x62E1)


def follow_steps(x, y, t):
    copy(t, y, 8)
    m[x + 7] = 6
    m[x + 17] = 1


def column(x, y):
    """four planes in a row, on a way that is written down step by step"""
    m[0x6208] = 7
    n = m[ACTIVE]
    if m[PLANES] < 0x10 or m[PLANES] <= n:
        return column_over()
    if m[0x62BE]:
        return
    if not m[0x62E2]:
        if n <= 2:
            inc(0x62E2)
        return
    blank(x)
    if m[0x62BC] == 4:
        return column_over()
    k = m[x + 23] = m[0x62BC] & 3
    inc(0x62BC)
    m[0x62BE] = 0x1E
    m[x + 7] = 10
    m[x + 17] = 1
    if k == 0:
        m[0x62BF] = aims_high()
    way, t = (0x470F, 0x217F) if m[0x62BF] else (0x450F, 0x216F)
    m[x + 21], m[x + 22] = way >> 8, way & 0xFF
    inc(ACTIVE)
    new_plane(x, t + 4 * k)


def column_over():
    for a in (0x62BC, 0x62E2, 0x62BE, 0x62BD):
        m[a] = 0


# ----------------------------------------------------------------------------- what a plane can be doing
def shot_down(x, y=0):
    special_time()
    n = m[PLANES]
    m[PLANES] = n - 1 - (6 if n & 15 == 0 else 0) & 0xFF
    planes_left()
    task(0, 2)
    m[NUMBERS] &= ~m[x + 13]
    m[ONCE] |= 0x10
    m[x + 3] = m[x + 6] + 0x2C
    m[x + 4] = 0
    m[x + 25], m[x + 26] = 15, 4
    m[x + 7] = 2
    drift(x)


def drift(x):
    if exploding():
        return
    if m[x + 2] < 2 or m[x + 5] == 0xEF:
        if m[x + 2] >= 2:
            m[x + 2] -= 2
        gone(x)
    else:
        m[x + 2] -= 2
        inc(x + 5)


def gone(x):
    m[x + 2] = 0xFF
    m[x + 7] = 17


def bursting(x, y=0):
    drift(x)
    if dec(x + 25):
        return
    if not next_burst(x):
        gone(x)


def next_burst(x):
    """the pictures of an explosion"""
    n = dec(x + 26)
    if n == 0:
        return False
    if n == 2:
        inc(x + 3)
    else:
        dec(x + 3, 1 if n > 2 else 2)
    m[x + 25] = 15
    return True


def comes(x, y):
    fly(x)
    if m[x + 9] in (m[x + 14], m[x + 14] + 1 & 0xFF):
        m[x + 7] = 7
        m[x + 17] = 0x20


def dives(x, y):
    fly(x)
    if m[x + 12] <= 8:
        m[x + 7] = 5
        m[x + 17] = 0x10
    elif m[x + 14] >= m[x + 2]:
        m[x + 17] = 0x20


def flies_low(x, y):
    fly(x)
    m[x + 17] = 0x10 if m[x + 12] <= 8 else 0x20
    if dec(x + 25):
        return
    if m[x + 26] == 0:
        m[0x62C8] = aims_high()
    follow_steps(x, y, 0x22AB if m[0x62C8] else 0x22B3)


def on_steps(x, y):
    """y holds pairs: how long, how to steer"""
    f = fly(x)
    next_step(x, y, f)


def next_step(x, y, f):
    try_shot(x, f.along >> 8)
    if dec(y):
        return
    e = m[x + 22]
    m[y] = m[y + e & 0xFFFF]
    m[x + 17] = m[(y & 0xFF00) | (y + e + 1 & 0xFF)]
    m[x + 22] = e + 2 & 0xFF


def waits_for_order(x, y):
    """flies beside the others until it is its turn"""
    n = m[0x6208]
    if n and (n & m[x + 13] or not n & m[NUMBERS]):
        m[0x6208] = 0
        if m[0x6286]:
            m[x + 7] = 15
            m[0x6286] = 0
            free_number(x)
            attack_time()
            random()
            shot_places(x)
        else:
            t = 0x28CA if m[DIFFICULTY] >= 4 else 0x28BA
            m[x + 7] = m[t + (random() & 15)]
            if m[x + 7] != 8:
                free_number(x)
    h = m[x + 12]
    if h < 0x0C:
        m[x + 17] = 0x10
    elif h >= 0x34:
        m[x + 17] = 0x20
    f = fly(x)
    if 0x48 - m[SHIP + 0x17] & 0xFF == m[x + 12] and m[DIFFICULTY] >= 3:
        shoot(x)


def free_number(x):
    m[NUMBERS] &= ~m[x + 13]
    m[x + 13] = 0


def to_our_height(x, y):
    fly(x)
    h = m[SHIP + 6]
    if h != m[x + 6]:
        m[x + 17] = 0x20 if h < m[x + 6] else 0x10
        return
    free_number(x)
    c = (m[x + 2] - m[SHIP + 2] & 0xFF) >> 1
    d = (c + m[x + 5] & 0xFF) - m[SHIP + 5]
    b = abs(d)
    odd = m[CLOCK] & 1
    m[x + 7] = 9
    if d < 0 and odd or d >= 0 and not odd:
        r = (random() & 15) - c & 0xFF
        steps = (r, 0xFF, 5, 0xFF, 5) if d < 0 else (r, 0xFF, 9, 0xFF, 1)
    elif d < 0:
        steps = (0x10, (random() & 15) + b + 0x15 & 0xFF, 5, 0xFF, 9)
    else:
        steps = (0x10, (m[CLOCK] & 15) + b + 0x15 & 0xFF, 9, 0xFF, 5)
    m[y:y + 5] = bytes(steps)
    m[x + 17] = 1
    shot_places(x)


def attacks(x, y):
    f = fly(x)
    d = f.along >> 8
    if d == 0xFF:
        m[x + 7] = 17
    elif (-((0xFF - d >> 1) + 1) & 0xFF) < f.across >> 8:
        if m[DIFFICULTY] >= 3:
            n = m[x + 16] & 15
            m[x + 17] = 4 if n == 4 else 2 if n < 4 else 8
        m[x + 7] = 16
    else:
        next_step(x, y, f)


def on_rails(x, y):
    """the column: one byte for each picture, two signed numbers of four bits. 66h-67h-76h-77h are commands"""
    a = m[x + 21] << 8 | m[x + 22]
    v = m[a]
    if v == 0x77:                                     # from here on it flies by itself
        m[x + 3] = m[x + 6] + 0x10
        m[x + 12] = m[x + 6] << 4 & 0xFF
        m[x + 7], m[x + 17], m[x + 16], m[x + 18] = 16, 1, 1, 0
        return leaves(x, y)
    if v == 0x66:                                     # other picture and height
        m[x + 3], m[x + 6] = m[a + 1], m[a + 2]
        a += 3
    elif v == 0x67:
        a = word(a + 1)
    elif v == 0x76:                                   # here the ways part, in later rounds
        a += 1
        k, r = m[x + 23], m[ROUND]
        other = None
        if r == 2:
            other = {1: (0x48C9, 0x46B6), 3: (0x4831, 0x4630)}.get(k)
        elif r >= 3 and k >= 2:
            other = 0x4801, 0x4601
        if other:
            a = other[0] if m[a] == 0x55 else other[1]
            m[x + 23] = 0
        else:
            a += 1
    v = m[a]
    a += 1
    m[x + 21], m[x + 22] = a >> 8, a & 0xFF
    d = m[x + 9] + ((v >> 4 ^ 8) - 8) & 0xFF
    h = m[x + 11] + ((v & 15 ^ 8) - 8) & 0xFF
    if not 3 <= d < 0xFE or h >= 0xF0:
        return leave(x)
    m[x + 2] = m[x + 9] = d
    m[x + 5] = m[x + 11] = h
    try_shot(x, d)


def hunts(x, y):
    """goes for the ship"""
    f = fly(x)
    try_shot(x, f.along >> 8)
    h = m[SHIP + 6]
    m[x + 17] = 1 | (0 if h == m[x + 6] else 0x20 if h < m[x + 6] else 0x10)
    c = m[SHIP + 5] + 0x0E & 0xFF
    a = (m[SHIP + 2] - 0x1B & 0xFF) - (f.along >> 8)
    if a >= 0:
        return
    v = (-a >> 1) + (f.across >> 8)
    few = m[PLANES] < 6
    if v > 0xFF:
        n = -0x180 if few else -0x100
    elif v < c:
        n = 0x20 if c - v < 4 else 0x190 if few else 0x100
    else:
        n = -0x20 if v - c < 4 else -0x180 if few else -0x100
    f.across = f.across + n & 0xFFFF
    f.store()


def leaves(x, y):
    f = fly(x)
    if f.along >> 8 == 0xFF or f.across >> 8 == 0xF0:
        gone(x)


def place_free(x, y=0):
    m[x] = m[x + 7] = 0
    dec(ACTIVE)


STATES = (waiting, shot_down, bursting, comes, dives, flies_low, on_steps, waits_for_order, to_our_height, attacks, on_rails, hunts, hunts, hunts,
          hunts, hunts, leaves, place_free)


# ----------------------------------------------------------------------------- the satellite that crosses the sky
def satellite_waits():
    if m[PLANES] >= 6 and m[0x6069] in (0x0D, 0x1E):
        m[0x64E0] = 1
        copy(0x3FA8, 0x64E2, 7)


def satellite_flies():
    n = dec(0x64E2)
    if n:
        n = dec(0x64E2)
    if n == 0:
        dec(0x64E0)
        m[0x64E7] = 0
        return
    dec(0x64E5)
    if dec(0x64E8) == 0:
        m[0x64E8] = 8
        m[0x64E4] ^= 0x10


def satellite_hit():
    m[0x64E3], m[0x64E4], m[0x64E8] = 0x2A, 0x12, 0x28
    inc(0x64E7)
    m[ONCE] |= 0x10
    task(0, 5)


def satellite_bursts():
    if exploding():
        return
    dec(0x64E2, 2)
    if not m[CLOCK] & 7:
        inc(0x64E3, 0x40)
    inc(0x64E5)
    if dec(0x64E8) == 0:
        m[0x64E7] = 0
        hide(0x64E0)


SATELLITE = (satellite_waits, satellite_hit, satellite_bursts, satellite_flies)


# ----------------------------------------------------------------------------- their shots
def try_shot(x, d):
    """a plane shoots only when it passes certain places"""
    n = 4
    if m[PLANES] >= 4:
        k = m[DIFFICULTY]
        if m[SHOTS_OUT] >= k + 2:
            return
        n = 3 if k == 3 else 4 if k > 3 else 2
    t = 0x2888 + (m[x + 24] * 4 & 0xFF)
    if d in m[t:t + n]:
        shoot(x)


def shoot(x):
    if m[0x62C0]:
        return
    m[0x62C0] = 16
    for s in range(0x65E0, 0x66E0, 32):
        if not m[s]:
            break
    else:
        return
    m[s] = 1
    m[s + 1] = before(x, m[s + 1])
    h = m[x + 6]
    t = 0x28DA + 2 * h
    n = ~h & 3
    m[s + 2] = m[x + 2] + m[t] & 0xFF
    m[s + 3] = 0x28
    m[s + 4] = (n + 1) * 2 | (n == 0)
    m[s + 5] = m[x + 5] + m[t + 1] & 0xFF
    m[s + 6] = h
    m[s + 7] = m[s + 10] = 0
    inc(SHOTS_OUT)


def plane_shots():
    from .course import shot_flies
    for s in range(0x65E0, 0x66E0, 32):
        if not m[s] & 1:
            continue
        k = m[s + 7]
        if k == 0:
            shot_flies(s, 0x39A0, 0)
            if not m[s] & 1:
                dec(SHOTS_OUT)
        elif k == 1:
            dec(SHOTS_OUT)
            m[s + 2] = 0
            m[s + 7] = 2
        else:
            m[s] = m[s + 7] = 0


# ----------------------------------------------------------------------------- the robot's missile, and the missile that hunts high flyers
def robot():
    x = 0x6780
    if m[PART] == 14 and m[x] & 1:
        (robot_stands, missile_hit, missile_bursts, missile_hunts, robot_off)[m[x + 13]](x)


def robot_stands(x):
    if m[CLOCK] & 1 and dec(0x628C) == 0:             # it lets its missile go
        m[LOOPS] |= 0x10
        m[x + 9], m[x + 11] = m[x + 2], m[x + 5]
        copy(0x2975, x + 13, 8)
    if m[0x62B1] and m[x + 7] & 1:
        m[x + 7] = 0
        inc(0x628A)
        missile_worn(x)


def missile_worn(x):
    """six hits and it is done"""
    if m[0x62B1] < 4:
        return
    n = inc(0x628B)
    m[x + 4] = m[0x2983 + n]
    if n == 6:
        m[x + 13] = 1


def missile_hit(x):
    m[x + 3], m[x + 4] = 0x2C, 0
    m[x + 25], m[x + 26], m[x + 13], m[x + 19] = 15, 4, 2, 1
    m[LOOPS] &= ~0x10
    m[ONCE] |= 0x10
    if kind_of_part(6):
        task(0, 8)


def missile_bursts(x):
    if dec(x + 25) == 0 and not next_burst(x):
        m[x + 2] = 0xFF
        robot_off(x)
        m[x + 19] = 1


def missile_hunts(x):
    steer_missile(x)
    if dec(x + 15) == 0:
        m[x + 15] = 2
        if inc(x + 3) != 0x1A:
            m[x + 3] = 0x19
    if m[x + 7] & 1:
        m[x + 7] = 0
        missile_worn(x)


def steer_missile(x):
    f = Flight(x)
    f.fore_and_aft()
    m[x + 16] = f.now
    f.store()
    if m[x + 20]:
        dec(x + 20)
        return
    if m[x + 7] == 17:
        m[x + 13] = 4
        m[x + 2] = 0xFF
        m[LOOPS] &= ~0x10
        robot_off(x)
        return
    m[x + 6] = m[SHIP + 6] & (0xFF if m[PART] == 14 else 1)
    c = m[SHIP + 5] + 0x0E & 0xFF
    a = (m[SHIP + 2] - 0x1B & 0xFF) - (f.along >> 8)
    if a >= 0:
        return
    v = ((-a >> 1) + (f.across >> 8) & 0xFF) - c
    if v < 0:
        f.across = f.across + (0x80 if -v < 4 else 0x160) & 0xFFFF
        f.along = f.along + 0x80 & 0xFFFF
    else:
        f.across = f.across - (0x80 if v < 4 else 0x160) & 0xFFFF
    f.store()


def missile_patience():
    m[0x628C] = m[0x2AD3 + m[DIFFICULTY]]


def high_flyers():
    """parts 2 and 6, the fortress"""
    from . import course
    x = 0x67C0
    p = m[PART]
    if p in (2, 6):
        (course.missile_waits, missile_hit, course.missile_burst, missile_hunts, robot_off)[m[x + 13]](x)
    elif p == 3:
        m[x + 3], m[x + 4] = 0x1F, 0x0D
        robot_off(x)
        missile_patience()
    elif kind_of_part(0xC0):
        m[x + 2] = m[SPRITES] = 0
        robot_off(x)
        missile_patience()


def planes_left():
    if not m[PLANES]:                                 # all of them: 1000 points
        task(3, 0x1E)
        task(0, 10)
    task(7, 0)
