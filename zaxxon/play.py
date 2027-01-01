"""One part of the game after the other: a new course, flying, crashing."""
from .memory import *
from . import course, hits, planes, ship


# ----------------------------------------------------------------------------- before the start
def new_course():
    inc(STEP)
    fill(0x6200, 0x201, 0)
    copy(0x09E9, 0x6200, 30)
    m[0x67A3], m[0x67A4], m[0x67C3], m[0x67C4] = 0x18, 0, 0x1F, 0
    planes.attack_time()
    planes.special_time()
    m[0xFFFA] = 0
    points_for_round()


def points_for_round():
    """everything is worth more in later rounds: 50 more each time, up to round 6"""
    copy(0x02FD, 0x6240, 33)
    for i in range(7):
        a = 0x6240 + 3 * i
        for _ in range((min(m[ROUND], 6) - 1) & 0xFF):
            m[a], c = bcd_add(m[a], 0x50)
            m[a + 1], _c = bcd_add(m[a + 1], 0, c)


def empty_screen():
    inc(STEP)
    draw_borders()


def column(at, step, n, c):
    for i in range(n):
        m[at + step * i] = c


def draw_borders():
    """black, with the slanted edges, over everything that isn't playfield"""
    from . import frame
    column(0x8160, 0x41, 10, 0x5C)
    column(0x8140, 0x41, 10, 0x5D)
    column(0x8075, 0x41, 7, 0x5E)
    column(0x8055, 0x41, 7, 0x5F)
    for i in range(9):
        column(0x83A0 + i, -32, 18 - 2 * i, 0x10)
    for i in range(6):
        column(0x805B - i, 32, 12 - 2 * i, 0x10)
    for i in range(4):
        column(0x805C + i, 32, 28, 0x10)
    if m[TWO_PLAYERS]:
        frame.label_2up()
    frame.label_1up()
    task(7, 0)
    task(6, 0)
    task(3, 0x1C)
    for i, c in enumerate((0x16, 0x25, 0x15, 0x1C)):
        m[0x839E - 32 * i] = c                        # FUEL
    m[0x82FE], m[0x80DE] = 0x15, 0x16                 # E and F
    m[0x62B1], m[0x62B2] = 0x7F, 0
    task(8, 0x7F)


def first_objects():
    fill(0x6400, 0x400, 0)
    for i in range(31):
        m[0x6401 + 32 * i] = 0x78 - 4 * i
    t = course.pictures(2, 0x4354, 0x64A3)
    course.pictures(4, t, 0x6563)
    setword(0x67C3, 0x0D1F)
    inc(STEP)


def first_part():
    if m[ATTRACT]:                                    # the demo shows another part each time
        n = m[LIVES_DEMO] = m[LIVES_DEMO] + 1 & 3
        p = (n or 9) & ~2
    else:
        p = m[PART] if m[PART] != 3 else 0
    m[PART] = p
    at = {0: 0x0380, 6: 0x0600, 2: 0x04B6, 14: 0x0308, 10: 0x0100}.get(p, 0)
    if p in (2, 6):
        m[0x6216] = 0x0D
        course.pictures(7, 0x4330, 0x65E3)
        planes.missile_patience()
    if p == 10:
        course.robot_room_pictures()
    if p in (2, 6, 10, 14):
        m[0x6201] = 0
    setword(0x62B4, at)
    setword(0xFFF8, at)
    m[0xFFFB] = 1
    inc(STEP)


def take_off():
    s = SHIP
    m[s], m[s + 2], m[s + 4], m[s + 5], m[s + 6], m[s + 23] = 1, 0x24, 0x10, 0x5E, 0, 0x44
    setword(0x67A3, 0x1A18)
    setword(0x67A8, 0x24A2)
    inc(STEP)


def reset_planes():
    m[0x6068], m[0x6069] = 0x0F, 0x20


# ----------------------------------------------------------------------------- flying: the order matters
def flying():
    ship.ship()
    ship.shots()
    ship.fire()
    planes.planes()
    ship.target_mark()
    planes.robot()
    planes.high_flyers()
    ship.fuel()
    course.silo_missiles()
    course.barriers()
    course.guns_shoot()
    course.robot_room()
    course.move_course()
    course.ground()
    hits.collisions()
    ship.shadow()
    hits.send_sprites()


def flying_demo():
    """the same, with recorded sticks; and once it stops to write ZAXXON"""
    if not m[SCROLLS] & 1 and word(0x62B4) == 0x40:
        setword(0xFFF8, 0x40)
        if write_title():
            return
    recorded_stick()
    flying()


def recorded_stick():
    a = (0x406E, 0x404A, 0x4040, 0x405A)[m[LIVES_DEMO]] + 2 * m[0x62B6]
    m[STICK] = m[a] & ~16 | (0 if m[CLOCK] & 15 else 16)
    n = m[0x62B7]
    m[0x62B7] = n - 1 & 0xFF
    if n == 0:
        m[0x62B7] = m[a + 1]
        inc(0x62B6)


def write_title():
    """the big letters: every byte is a direction for the pen and a character"""
    s = m[0x62BB]
    if s == 2:
        if not wait_long():
            return True
        from . import frame
        frame.clear_text()
        return False
    if s == 1:
        second = m[0x62CA]
        m[0x62CA] = 1
        if second:
            m[0x62BB] = 2
            return True
        m[0x62BB] = 0
    a = 0x4123 + (m[0x62CA] << 8) + m[0x62B8]
    inc(0x62B8)
    v = m[a]
    if v == 0xFF:
        inc(0x62BB)
        m[WAIT_HIGH] = 0xC0
        return True
    if v == 0:
        setword(0x62B9, m[a + 1] << 8 | m[a + 2])
        inc(0x62B8, 3)
        c = m[a + 3]
    else:
        setword(0x62B9, word(0x62B9) - 32 * (v & 1) + 32 * (v >> 1 & 1) + (v >> 2 & 1) - (v >> 3 & 1))
        c = v >> 4
    m[SCREEN + word(0x62B9) & 0xFFFF] = c + 0xA0
    return True


# ----------------------------------------------------------------------------- the ship falls to pieces: 29 of them
SPARKS, SPEEDS = 0x6300, 0x2DE5


def crash():
    if m[0x6290]:
        return sparks_fly()
    from . import frame
    frame.clear_middle()
    m[0x62A7] = 12 if (m[PART] & 3) >= 2 else (~m[SHIP + 6] & 3) * 6
    new_sparks()
    inc(0x6290)


def crash_player():
    """the robot's end"""
    if m[0x6290]:
        return sparks_fly()
    freeze()
    m[0x62A7] = 0x18
    new_sparks()
    inc(0x6290)


def freeze():
    from . import frame
    fill(SPRITES, 0xFC, 0xFF)
    fill(0xA000, 0xFC, 0xFF)
    frame.clear_text()
    copy(SHIP + 2, SPRITES | m[SHIP + 1], 4)


def new_sparks():
    copy(0x2DC7 + m[0x62A7], 0x62A1, 6)
    for i in range(29):
        p = SPARKS + 8 * i
        m[p + 1] = m[0x62A5]
        copy(0x6299, p + 4, 4)


def sparks_fly():
    from . import frame
    frame.silence()
    m[ONCE] |= 0x20
    c = m[word(0x62A1)]
    for _ in range(m[0x62A3] or 256):
        for i in range(29):
            p, v = SPARKS + 8 * i, SPEEDS + 4 * i
            m[p + 2] = c
            if m[p + 5] != 0xFF:
                setword(p + 4, word(p + 4) + word(v))
            m[p] = m[p + 5]
            if m[p + 7] != 0xF0:
                setword(p + 6, word(p + 6) + word(v + 2))
                m[p + 3] = m[p + 7]
            else:
                m[p + 5] = 0xFF
    m[0x6295] = m[0x6297] = 0
    if m[0x6296]:
        dec(0x6296)
    else:
        m[0x6296] = m[0x62A6]
        a = word(0x62A1) + 1
        if m[a] == 0xFF:
            inc(STEP)
            m[0x6290] = 0
            return
        setword(0x62A1, a)
    if m[0x62A4]:
        dec(0x62A4)
        return
    # 29 sparks are too many for one picture: one half, then the other
    m[0x6298] ^= 1
    first = m[0x6298]
    for i in range(29):
        a = 0x6908 + 4 * i
        if first and i < 14:
            copy(SPARKS + 8 * i, a, 4)
        elif not first and i >= 14:
            copy(SPARKS + 8 * (i + 1), a, 4)
        else:
            m[a] = 0xFF


# ----------------------------------------------------------------------------- how hard it is
def next_difficulty():
    """one step harder every 1536 pictures, but at most two more than the round"""
    p, d = m[PART], m[DIFFICULTY]
    m[0x62B3] = m[0x35F2 + d + (10 if p == 10 else 5 if (p & 3) == 2 else 0)]
    if word(0x6205):
        setword(0x6205, word(0x6205) - 1)
        return
    setword(0x6205, 0x600)
    if 0 <= d - m[ROUND] and d - m[ROUND] != 2 and d != 5:
        m[DIFFICULTY] = d + 1


def easier():
    """after a crash"""
    d, r = m[DIFFICULTY], m[ROUND]
    if d != r:
        m[DIFFICULTY] = d - 1 if d > r else min(r, 5)
        setword(0x6205, 0x600)
