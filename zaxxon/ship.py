"""The ship: steering, height, shots, fuel, shadow."""
from .memory import *
from .planes import missile_patience, robot_off
from . import hits

HEIGHT = SHIP + 23
ACROSS, UPDOWN = 0x6410, 0x6413         # for both axes: time until the next step, direction, speed (0-7)


def ship():
    copy(0x62B4, 0xFFF8, 2)
    (steer, crashing, bounce, bouncing, no_fuel)[m[SHIP + 7]]()


# ----------------------------------------------------------------------------- steering
def steer():
    b = m[STICK]
    x = m[SHIP + 2]
    if x < 0x84 and b & 1:
        d = push(ACROSS, 0)
    elif x >= 0x24 and b & 2:
        d = push(ACROSS, 1)
    else:
        d = coast(ACROSS)
    if d is not None:
        sideways(d)
    h = m[HEIGHT]
    if h < 0x44 and b & 4:
        d = push(UPDOWN, 1)
        m[SHIP + 24] = 4
    elif h >= 0x0C and b & 8:
        d = push(UPDOWN, 0)
        m[SHIP + 24] = 8
    else:
        d = coast(UPDOWN)
    if d is not None:
        climb(d)
    set_height()


def wait_for_speed(r):
    """the slower, the longer until the next step"""
    m[r] = m[0x37BC + m[r + 2]]


def push(r, way):
    """the stick is pushed: which way does it move in this picture?"""
    if m[r]:
        dec(r)
        return None
    if m[r + 2] and m[r + 1] != way:                  # it still goes the other way: brake
        if dec(r + 2):
            dec(r + 2)
        wait_for_speed(r)
        return way ^ 1
    m[r + 1] = way
    if m[r + 2] != 7:
        inc(r + 2)
        wait_for_speed(r)
    return way


def coast(r):
    m[SHIP + 24] = 0
    if m[r]:
        dec(r)
        return None
    if not m[r + 2]:
        return None
    dec(r + 2)
    wait_for_speed(r)
    return m[r + 1]


def sideways(left):
    n = -1 if left else 1
    v = m[SHIP + 2] = m[0x67A9] = m[SHIP + 2] + n & 0xFF
    if v + left & 1:
        inc(0x67A8, n)
    v = m[SHIP + 26] + 0x80 * n
    m[SHIP + 26] = v & 0xFF
    if not 0 <= v < 256:
        inc(SHIP + 5, n)


def climb(up):
    h = m[HEIGHT] = m[0x67A8] - m[SHIP + 5] & 0xFF
    v = 0xB0 if (m[PART] & 3) == 2 else 2 * h + 0x40 & 0xFF
    if up:
        v = (-v & 0xFF) + m[SHIP + 26]
        m[SHIP + 26] = v & 0xFF
        if v < 256:
            dec(SHIP + 5)
            inc(HEIGHT)
    else:
        v += m[SHIP + 26]
        m[SHIP + 26] = v & 0xFF
        if v > 255:
            inc(SHIP + 5)
            dec(HEIGHT)


def set_height():
    h = m[HEIGHT]
    n = 3 if h < 0x18 else 2 if h < 0x28 else 1 if h < 0x38 else 0
    m[SHIP + 6] = n
    m[ENGINE] = n | (0 if m[0x6201] == 3 else 4)
    if (m[PART] & 3) == 2:
        n = 0
    m[SHIP + 3] = n + m[SHIP + 24] & 0xFF
    setword(SHIP + 30, 0x1863 + 8 * n)


def pull_up():
    """as if the stick was pushed forward"""
    m[STICK] = m[STICK] & 0xF0 | 8


# ----------------------------------------------------------------------------- when something hit it
def bounce():
    m[SHIP + 7] = 3
    m[SHIP + 22] = m[HEIGHT] >> 1


def bouncing():
    if dec(SHIP + 22) == 0:
        m[SHIP + 7] = 0
    elif m[SHIP + 22] & 4:
        pull_up()
    steer()


def no_fuel():
    if m[HEIGHT] < 0x10 and dec(SHIP + 10) == 0:
        m[SHIP + 10] = 1
        if m[0x628A] < 6:
            touch_down()
        return
    pull_up()
    steer()


CRASH, FLASHES = 0x628F, 0x6294


def crashing():
    (crash_begins, crash_waits, flash, crash_over)[m[CRASH]]()


def robot_crashing():
    (crash_begins, robot_waits, flash, robot_over)[m[CRASH]]()


def crash_begins():
    from . import frame
    m[FLASHES] = 12
    inc(CRASH)
    frame.silence()


def crash_waits():
    m[SHIP + 4] = 8
    if dec(FLASHES) == 0:
        remember_place(m[SHIP + 2], m[SHIP + 5])


def remember_place(a, b):
    m[0x629A], m[0x629C] = a, b
    inc(CRASH)
    m[0x6293], m[0x6292] = 0x30, 4


def robot_waits():
    if dec(FLASHES) == 0:
        remember_place(m[0x6662] + 0x10 & 0xFF, m[0x6665] - 0x20 & 0xFF)
        task(0, 10)


def flash():
    """the whole playfield changes its colours"""
    m[0xFFFB] = 1
    m[0xFFFA] = int(m[0x6291] == 1)
    if m[0x6292]:
        dec(0x6292)
    else:
        m[0x6291] ^= 1
        m[0x6292] = 4
    if m[0x6293]:
        dec(0x6293)
    else:
        inc(CRASH)
        m[0xFFFA] = 0


def crash_over():
    from . import play
    inc(STEP)
    if not m[ATTRACT]:
        m[STEP] = 16
    m[CRASH] = 0
    play.easier()


def robot_over():
    m[STEP] = 13
    m[CRASH] = 0


def touch_down():
    """without fuel"""
    m[SHIP + 4] = 7
    if m[CRASH]:
        crash_over()
    else:
        from . import frame
        remember_place(m[SHIP + 2], m[SHIP + 5])
        m[FLASHES] = 12
        frame.silence()


# ----------------------------------------------------------------------------- shots
def shots():
    from .course import shot_flies
    for x in range(0x6420, 0x64A0, 32):
        if not m[x]:
            continue
        s = m[x + 7]
        if s == 0:
            shot_flies(x, 0x3990, m[x])
        elif s == 1:
            hide(x)
        elif s == 2:
            shot_hits(x)
        else:
            shot_sparks(x)


def shot_hits(x):
    m[x + 7], m[x + 3], m[x + 4], m[x + 18] = 3, 0x32, 0x10, 16
    if m[PART] == 1 and m[x + 6] == 3 and inc(0x643C) >= 0x18:
        task(0, 1)


def shot_sparks(x):
    n = m[x + 18] - 1
    if n == 0:
        return hide(x)
    if not m[SCROLLS] & 1 and m[PART] != 14 and m[SHIP + 7] != 1:
        dec(x + 2, 2)
        inc(x + 5)
    m[x + 18] = n & 0xFF
    if n == 7:
        inc(x + 3)


def fire():
    if exploding() or not m[STICK] & 16:
        return
    for x in range(0x6420, 0x64A0, 32):
        if not m[x]:
            break
    else:
        return
    m[x] = 1
    m[x + 6] = m[SHIP + 6]
    p = m[SHIP + 3]
    m[x + 3] = p | 12
    b = 0x13 - m[x + 3] & 0xFF
    c = 2 * b
    if p & 4:
        b = c - 1
        c -= 3
    m[x + 12] = m[SHIP + 2]
    m[x + 2] = m[SHIP + 2] + c & 0xFF
    m[x + 13] = m[SHIP + 5]
    m[x + 5] = m[SHIP + 5] - b & 0xFF
    m[x + 4], m[x + 7], m[x + 10], m[x + 23] = 4, 0, 3, 0
    m[x + 14] = m[HEIGHT]
    m[ONCE] |= 0x80
    m[x + 1] = before(SHIP, m[x + 1])


# ----------------------------------------------------------------------------- the cross that says: fire now
def target_mark():
    if not kind_of_part(1):
        return
    m[0x67C0] = 0
    m[SPRITES] = 0xFF
    for group in ((0x64E0,), range(0x66E0, 0x67A0, 32)):
        for x in group:
            if m[x] and m[x + 6] == m[SHIP + 6] and in_line(x):
                m[0x67C0] = 1
                m[0x67C2] = m[SHIP + 2] + 0x20 & 0xFF
                m[0x67C5] = m[SHIP + 5] - 0x10 & 0xFF
                if m[SHIP + 7] not in (1, 4):
                    m[ONCE2] |= 4
                break


def in_line(x):
    d, e = m[x + 2] - m[SHIP + 2], m[SHIP + 5] - m[x + 5]
    return d >= 0 and e >= 0 and abs(signed((d >> 1) - e & 0xFF)) < 5


# ----------------------------------------------------------------------------- fuel
FUEL = 0x62B1


def fuel():
    m[0x62B0] = 0
    if m[FUEL] < 0x20:                                # low: the bar blinks and the alarm sounds
        if m[CLOCK] & 16:
            m[0x62B0] = 1
            for i in range(16):
                m[0x82DE - 32 * i] = 0x4D
        else:
            task(8, m[FUEL])
            m[ONCE2] |= 8
    if inc(0x62B2) < m[0x62B3]:
        return
    m[0x62B2] = 0
    if not m[FUEL]:
        return
    task(8, dec(FUEL))
    if m[FUEL] or m[SHIP + 7] == 1 or m[PART] == 14 and m[0x6793] == 1:
        return
    m[SHIP + 10], m[SHIP + 7], m[SHIP + 4], m[CRASH] = 0x28, 4, 7, 0


# ----------------------------------------------------------------------------- shadow
SHADOW = 0x67A0


def shadow():
    m[SPRITES | m[SHADOW + 1]] = 0xFF
    m[SHADOW] = 0
    if m[0x6201] == 3:
        return
    level = m[SHIP + 6]
    m[SHADOW + 3] = level if m[PART] & 1 and level >= 2 else 0x18
    if m[0x62AF] == 1:
        return
    m[SHADOW] = 1

    def front(a, y):                                  # a is drawn before y
        if m[a + 1] >= m[y + 1]:
            m[a + 1], m[y + 1] = m[y + 1], m[a + 1]

    def behind(a, y):
        if m[a + 1] < m[y + 1]:
            m[a + 1], m[y + 1] = m[y + 1], m[a + 1]

    if level >= 2:
        front(SHIP, SHADOW)
    found, y = hits.shadow_meets()
    flat()
    if not found:
        return
    if level == 3:
        if m[HEIGHT] < m[y + 28]:
            if m[y + 7] != 4:
                slot = m[y + 1]
                behind(SHADOW, y)
                over = True
                if m[y + 7] != 3 and m[SHIP + 5] < m[y + 5]:
                    c = m[y + 5] - m[SHIP + 5]
                    d = m[SHIP + 2] - m[y + 2]
                    over = d >= 0 and (d >> 1) - c < 0
                if over == (m[SHIP + 1] >= slot):
                    m[SHIP + 1], m[y + 1] = m[y + 1], m[SHIP + 1]
                return
        front(SHIP, y)
    elif level == 2:
        front(SHIP, y)
    s = m[y + 7]
    if s == 4 or s < 2 and found == 2:                # it falls on top of the thing
        m[SHADOW + 5] = m[SHADOW + 8] + (m[y + 29] if s < 2 else 0) & 0xFF
        front(SHADOW, y)
    else:
        behind(SHADOW, y)


def flat():
    m[SHADOW + 5], m[SHADOW + 2] = m[SHADOW + 8], m[SHADOW + 9]
