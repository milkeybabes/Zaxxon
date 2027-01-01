"""Who touches whom.

An object (32 bytes) has: +0 on, +1 its place in the sprite list, +2 +3 +4 +5 the sprite itself (place along the course, picture, colour,
place across), +6 how deep it stands (height), +7 what happens to it: 0 fine, 1 crash, 2 shot. The boxes are in the program chips: four
signed numbers, measured in the slanted directions of the picture.

A sprite with a lower number is drawn over the others. So whenever two objects come close and don't touch, `order` makes sure that the one
in front has the lower number. That is all there is to the depth of Zaxxon.
"""
from .memory import *


class Finished(Exception):
    """the ship has crashed: nothing else matters in this picture"""


def near(across, along):
    """both less than 32 dots apart: twice the distance across, distance along"""
    if not (-32 <= across < 32 and -32 <= along < 32):
        return None
    return across * 2 & 0xFF, along & 0xFF


def box1(t, c, b):
    """b, c inside the box at t"""
    return (m[t] + c - b & 0x80 == 0 and m[t + 1] - c - b & 0x80 == 0 and
            m[t + 2] - c - b & 0x80 and m[t + 3] + c - b & 0x80)


def box2(t, u, c, b):
    """the same for two boxes; the second one is read backwards from u"""
    return (m[t] - m[u] + c - b & 0x80 == 0 and m[t + 1] - m[u - 1] - c - b & 0x80 == 0 and
            m[t + 2] - m[u - 2] - c - b & 0x80 and m[t + 3] - m[u - 3] + c - b & 0x80)


def order(x, y, d):
    """d below zero: x is in front"""
    if (m[x + 1] - m[y + 1] ^ d) & 0x80:
        m[x + 1], m[y + 1] = m[y + 1], m[x + 1]


def order_by_place(x, y, c, b):
    order(x, y, (signed(b) >> 1) + c)


def boxes_of(y):
    """the last number of the first box of object y"""
    return word(y + 30) + 3


# ----------------------------------------------------------------------------- two boxes: the ship and things with a size of their own
def meet(x, y, t, u, how=None):
    p = near(m[y + 5] - m[x + 5], m[y + 2] - m[x + 2])
    if not p or not box2(t, u, *p):
        return
    c, b = p
    if m[x + 6] != m[y + 6]:
        return order(x, y, m[x + 6] - m[y + 6])
    state = m[y + 7]
    if how is None:
        return order_by_place(x, y, c, b)
    if how == 'missile':
        c = (m[y + 15] - m[0x67A8]) * 2 & 0xFF
    elif how == 'ground':
        c = (m[y + 5] - m[0x67A8]) * 2 & 0xFF
        d = m[y + 28] - m[x + 23]                     # is the ship higher than the thing?
        if d < 0:
            return order(x, y, d)
        if state >= 3:
            return order(x, y, ~state)
    if how == 'ground':
        touch = state != 2
    else:
        touch = state > 2
        if state < 2:
            return order_by_place(x, y, c, b)
    if touch:
        if box2(t + 4, u + 4, c, b):
            m[x + 7] = m[y + 7] = 1
            return
    elif m[x + 7] < 3:
        if m[x + 7] == 1:
            raise Finished
        m[x + 7] = 2
    order_by_place(x, y, c, b)


# ----------------------------------------------------------------------------- one box: shots
def struck(x, y, t, how):
    p = near(m[y + 5] - m[x + 5], m[y + 2] - m[x + 2])
    if not p or not box1(t, *p):
        return
    c, b = p
    if m[x + 6] != m[y + 6]:
        return order(x, y, m[x + 6] - m[y + 6])
    test = True
    if how == 'height':
        d = m[y + 28] - m[x + 23]
        if d < 0:
            return order(x, y, d)
    elif how == 'plane':
        test = m[x + 7] >= 3
    elif how == 'ground':
        c = c + m[y + 14] & 0xFF
        test = m[x + 7] < 2
    elif how == 'order':
        test = False
    if test and box1(t + 4, c, b):
        m[x + 7] = m[y + 7] = 1
        return
    order_by_place(x, y, c, b)


def group(a, n):
    return [y for y in range(a, a + 32 * n, 32) if m[y] & 1]


SHOTS = 0x6420


def collisions():
    if exploding():
        return
    try:
        {0: in_space, 4: in_space, 2: over_fortress, 6: over_fortress, 10: robot_room, 14: robot}.get(m[PART], between_walls)()
    except Finished:
        pass


def in_space():
    for i in range(5):
        x = 0x66E0 + 32 * i
        if m[x] & 1:
            for y in group(x + 32, 5 - i):
                meet(x, y, word(x + 30), boxes_of(y))
    for y in group(0x66E0, 6):
        meet(SHIP, y, word(SHIP + 30), boxes_of(y), 'plane')
    for y in group(0x65E0, 8):
        struck(SHIP, y, word(SHIP + 30), 'always')
    for x in group(0x66E0, 6):
        for y in group(SHOTS, 4):
            struck(x, y, word(x + 30), 'plane')
    if m[0x64E0] & 1:
        for y in group(SHOTS, 4):
            struck(0x64E0, y, 0x18AB, 'plane')


def over_fortress():
    between_walls()
    for x in group(0x64E0, 4):
        for y in group(0x6660, 3):
            struck(x, y, 0x1883, 'order')
    for x in group(0x64E0, 4):
        for y in group(SHOTS, 4):
            struck(x, y, 0x1883, 'plane')
    for y in group(0x64E0, 4):
        meet(SHIP, y, 0x1863, 0x1886, 'missile')
    for y in group(0x65E0, 4):
        meet(SHIP, y, 0x1863, 0x1906)
    ground_targets(0x67C0)


def ground_targets(moving):
    for y in group(0x6660, 3):
        struck(SHIP, y, 0x1863, 'height')
    for y in group(0x66C0, 7):
        meet(SHIP, y, 0x1863, boxes_of(y), 'ground')
    for x in group(0x66C0, 7):
        for y in group(SHOTS, 4):
            struck(x, y, word(x + 30), 'ground')
    homing_missile(moving)


def homing_missile(x):
    """against the shots and the ship"""
    if not m[x] & 1:
        return
    for y in group(SHOTS, 4):
        if m[x + 6] == m[y + 6] and m[y + 7] < 2:
            p = near(m[y + 5] - m[x + 5], m[y + 2] - m[x + 2])
            if p and box1(0x18FF, *p):
                m[x + 7] = 1
                m[y + 7] = 2
    y, x = x, SHIP
    if m[x + 6] == m[y + 6] and m[y + 13] >= 3:
        p = near(m[y + 5] - m[x + 5], m[y + 2] - m[x + 2])
        if p and box2(0x1867, 0x1902, *p):
            m[x + 7] = m[y + 13] = 1


# ----------------------------------------------------------------------------- walls and force fields
class Struck(Exception):
    pass


def between_walls():
    barriers(2)
    x = 0x6560
    near_wall = m[x + 8]
    if not near_wall and not m[x + 28]:
        return
    m[x + 24] = 4
    pass_wall(x, SHIP)
    if near_wall:
        for y in group(SHOTS, 4):
            if m[y + 7] < 2:
                shot_at_wall(x, y)


def robot_room():
    for x in (0x6560, 0x65E0):
        m[x + 24] = 4
        if m[x + 8] or m[x + 28]:
            pass_wall(x, SHIP)
    for x in (0x6560, 0x65E0):
        if m[x + 8]:
            for y in group(SHOTS, 4):
                if m[y + 7] < 2:
                    shot_at_wall(x, y)
    barriers(6)
    ground_targets(0x67C0)


def barriers(n):
    """the electric barriers"""
    for x in group(0x64A0, n):
        pass_wall(x, SHIP)
    for x in group(0x64A0, n):
        for y in group(SHOTS, 4):
            if m[y + 7] < 2 and m[x + 6] == m[y + 6]:
                d = (m[y + 2] - m[y + 12] & 0xFF) - m[x + 8]
                if 0 <= d < 5:
                    m[y + 7] = 2


def pass_wall(x, y):
    """+8 counts down to the moment the wall is at the ship, +26 how long it is"""
    try:
        s = m[x + 7]
        if s == 0:
            if dec(x + 8):
                m[y + 1] = put_between(x, 5, m[y + 1])
                return
            gap(x, y, 0x1624, 1, m[y + 2])
            m[x + 26] = 0x14
            m[x + 27] = m[0x1537 + m[x + 6]]
            m[0x628E] = m[x + 28] = m[x + 7] = 1
            if not m[x + 24] & 1:
                m[0x62AF] = 1
                m[x + 26] = 0x1E
            return
        m[y + 1] = put_between(x, m[x + 9] if s == 1 else 1, m[y + 1])
        if s == 1:
            if dec(x + 26) == 0:
                m[0x628E] = 0
                m[x + 7] = 2
            else:
                gap(x, y, 0x1624, 1, m[y + 2])
        if dec(x + 27) == 0:
            m[x + 28] = m[x + 7] = 0
            if not m[x + 24] & 1:
                m[0x62AF] = 0
    except Struck:
        pass


def shot_at_wall(x, y):
    try:
        if m[y + 22]:
            m[y + 1] = put_between(x, m[x + 9], m[y + 1])
            m[y + 22] = 0
        elif (m[y + 2] - m[y + 12] & 0xFF) < m[x + 8]:
            m[y + 1] = put_between(x, 5, m[y + 1])
        else:
            gap(x, y, 0x162E, 2, m[y + 12])
            m[y + 22] = 1
    except Struck:
        pass


def gap(x, y, t, what, place):
    """does y go through the hole of wall x? If not, `what` happens to it"""
    if m[x + 24] & 1:
        if m[x + 6] != m[y + 6]:
            return
    elif m[x + 6] >= m[y + 6]:
        if m[x + 6] != m[y + 6]:
            m[y + 1] = put_between(x, 5, m[y + 1])
            return
        c = 2 * (m[x + 9] - 1) & 0xFF
        t += c
        if place >= m[t]:
            v = m[x + 10] - 1 & 0xFF
            t += (v << 1 | v >> 7) - c & 0xFF
            if place < m[t + 1]:
                return
    m[y + 7] = what
    raise Struck


def put_between(x, n, slot):
    """a wall is made of several sprites: behind the first n - 1, before the others"""
    for i in range(m[x + 24]):
        if not m[x + 32 * i] & 1:
            break
        a = x + 32 * i + 1
        n -= 1
        if n:
            if slot >= m[a]:
                slot, m[a] = m[a], slot
        else:
            n = 1
            if slot < m[a]:
                slot, m[a] = m[a], slot
    return slot


# ----------------------------------------------------------------------------- the robot
def robot():
    """only six shots on its missile count: +15 of a shot says where it went"""
    x = 0x6660
    if m[x] & 1:
        for y in group(SHOTS, 4):
            if m[y + 23] & 1:
                continue
            if m[y + 1] >= 0x30:
                m[y + 15] = 1
            if not m[y + 6]:
                continue
            place, c = m[y + 2], m[x + 2]
            h = (signed(place - c & 0xFF) >> 1) + m[x + 5] & 0xFF
            if (m[y + 5] + m[y + 14] & 0xFF) >= h:
                continue
            m[y + 15] = m[y + 23] = 1
            v = c + 0x13 & 0xFF
            if v < place:
                continue
            m[y + 15] = 2
            if (v - 0x1B & 0xFF) >= place:
                continue
            m[y + 15] = 1
            m[x + 7] = m[y + 7] = 2
    homing_missile(0x6780)


# ----------------------------------------------------------------------------- free places
def shadow_meets():
    """what lies under the ship, for its shadow: 0 nothing, 1 or 2 something"""
    x = 0x67A0
    found, hit = 0, x
    for y in group(0x6660, 2):
        p = near(m[y + 5] - m[x + 8], m[y + 2] - m[x + 2])
        if p and box1(0x18FB, *p):
            found, hit = 1, y
            break
    for y in group(0x66C0, 7):
        p = near(m[y + 5] - m[x + 8], m[y + 2] - m[x + 2])
        u = boxes_of(y)
        if p and box2(0x18FB, u, *p):
            c, b = signed(p[0]) >> 1, p[1]
            u += 5
            on_top = (m[u] - b & 0x80 == 0 and m[u + 1] - b & 0x80 and
                      m[u + 2] - c & 0x80 == 0 and m[u + 3] - c & 0x80)
            return (2 if on_top else 1), y
    return found, hit


def send_sprites():
    """every object that is on goes to its place in the sprite list"""
    for x in range(SHIP, SHIP + 32 * 31, 32):
        if m[x] & 1:
            a = SPRITES + m[x + 1]
            m[a:a + 4] = m[x + 2:x + 6]
