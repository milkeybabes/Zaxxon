"""The course: how it moves, its walls, guns, tanks and missiles, and the room of the robot.

62B4 is the place on the map. High byte 0: first fortress ... 7: see `PLACES`. PART says what is happening: 0 4 space, 1 before the first
fortress, 2 over it, 3 behind it, 5 6 7 the same for the second, 9 10 the last one, 14 the robot.
"""
from .memory import *
from . import ship, planes

PLACE = 0x62B4
WALL = 0x6214                   # number of the wall object, stage, where, shape, colour, how many


def pictures(n, t, at):
    """picture and colour for n objects"""
    for i in range(n):
        m[at + 32 * i], m[at + 32 * i + 1] = m[t], m[t + 1]
        t += 2
    return t


def robot_room_pictures():
    pictures(7, pictures(4, 0x433E, 0x64E3), 0x65E3)


# ----------------------------------------------------------------------------- the course moves in every second picture
def move_course():
    n = m[SCROLLS] = m[SCROLLS] + 1 & 3
    if n & 1 or exploding() or m[PART] == 14:
        return
    if not m[PART]:
        return in_space(n)
    p = word(PLACE) + 1 & 0xFFFF
    setword(PLACE, p)
    PLACES[p >> 8 & 7](p & 0xFF)


def in_space(n):
    if n == 0:
        if inc(PLACE) == 0:
            m[PLACE] = 0x80
        return
    if dec(0x6068):
        return
    m[0x6068] = 15
    if m[PLANES] and dec(0x6069):
        return
    m[PART] = 9
    setword(PLACE, 0)


def fortress(b):
    if b < 0x70:
        if b == 0x40:
            task(3, 0x9E)
        walls(b)
    elif b == 0x70:
        m[0x6201] = 0
        if m[PART] == 1:
            pictures(7, 0x4330, 0x65E3)
        else:
            m[0x606A] = 2
            robot_room_pictures()
    elif b == 0x90:
        if inc(PART) == 2:
            setword(PLACE, 0x480)
    else:
        walls(b)


def again(b):
    """the last fortress repeats a piece"""
    if b == 0x80 and dec(0x606A):
        setword(PLACE, 0x100)
    walls(b)


def at_the_robot(b):
    if b == 8:
        m[PART] = 14


def single_wall(shape, colour):
    m[0x6566], m[0x6568], m[0x6569], m[0x656A] = 3, 0xE6, shape, colour


def wall_a(b):
    if b == 0xC4:
        single_wall(1, 2)


def wall_b(b):
    if b == 0x8D:
        single_wall(4, 5)


def second_part(b):
    if b == 0:
        m[PART] = 6


def into_space(b):
    if b < 0x88:
        walls(b)
    elif b == 0x88:
        m[PART] = 3
        reset = 0x6068
        m[reset], m[reset + 1] = 15, 0x20
    elif b == 0xC0:
        m[0x6201] = 3
    elif b == 0xE8:
        for i in range(22):
            m[0x64E7 + 32 * i] = 0
        m[PART] = 0
        setword(PLACE, 0x380)


def walls(b):
    """a wall is a row of sprites with a hole; how high it is and where the hole is depends on the difficulty and on luck"""
    c = m[WALL]
    if m[WALL + 1]:
        return build_wall(c)
    if b != m[WALL + 2]:
        return
    inc(WALL + 1)
    m[WALL + 2] = 0x0D if b == 0x1D else 0x1D
    shape = m[WALL + 3]
    m[0x6213] = m[WALL + 4]
    y, o = (0x6500, 0x65E6) if c == 1 else (0x64A0, 0x6566)
    m[o] = shape
    m[o + 2] = 0xE6
    e = m[WALL + 5]
    d = m[DIFFICULTY]
    if m[PART] == 10:                                 # written down
        v = m[0x3E9E + e + 8 * (min(m[ROUND], 5) - 1)]
        low, high = v >> 4, v & 15
    elif d >= 3:
        low = high = (m[RANDOM] >> 0 & 3) + 1
    else:
        low = d + (m[RANDOM] & 1)
        high = (d ^ 3) + low
    m[o + 3], m[o + 4] = low, high
    width, n = {0: (0x18, 4), 1: (0x24, 3)}.get(high - low, (0x30, 2))
    m[y + 15], m[y + 16] = 0x0D, n
    a = o + 5
    for i in range(n):
        m[a + 32 * i], m[a + 32 * i + 1] = 12, 0
        if i + 1 == low:
            dec(a + 32 * i - 31)
            m[a + 32 * i] = width


def build_wall(c):
    """one sprite after the other comes in from the edge"""
    inc(0x6213, 2)
    x, y = (0x6560, 0x64A0) if c != 1 else (0x65E0, 0x6500)
    n = m[x + 6]
    if dec(y + 15) == 0 and n:
        for i in range(n):
            m[y + 9], m[y + 24], m[y + 7], m[y + 6], m[y + 5], m[y + 2] = 0, 1, 0, i, 0xF4 + 16 * i & 0xFF, 0xFF
            y += 32
    for i in range(m[y + 16] or 256):
        if not m[x]:
            if dec(x + 11):
                return
            m[x], m[x + 2], m[x + 3], m[x + 5] = 1, 0xFF, m[x + 12] + 0x22 & 0xFF, m[0x6213]
            return
        x += 32
    m[WALL + 1] = 0
    if m[PART] & 8:
        next_wall(word(0x621A))


def next_wall(t):
    copy(t, WALL, 6)
    setword(0x621A, t + 6)


PLACES = (fortress, walls, again, at_the_robot, wall_a, wall_b, second_part, into_space)


# ----------------------------------------------------------------------------- what stands on the ground
BARREL = 0x3C28                 # for each kind of thing: how wide and deep it is, its box, picture and colour


def ground():
    if not kind_of_part(0xEE):
        return
    if m[SCROLLS] & 1:
        if m[0x6201] == 3:
            return
        (new_list, next_thing, lambda: None)[m[0x6201]]()
        for i in range(8):
            x = 0x66C0 + 32 * i
            if m[x]:
                (still, thing_hit, thing_explodes, thing_points, still)[m[x + 7]](x)
    elif not exploding():
        for i in range(10 if m[0x6201] == 3 else 24):
            x = 0x64A0 + 32 * i
            if m[x] != 1:
                continue
            if m[x + 2] in (1, 2):
                m[x + 24] = 0
                hide(x)
                m[x + 2] = 0xFF
            else:
                dec(x + 2, 2)
            inc(x + 5)


def still(x):
    pass


def new_list():
    """which guns, tanks and missiles come, and when"""
    n, t = 8, 0x4393
    p = m[PART]
    if p == 9:
        t = 0x4477
    elif p == 6:
        n, t = 3, 0x4413
    elif p == 2:
        n, t = 1, 0x43AB
    elif p != 1:
        next_wall(0x4366)
        if m[0x606A] == 2:
            n, t = 7, 0x448B
        else:
            next_wall(0x4378)
            n, t = 0x17, 0x44CB
            m[0x606A] = 1
    setword(0x6203, t)
    m[0x6201], m[0x6202] = 1, n


def next_thing():
    if dec(0x6202):
        return
    t = word(0x6203)
    n = m[t]
    x = SHIP + 4 * n
    if n < 0x51:                                      # a missile in its silo: not seen yet
        m[x + 24], m[x] = 1, 0
    else:
        m[x] = 1
    m[x + 2] = 0xFF
    kind = m[t + 1]
    shape = BARREL + 6 * kind
    if m[shape + 4] == 0x27 and plane_missing():      # no plane there: only a crater
        m[x + 28:x + 32] = m[shape:shape + 4]
        m[x + 3], m[x + 4], m[x + 5], m[x + 6], m[x + 7] = 0x29, 0x13, m[t + 2], 3, 4
    else:
        m[x + 28:x + 32] = m[shape:shape + 4]
        m[x + 3], m[x + 4], m[x + 5], m[x + 6], m[x + 7] = m[shape + 4], m[shape + 5], m[t + 2], 3, 0
    m[0x6202] = m[t + 3]
    setword(0x6203, t + 4)
    if m[0x6202] == 0xFF:
        m[0x6201] = 2


def plane_missing():
    """each parked plane stands for one that will fly: missing when there are few left"""
    return m[PLANES] < 4 or m[PLANES] < 10 and bool(m[RANDOM] & 8)


def thing_hit(x):
    m[ONCE] |= 0x10
    m[x + 7], m[x + 10], m[x + 11] = 2, 4, 5
    k = m[x + 3] - 3 & 7
    m[x + 3], m[x + 4] = 0x30, 0x10
    if k < 2:                                         # gun
        m[x + 16] = (m[RANDOM] & 2) + 0x10
    elif k == 2:                                      # fuel tank
        m[x + 16] = 5
        n = m[ship.FUEL] + 0x10
        if n < 0xC0:
            m[ship.FUEL] = n
        m[SHIP + 4] = 16
        if m[SHIP + 7] == 4:                          # just in time
            m[SHIP + 7] = 0
        task(8, n)
    elif k == 3:                                      # radar tower
        m[x + 16] = 0x14
    elif k == 4:                                      # parked plane: one less that will fly
        m[x + 16] = 1
        n = m[PLANES]
        if n:
            m[PLANES] = n - 1 - (6 if (n & 15) == 0 else 0)
            task(7, 0)


def thing_explodes(x):
    if dec(x + 10):
        return
    if dec(x + 11):
        m[x + 10] = 4
        m[x + 3] ^= 1
        return
    m[x + 3], m[x + 4], m[x + 7] = 0x29, 0x13, 4
    e = m[x + 16]
    if not e & 1:                                     # some show their points
        e >>= 1
        m[x + 3], m[x + 7], m[x + 10] = e + 0x35, 3, 20
        task(0, e)
    else:
        task(0, e)


def thing_points(x):
    if dec(x + 10) == 0:
        m[x + 3], m[x + 4], m[x + 7] = 0x29, 0x13, 4


# ----------------------------------------------------------------------------- shots of all kinds
def shot_flies(x, t, back):
    """along the slant: across in steps from a table, for each height another one"""
    n = m[x + 10] = m[x + 10] + 1 & 3
    h = m[x + 6]
    m[x + 5] = m[x + 5] + m[t + 4 * h + n] & 0xFF
    a = (h >> 1) - 4 + (n & h & 1)
    m[x + 2] = m[x + 2] + (1 - a if back else a) & 0xFF
    if (m[x + 2] + 3 & 0xFF) < 6:
        hide(x)


def guns_shoot():
    if not kind_of_part(0x0E):
        return
    for x in range(0x6660, 0x66C0, 32):
        if m[x + 7]:
            m[x + 7] = 0
            hide(x)
        elif m[x] & 1:
            gun_shot_flies(x)
        else:
            for y in range(0x66C0, 0x6720, 32):
                if m[y] & 1 and m[y + 6] == m[SHIP + 6] and not m[y + 7]:
                    gun_shoots(x, y)


def gun_shoots(x, y):
    place, across = m[y + 2], m[y + 5]
    a = (place >> 1) + 0x30
    if a >= across or (a + 0x40 & 0xFF) < across:
        return
    for _ in range(m[DIFFICULTY] or 256):
        if random() == 0x3C:
            break
    else:
        return
    k = m[y + 3]
    if m[ROUND] == 1 and k != 0x23:
        return
    m[x] = 1
    m[x + 5] = across + (4 if k & 1 else -5) & 0xFF
    m[x + 2] = place - 14 + (28 if k & 1 and k & 0x80 else 0) & 0xFF
    m[x + 3] = 0x68 if not k & 1 else 0xA8 if k & 0x80 else 0x28
    m[x + 6] = m[y + 6]
    m[x + 28] = m[y + 28]
    m[x + 8] = 0x40
    if m[y + 1] >= m[x + 1]:
        m[x + 1], m[y + 1] = m[y + 1], m[x + 1]
    m[ONCE2] |= 1


def gun_shot_flies(x):
    way = m[x + 3]
    inc(x + 5, -1 if way & 0x40 else 1)
    inc(x + 2, 2 if way & 0x80 and not way & 0x40 else -2)
    if dec(x + 8) == 0 or m[x + 2] < 6:
        m[x + 7] = 0
        hide(x)


# ----------------------------------------------------------------------------- missiles that come out of the ground
def silo_missiles():
    if not kind_of_part(0x66):
        return
    for x in range(0x64E0, 0x6560, 32):
        if m[x + 24] & 1:
            (silo_waits, silo_hit, silo_bursts, silo_rises, silo_flies)[m[x + 7]](x)


def with_course(x):
    """moves with the course; true when it has left the picture"""
    if exploding() or not m[SCROLLS] & 1:
        return
    if dec(x + 2) == 0:
        return remove(x)
    dec(x + 2)
    m[x + 15] = inc(x + 5)


def remove(x):
    m[x + 24] = m[x + 7] = 0
    hide(x)


def silo_waits(x):
    if exploding():
        return
    c, a = m[x + 2] >> 1, 0x58
    for b in range(4, 0, -1):
        if (a + c & 0xFF) < m[x + 5]:
            break
        a -= 0x20
    else:
        return with_course(x)
    if m[SHIP + 6] != b - 1:
        return with_course(x)
    s = x + 0x100                                     # what it leaves behind
    m[x + 9], m[s + 7], m[x + 6], m[s + 6], m[x + 8] = 0x41, 0x40, 4, 3, 0x20
    m[s + 5], m[s + 2], m[s], m[x + 7] = m[x + 5], m[x + 2], 1, 3
    m[LOOPS] |= 0x20


def silo_hit(x, points=True):
    if points:
        task(0, 3)
    m[x + 4] = 0 if points else 3
    m[x + 3], m[x + 10], m[x + 7] = 0x2F, 0x20, 2
    m[LOOPS] &= ~0x20
    m[ONCE] |= 0x10
    hide(x + 0x100)


def silo_bursts(x):
    n = dec(x + 10)
    if n == 0:
        remove(x)
    elif (n & 7) == 0:
        dec(x + 3)


def silo_rises(x):
    s = x + 0x100
    n = dec(s + 7)
    if n == 0:
        silo_flies(x)
        m[x + 7] = 4
        hide(s)
        return
    m[s + 3] ^= 0x83 if n & 8 else 0x80
    if m[x] & 1 and m[x + 1] < m[s + 1]:
        m[x + 1], m[s + 1] = m[s + 1], m[x + 1]
    if dec(x + 8):
        return with_course(x)
    m[x] = m[x + 8] = 1
    silo_flies(x)


def silo_flies(x):
    if not m[SCROLLS] & 1:
        dec(x + 5)
        inc(x + 15)
        n = dec(x + 9)
        if n == 0:
            return silo_hit(x, False)
        if (n & 15) == 0:
            dec(x + 6)
    if m[CLOCK] & 1:
        m[x + 3] ^= 7


# ----------------------------------------------------------------------------- electric barriers
def barriers():
    if not kind_of_part(0xEE):
        return
    for i in range(6 if m[PART] == 10 else 2):
        x = 0x64A0 + 32 * i
        if m[x + 24] & 1:
            (barrier_comes, barrier_on)[m[x + 11]](x)


def barrier_comes(x):
    if m[SCROLLS] & 1:
        dec(x + 2, 2)
        inc(x + 5)
    if m[x + 2] == 0xFF:
        return
    m[x], m[x + 8], m[x + 9], m[x + 10], m[x + 11] = 1, 0xCB, 5, 1, 1
    m[x + 12], m[x + 13], m[x + 14] = m[x + 2], m[x + 5], 0xFF
    m[LOOPS] |= 0x40


def barrier_on(x):
    """one sprite runs along the wall so fast that you see a whole one"""
    if m[SCROLLS] & 1 and m[SHIP + 7] != 1:
        dec(x + 12, 2)
        inc(x + 13)
    a, b = m[x + 2] + 16, m[x + 5] + 8
    if a > 255 or b > 255:
        a, b = m[x + 12], m[x + 13]
    m[x + 2], m[x + 5] = a, b
    if dec(x + 14) == 0:
        if not m[WALL + 1]:
            m[LOOPS] &= ~0x40
        m[x + 11] = 0
        remove(x)


# ----------------------------------------------------------------------------- the missile for those who fly too high
def missile_waits(x):
    if exploding() or m[0x62B5] == 7:
        return
    if m[SHIP + 6] & 2:                               # low enough: it starts counting again
        return planes.missile_patience()
    if not m[CLOCK] & 1 or dec(0x628C):
        return
    copy(0x296A, x + 2, 21)
    m[x + 5] = m[x + 11] = m[SHIP + 5] + 0xD0 & 0xFF
    m[x + 6] = m[SHIP + 6] & 1
    m[x] = 1
    m[LOOPS] |= 0x10
    planes.missile_patience()


def missile_burst(x):
    planes.bursting(x)
    if m[x + 7] == 17:
        m[x + 2] = 0xFF
        planes.robot_off(x)
        m[x + 19] = 1


# ----------------------------------------------------------------------------- the robot: eight sprites and its missile
ROBOT, HITS, SCENE = 0x6660, 0x628A, 0x62A8


def robot_room():
    if not kind_of_part(0x10):
        return
    if m[HITS] >= 6:
        m[LOOPS] &= ~0x80
        m[SCENE] = 0
        return ship.robot_crashing()
    s = m[SCENE]
    if s == 0:
        return robot_enters()
    if s == 1:
        for i in range(3):
            m[0x6680 + 32 * i] = 1
        inc(SCENE)
        return
    place = m[ROBOT + 2]
    if s == 2:
        if place < 0xE1:
            m[0x6780] = 1
            m[0x628C] = 0x6F
            for i in range(4):
                m[0x66E0 + 32 * i] = 1
            inc(SCENE)
        walk(True)
    elif s == 3:
        if place < 0x80:
            inc(SCENE)
        walk(True)
    elif s == 4:
        if place >= 0xDF:
            inc(SCENE)
            for i in range(4):
                hide(0x66E0 + 32 * i)
            if m[0x628C]:
                hide(0x6780)
        walk(False)
    elif place < 0xFE:
        walk(False)
    else:
        robot_leaves()


def robot_enters():
    from . import frame
    for i in range(31):
        m[0x6401 + 32 * i] = m[0x3274 + i]
    fill(SPRITES, 0xFC, 0xFF)
    fill(0xA000, 0xFC, 0xFF)
    robot_colour()
    for i in range(8):
        x = ROBOT + 32 * i
        m[x], m[x + 2], m[x + 5], m[x + 7] = 0, 0xFF, 0x50, 0
        m[x + 6] = m[0x329B + i]
    m[0x6780] = 0
    copy(0x32A3, 0x6782, 6)
    m[ROBOT] = 1
    m[LOOPS] |= 0x80
    for i in range(8):
        m[ROBOT + 3 + 32 * i] = m[0x3293 + i]
    m[0x6670] = m[0x6671] = m[0x678D] = 0
    inc(SCENE)


def robot_leaves():
    for i in range(4):
        hide(ROBOT + 32 * i)
    m[SCENE] = 0
    m[LOOPS] &= ~0x80
    if m[0x6793] == 1:                                # its missile was shot: next round
        m[STEP] = 14
        task(0, 8)
    else:
        m[HITS] = m[HITS + 1] = m[0x62AE] = 0


def robot_colour():
    for i in range(8):
        m[ROBOT + 4 + 32 * i] = m[0x32CD + m[HITS]]


def move_robot(across, along):
    v = word(0x6665) & 0xFF | m[0x6662] << 8
    v = v + (along << 8) + across & 0xFFFF
    m[0x6665], m[0x6662] = v & 0xFF, v >> 8


def walk(near):
    if near:
        if m[0x62A9] != 6:
            inc(0x62A9)
        else:
            m[0x62A9] = 0
            move_robot(1, 0xFE)
    elif not m[CLOCK] & 1:
        move_robot(0xFF, 1)
    if m[0x62AE] != m[HITS]:
        m[0x62AE] = m[HITS]
        robot_colour()
        m[0x62AA], m[0x62AB] = 1, 0
    robot_dodges()
    robot_shakes()
    robot_parts()
    shots_in_the_room()


LEFT_RIGHT, SWUNG = ROBOT + 16, ROBOT + 17


def robot_dodges():
    n = m[0x628C]
    if not 0 < n < 0x5B:
        return
    if (m[CLOCK] ^ m[0x62AC]) & 0x20:
        if n < 0x37:
            robot_follows()
        else:
            v = m[RANDOM] & 3
            m[LEFT_RIGHT] = 0 if v == 2 else v
    if m[HITS] >= 3 and m[0x62AA]:
        robot_follows()
        m[LEFT_RIGHT] = {3: 1, 1: 3}.get(m[LEFT_RIGHT], 0)
    swing()


def robot_follows():
    """stands so that its missile points at you"""
    e = m[0x67A9] - 0x40
    s = m[SWUNG]
    if e < 0:
        m[LEFT_RIGHT] = 1 if s > 127 and s < (e & 0xFF) else 3
    else:
        m[LEFT_RIGHT] = 1 if s > 127 or s < e else 0 if s == e else 3


def swing():
    if m[0x62A9] & 7 or not m[LEFT_RIGHT]:
        return
    s = m[SWUNG]
    right = m[LEFT_RIGHT] != 3
    if right and 0x30 <= s < 0x80:
        m[LEFT_RIGHT], right = 3, False
    elif not right and 0x80 <= s < 0xE8:
        m[LEFT_RIGHT], right = 1, True
    v = m[0x6662] << 8 | m[0x6665]
    v += 0x201 if right else 0xFEFF
    inc(SWUNG, 2 if right else -2)
    m[0x6665], m[0x6662] = v & 0xFF, v >> 8 & 0xFF


def robot_shakes():
    """when it was hit"""
    b = m[CLOCK]
    changed = (m[0x62AC] ^ b) & 4
    m[0x62AC] = b
    if not changed or not m[0x62AA]:
        return
    if not m[0x62AB]:
        m[0x62AB] = 4
    if m[0x62AD]:
        m[0x62AD] = 0
        return
    m[0x62AD] = 1
    if dec(0x62AB) == 0:
        m[0x62AA] = 0


def robot_parts():
    t = 0x32BB if m[0x62AD] else 0x32A9

    def at(k):
        v = (m[0x6662] << 8 | m[0x6665]) + word(t + 2 * k)
        return v & 0xFF, v >> 8 & 0xFF

    for i in range(8):
        x = ROBOT + 32 * i
        if m[x] & 1:
            m[x + 5], m[x + 2] = at(i)
    if m[0x6780] and m[0x628C]:
        m[0x6785], m[0x6782] = at(8)


def shots_in_the_room():
    """a shot goes behind the robot or in front of it: it changes to another part of the sprite list"""
    for i in range(4):
        x, y = 0x6420 + 32 * i, 0x64A0 + 32 * i
        if not m[x] & 1 or not m[x + 15]:
            continue
        slot = m[x + 1]
        if m[x + 15] == 1:
            if not slot & 0x40:
                wait()                                # a slip in the original: a return address was left on the stack, and it was
                return                                # 0020h, where the routine for waiting starts
            new = slot - 0x44
        elif slot & 0x40:
            continue
        else:
            new = slot + 0x44
        m[SPRITES | slot] = 0xFF
        m[y + 1] = slot
        m[x + 1] = new & 0xFF
        m[x + 15] = 0
