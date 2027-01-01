"""The frame of the game: power-on, attract mode, coins, lives, scores and the high score entry."""
from .memory import *
from . import play


# ----------------------------------------------------------------------------- text and numbers
def text(n):
    """task 3: text n of the table; with bit 7 it is wiped out instead"""
    a = word(0x03BB + 2 * (n & 0x7F))
    at = word(a)
    a += 2
    while m[a] != 0x3F:
        m[at] = 0x60 if n & 0x80 else m[a]
        a += 1
        at = at - 32 & 0xFFFF


def show_number(a, at, n=3):
    """n bytes with two digits each, the highest first, ending at the lowest; every digit is one column further"""
    for i in range(n):
        for d in (m[a - i] >> 4, m[a - i] & 15):
            m[at] = d
            at -= 32


def show_score(n):
    """task 2: score of player 1, player 2, top, or all three"""
    for i in ((2, 1, 0) if n == 3 else (n,)):
        show_number(SCORE1 + 2 + 3 * i, (0x8322, 0x8324, 0x8320)[i])


def zero_score(n):
    """task 1"""
    for i in ((2, 1, 0) if n == 3 else (n,)):
        fill(SCORE1 + 3 * i, 3, 0)
        show_score(i)


def add_points(n):
    """task 0: n is the number in the table of points, which grow with the rounds"""
    if m[ATTRACT] & 1:
        return
    a = SCORE2 if m[PLAYER] else SCORE1
    t = 0x6240 + 3 * n
    c = 0
    for i in range(3):
        m[a + i], c = bcd_add(m[a + i], m[t + i], c)
    show_score(m[PLAYER] and 1)
    if m[a:a + 3][::-1] > m[TOP:TOP + 3][::-1]:
        copy(a, TOP, 3)
        show_score(2)


def show_credits(always=False):
    """task 4"""
    if always or m[ATTRACT] & 1:
        text(4)
        show_number(CREDITS, 0x829A, 1)


def add_coins(e):
    """task 5: e is what the coin slots said; bit 7 the service button, bit 6 slot B, bit 5 slot A"""
    if e & 0x80:
        coin(3)
    else:
        if e & 0x40:
            coin(m[0xC003])
        if e & 0x20:
            coin(m[0xC003] >> 4)
    show_credits()


def coin(price):
    price &= 15
    t = 0x0650 + 2 * price
    v = m[t] + m[COIN_PART]
    m[COIN_PART] = v & 0xFF if v & 0xF0 else 0
    c, _ = bcd_add(m[t + 1], m[CREDITS], v >> 8)
    m[CREDITS] = min(c, 0x90)
    if price == 6 and m[CREDITS] == 2 and m[COIN_PART] == 0:
        setword(COIN_PART, word(COIN_PART) - 1)


def show_lives(_=0):
    """task 6: the ships that are left, and the round flags"""
    if m[ATTRACT] & 1:
        return
    for i in range(10):
        m[0x839C - 32 * i] = m[0x839D - 32 * i] = 0x10
    n = m[LIVES] - 1 & 0xFF
    if 0 < n < 7:
        for i in range(2 * n):
            at = 0x839C - 32 * i
            m[at], m[at + 1] = (0xFD, 0xFE) if i & 1 else (0xFB, 0xFC)
    show_flags()


def show_flags():
    """one flag for each round; five make a big one"""
    for i in range(24):
        m[0x81DC - 32 * i + (i // 12) * (32 * 12 + 1)] = 0x10
    fives, ones = divmod(m[ROUND], 5)
    if fives >= 4:                                    # from round 20 on, the biggest one is all there is
        m[0x817D] = m[0x817C] = 0x10
        for i in range(8):
            m[0x815C - 32 * i] = 0x98 + i
            m[0x815D - 32 * i] = 0x88 + i
        return
    if fives:
        c = 0x91 + 2 * (fives - 1)
        if c == 0x95:
            m[0x819C], m[0x819D] = 0x97, 0x87
        m[0x81DC], m[0x81DD], m[0x81BC], m[0x81BD] = c, c - 0x10, c + 1, c - 0x0F
    for i in range(ones):
        m[0x817C - 32 * i], m[0x817D - 32 * i] = 0x90, 0x80


def show_planes(_=0):
    """task 7: how many enemy planes are left"""
    text(0x1A)
    text(0x1B)
    m[0x811B], m[0x80FB] = 0xFF, 0x34
    show_number(PLANES, 0x80DB, 1)


def show_fuel(n):
    """task 8: a bar of 16 characters with 8 steps each"""
    if m[0x62B0] & 1:
        return
    at = 0x82DE
    for i in range(16):
        n -= 8
        if n < 0:
            m[at] = n + 8 + 0xF0
            for k in range(1, 16 - i):
                m[at - 32 * k] = 0xF0
            return
        m[at] = 0xF8
        at -= 32


TASKS = (add_points, zero_score, show_score, text, show_credits, add_coins, show_lives, show_planes, show_fuel)


# ----------------------------------------------------------------------------- the picture
def background_off():
    m[0xFFFB] = 0
    fill(SPRITES, 0xFC, 0xFF)
    fill(0xA000, 0xFC, 0xFF)


def clear_all():
    background_off()
    fill(SCREEN, 0x400, 0x60)


def clear_middle():
    clear_text()
    background_off()


def clear_text():
    """only what lies over the slanted playfield; the fuel, the height and the scores stay"""
    m[0x83A8], m[0x83A9] = 0x10, 0x5C
    at, t = 0x83AA, 0x36BE
    while m[t]:
        for k in (0, 1):
            fill(at - 32 * k, m[t], 0x60)
        at -= 32
        at -= 32 if at & 31 == 0 else 33
        t += 1


def silence():
    for i in range(3):
        sounds.append((i, 0xFF))
    m[ENGINE:ENGINE + 4] = b'\x0C\0\0\0'


def label_1up():
    task(3, 3)
    task(2, 2)
    _label(0x8362, 1)


def label_2up():
    _label(0x8364, 2)


def _label(at, n):
    m[at], m[at + 32], m[at + 64] = 0x20, 0x25, n
    task(2, n - 1)


# ----------------------------------------------------------------------------- one picture
def power_on():
    fill(0x6000, 0xFFF, 0)
    fill(SCREEN, 0x400, 0x10)
    fill(0xA000, 0x100, 0xFF)
    fill(SPRITES, 0x100, 0xFF)
    fill(0xC000, 3, 1)
    tasks.clear()
    # Rev D enters the idle loop before the first interrupt reads the DIP switches.
    # The zero bonus threshold sets 606C and increments 6067 once at boot.
    extra_life()
    silence()
    m[0xFFF0] = 1
    for a in (0xFFF1, 0xFFF8, 0xFFF9, 0xFFFA, 0xFFFB):
        m[a] = 0


def picture(pad1=0, pad2=0, keys=0, coins=0):
    """everything the game does in one picture. pad: 1 right, 2 left, 4 down, 8 up, 16 fire. keys: 4 start 1, 8 start 2.
    coins: 32 slot A, 64 slot B, 128 service"""
    sounds.clear()
    m[0xC100] = keys
    copy(SPRITES, 0xA000, 0x80)
    if not m[ATTRACT]:
        v = pad1 if m[OPT_UPRIGHT] or not m[PLAYER] else pad2
        m[STICK] = v & ~m[FIRE_BEFORE]
        m[FIRE_BEFORE] = v & 0x10
    dec(CLOCK)
    random()
    if coins:
        if coins & 0x20:
            inc(0x6020)
        if coins & 0x40:
            inc(0x6020 if m[SAME_COINS] else 0x6023)
        task(5, coins)
    counter(0x6020)
    counter(0x6023)
    if m[0xC002] & 0x40:
        send_sounds()
    (first_picture, attract, press_start, play_game)[m[MODE]]()


def counter(a):
    """the mechanical coin counters want slow pulses"""
    if not m[a + 2]:
        if m[a]:
            dec(a)
            m[a + 1], m[a + 2] = 5, 1
    elif dec(a + 1) == 0:
        m[a + 2] = 0
        if m[MODE] != 3:
            sounds.extend(((2, 0xFE), (2, 0xFF)))


def send_sounds():
    if m[ATTRACT] & 1:
        return
    sounds.append((0, m[ENGINE] & 0x0F | ~m[LOOPS] & 0xF0))
    v = ~m[ONCE] & 0xFF
    sounds.extend(((1, v), (1, v | 0xF0)))
    m[ONCE] = ~(v | 0xF0) & 0xFF
    sounds.extend(((2, ~m[ONCE2] & 0xFF), (2, 0xFF)))
    m[ONCE2] = 0


def between_pictures(spins=1):
    """what the machine does while it waits for the next picture"""
    first = True
    while True:
        while tasks:
            d, e = tasks.pop(0)
            TASKS[d](e)
        blink_label()
        extra_life()
        if first:
            m[SPINS] = m[SPINS] + spins & 0xFF
            first = False
            if m[STEP] in (7, 12):
                play.next_difficulty()
                show_height()
        if not tasks:
            break


def blink_label():
    if m[CLOCK] & 15 or m[ATTRACT] & 1:
        return
    p = m[PLAYER]
    if m[CLOCK] & 16:
        at = 0x83A4 if p else 0x83A2
        m[at] = m[at - 32] = m[at - 64] = 0x10
        if not m[TWO_PLAYERS]:
            return
        p ^= 1
    at = 0x83A4 if p else 0x83A2
    m[at], m[at - 32], m[at - 64] = p + 1, 0x25, 0x20


def extra_life():
    if not m[GOT_EXTRA] and m[SCORE2 + 2 if m[PLAYER] else SCORE1 + 2] >= m[OPT_EXTRA_LIFE]:
        m[GOT_EXTRA] = 1
        inc(LIVES)
        show_lives()


def show_height():
    """the bar at the left"""
    at = 0x83B4
    m[at], m[at - 1] = 0x1C, 0xD4
    at -= 2
    h = m[SHIP + 0x17]
    for i in range(h >> 4):
        m[at], m[at - 1] = 0xDB, 0xD3
        at -= 2
    if h & 8:
        m[at] = 0xDB
        at -= 1
    m[at] = (h & 15) + 0xE0
    if not h & 4:
        m[at + 1] = (h & 15) + 0xD0
    at -= 1
    while at & 0xFF != 0xA8:
        m[at] = 0xE8 if at & 1 else 0xE0
        at -= 1
    m[at] = 0x18


# ----------------------------------------------------------------------------- modes 0, 1 and 2
def first_picture():
    clear_all()
    copy(0x06C3, SCORE1, 9)
    copy(0x0742, 0x6100, 0x7E)
    m[STEP] = 0
    m[ATTRACT] = m[0xC006] = m[MODE] = 1
    read_switches()
    label_1up()
    task(3, 3)
    task(2, 2)
    task(2, 0)


def read_switches():
    d = ~m[0xC002] & 0xFF
    m[OPT_EXTRA_LIFE] = ((d & 1) << 1 | d >> 1 & 1) + 1
    m[OPT_LIVES] = ((d >> 4 & 1) << 1 | d >> 5 & 1) + 3
    m[OPT_UPRIGHT] = d >> 7
    m[SAME_COINS] = int(m[0xC003] >> 4 == m[0xC003] & 15)


def attract():
    if m[CREDITS]:
        m[STEP] = 0
        inc(MODE)
        return
    (attract_scores, attract_clear, play.new_course, play.empty_screen, play.first_objects, play.first_part, play.take_off, play.flying_demo,
     play.crash, demo_over)[m[STEP]]()


def attract_scores():
    clear_all()
    for i in (7, 8, 9, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x1C):
        task(3, i)
    task(4, 0)
    label_1up()
    if m[TWO_PLAYERS]:
        label_2up()
    m[WAIT_HIGH] = 0
    inc(STEP)


def attract_clear():
    if wait_long():
        clear_all()
        m[LIVES] = 1
        copy(0x08D3, 0x606A, 7)
        copy(0x08DA, 0x6071, 15)
        play.reset_planes()
        inc(STEP)


def demo_over():
    m[STEP] = 0


def press_start():
    if m[STEP] == 0:
        clear_all()
        if m[TWO_PLAYERS]:
            label_2up()
        label_1up()
        task(3, 0x1C)
        read_switches()
        inc(STEP)
        task(4, 0)
        for i in range(0x12, 0x19):
            task(3, i)
        m[0xFFF1] = 0
        invite()
        return
    keys = m[0xC100] & invite()
    if not keys:
        return
    m[PLAYER] = m[TWO_PLAYERS] = 0
    if keys != 4:                                     # two players
        pay()
        new_player(SAVED2)
        task(1, 1)
        m[TWO_PLAYERS] = 1
    task(1, 0)
    pay()
    clear_middle()
    new_player(SAVED1)
    copy(0x08DA, 0x6071, 15)
    m[STEP] = m[ATTRACT] = 0
    m[MODE] = 3


def invite():
    """asks for the start button; gives the buttons that count"""
    one = m[CREDITS] == 1
    text(5 if one else 6)
    show_credits(True)
    return 4 if one else 12


def pay():
    m[CREDITS] = m[CREDITS] - 1 - (6 if m[CREDITS] & 15 == 0 else 0) & 0xFF
    task(4, 0)


def new_player(a):
    """lives, then what a new player starts with"""
    m[a] = m[OPT_LIVES]
    copy(0x08D3, a + 3, 7)


# ----------------------------------------------------------------------------- mode 3: play
def play_game():
    PLAY_STEPS[m[STEP]]()


def next_player():
    clear_middle()
    silence()
    m[0xFFF1] = 0
    copy(SAVED2 if m[PLAYER] else SAVED1, LIVES, 10)
    if m[TWO_PLAYERS]:
        task(3, m[PLAYER])
    m[WAIT_HIGH] = 0x81 if m[TWO_PLAYERS] else 1
    m[STEP] = 6
    m[0x6206] = 5
    play.draw_borders()


def player_ready():
    if wait_long():
        clear_middle()
        inc(STEP)


def course_done():
    """after Zaxxon"""
    clear_middle()
    task(3, 0x1D)
    task(3, 0x1E)
    n = m[ROUND]
    if n & 1:
        n >>= 1
        task(3, 0x1F + (n if n < 3 else 3 if n < 9 else 4))
    if m[0x628A] < 6:
        task(3, 0x19)
    m[WAIT], m[WAIT_HIGH] = 0, 1
    inc(STEP)


def next_round():
    silence()
    if not wait():
        return
    clear_middle()
    m[STEP] = 7
    m[PART] = 1
    n = inc(ROUND)
    m[DIFFICULTY] = min(5, n)
    m[PLANES] = m[0x28EA + m[DIFFICULTY]]
    m[ROUND] = min(n, 40)


def life_lost():
    silence()
    clear_middle()
    if m[OPT_LIVES] >= 6:                             # free play
        inc(LIVES)
    p = m[PLAYER]
    left = dec(LIVES)
    copy(LIVES, SAVED2 if p else SAVED1, 10)
    if left:
        m[STEP] = 7
        if m[SAVED1] if p else m[TWO_PLAYERS]:
            m[STEP] = 20
            clear_all()
        return
    rank_score(SCORE2 if p else SCORE1, 3 if p else 1)
    if m[TWO_PLAYERS]:
        task(3, p)
    task(3, 2)
    m[WAIT], m[WAIT_HIGH] = 0, 1
    inc(STEP)


def game_over():
    if not wait():
        return
    inc(STEP, 2)
    if m[TWO_PLAYERS] and m[SAVED1 if m[PLAYER] else SAVED2]:
        clear_all()
        return
    inc(STEP)


def change_player():
    m[0xC006] = m[OPT_UPRIGHT] | m[PLAYER]
    m[PLAYER] ^= m[TWO_PLAYERS]
    m[STEP] = 0


# ----------------------------------------------------------------------------- the six best scores
def rank_score(score, owner):
    """every line of the list is 21 bytes: where it stands, the text, whose it is (1 or 3 = waiting for a name), the score"""
    m[0x618D] = owner
    if m[ATTRACT] & 1:
        return
    copy(score, 0x618E, 3)
    for i in range(3):
        v = m[0x6190 - i]
        m[0x6182 + 2 * i], m[0x6183 + 2 * i] = v >> 4, v & 15
    fill(0x6188, 4, 0x10)
    m[0x618C] = 0x3F
    for line in range(5, -1, -1):
        a = 0x6104 + 21 * line
        b = a + 21
        if m[b + 12:b + 15][::-1] < m[a + 12:a + 15][::-1]:
            return
        m[a:a + 15], m[b:b + 15] = m[b:b + 15], m[a:a + 15]


def look_for_name():
    clear_middle()
    m[PLAYER] = 0
    marks = [m[0x610F + 21 * i] for i in range(6)]
    if 1 in marks:
        m[0xC006] = 1 | m[OPT_UPRIGHT]
    elif 3 in marks:
        m[PLAYER] = 1
        m[0xC006] = m[OPT_UPRIGHT]
    else:
        m[STEP] = 0
        m[0xC006] = m[MODE] = m[ATTRACT] = 1
        return
    m[WAIT_HIGH] = 0
    inc(STEP)
    for i in range(0x0A, 0x11):
        task(3, i)


REPEAT, SECONDS, PICTURES, LETTER, PLACE, OWNER = 0x6016, 0x6017, 0x6018, 0x6019, 0x601A, 0x601C


def enter_name():
    show_credits(True)
    if not m[WAIT_HIGH]:
        m[0xFFF1] = 0
        m[WAIT_HIGH] = 1
        m[REPEAT:REPEAT + 4] = b'\x0A\x14\x3E\0'
        setword(PLACE, 0x818B)
        a = 0x610F
        for i in range(5):
            if m[a] == m[PLAYER] * 2 + 1:
                break
            a += 21
        setword(OWNER, a)
        setword(0x601E, a - 4)
        letter_frame(0, 0)
    if dec(PICTURES) == 0:
        m[PICTURES] = 0x3E
        if dec(SECONDS) == 0:
            return name_done()
        m[0x814E], m[0x812E] = divmod(m[SECONDS], 10)
    left = m[REPEAT]
    m[REPEAT] = 0x0A
    if m[STICK] & 16:
        underline()
        at, n = word(PLACE), m[LETTER]
        if n == 0x1D:                                 # END
            return name_done()
        if n == 0x1C:                                 # RUB
            at = min(at + 0x40, 0x818B)
            m[at] = 0x10
            setword(PLACE, at)
        elif at != 0x80CB:
            m[at] = n + 0x11
            setword(PLACE, at - 0x40)
    elif not m[STICK] & 3:
        m[REPEAT] = 1
    elif left != 1:
        m[REPEAT] = left - 1 & 0xFF
    else:
        old = m[LETTER]
        m[LETTER] = (old + (1 if m[STICK] & 1 else -1)) % 30
        letter_frame(old, m[LETTER])
    if m[CLOCK] & 15:
        return
    at = underline()
    p = m[PLAYER]
    if m[CLOCK] & 16:
        m[at] = 0x10
        for i in range(6):
            m[(0x8324 if p else 0x8322) - 32 * i] = 0x10
    else:
        show_score(p)


def underline():
    at = word(PLACE) + 1
    if at & 0xFF != 0xCC:
        m[at] = 0x2D
    return at


def letter_frame(old, new):
    for n, c in ((old, 0xB8), (new, 0xB0)):
        at = word(0x0E06 + 2 * n)
        for i in range(3):
            m[at], m[at + 2] = c, c + 1
            c += 2
            at -= 32


def name_done():
    m[word(OWNER)] = 0
    m[WAIT_HIGH] = 0
    inc(STEP)
    for i in range(3):
        m[word(0x601E) + i] = m[0x818B - 0x40 * i]
    clear_middle()
    for i in range(0x11, 0x19):
        task(3, i)
    task(2, m[PLAYER])


def show_name():
    """the new line of the list blinks"""
    show_credits(True)
    if dec(WAIT_HIGH) == 0:
        dec(STEP, 2)
        return
    if m[CLOCK] & 15 == 0:
        text(0x13 + (word(OWNER) - 0x610F) // 21 | (0x80 if m[CLOCK] & 16 else 0))


PLAY_STEPS = {0: next_player, 6: player_ready, 7: play.new_course, 8: play.empty_screen, 9: play.first_objects, 10: play.first_part,
              11: play.take_off, 12: play.flying, 13: play.crash_player, 14: course_done, 15: next_round, 16: play.crash, 17: life_lost,
              18: game_over, 20: change_player, 21: look_for_name, 22: enter_name, 23: show_name}
