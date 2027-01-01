"""The game's memory: 64 KB, laid out as on the machine. 0000-4FFF holds the three program chips; only their tables are used.
"""
m = bytearray(0x10000)
tasks = []                      # small jobs (routine number, value) that are done between two pictures
sounds = []                     # what the game wrote to the sound board since the last picture: (port 0-2, value)


def word(a):
    return m[a] | m[a + 1] << 8


def setword(a, v):
    m[a] = v & 0xFF
    m[a + 1] = v >> 8 & 0xFF


def inc(a, n=1):
    """add to a byte; gives the new value"""
    v = m[a] = m[a] + n & 0xFF
    return v


def dec(a, n=1):
    v = m[a] = m[a] - n & 0xFF
    return v


def copy(a, b, n):
    """n bytes from a to b, one by one from the front, as the processor does (so it can also fill)"""
    if a < b < a + n:
        for i in range(n):
            m[b + i] = m[a + i]
    else:
        m[b:b + n] = m[a:a + n]


def fill(a, n, v):
    m[a:a + n] = bytes([v]) * n


def signed(v):
    return v - 256 if v > 127 else v


def bcd_add(a, b, carry=0):
    """two decimal digits plus two decimal digits: (sum, carry)"""
    v = a + b + carry
    r = v
    if (a & 15) + (b & 15) + carry > 9:
        r += 6
    if v > 0x99 or r > 0x9F:
        r += 0x60
    return r & 0xFF, int(r > 0xFF)


def task(d, e):
    tasks.append((d, e))


# ----------------------------------------------------------------------------- variables
LIVES_DEMO = 0x6000
SAME_COINS = 0x6003             # both coin slots cost the same
ATTRACT = 0x6004                # 1 = nobody plays
MODE = 0x6005                   # 0 power-on, 1 attract, 2 press start, 3 play
PLAYER = 0x6006                 # 0 or 1
TWO_PLAYERS = 0x6007
WAIT, WAIT_HIGH = 0x6008, 0x6009
STEP = 0x600A                   # step in this mode
RANDOM = 0x600B
SPINS = 0x600C                  # how often the program went round while it waited for the next picture
CLOCK = 0x600D                  # one less in every picture
STICK = 0x600E                  # bits: 0 right, 1 left, 2 down, 3 up, 4 fire (only when just pressed)
FIRE_BEFORE = 0x600F
COIN_PART, CREDITS = 0x6011, 0x6012
OPT_EXTRA_LIFE, OPT_LIVES, OPT_UPRIGHT = 0x6013, 0x6014, 0x6015
SCORE1, SCORE2, TOP = 0x6032, 0x6035, 0x6038
ENGINE, LOOPS, ONCE, ONCE2 = 0x603B, 0x603C, 0x603D, 0x603E     # sounds
SAVED1, SAVED2 = 0x6040, 0x6050
LIVES = 0x6067                  # ten bytes from here on are kept for each player
PLANES = 0x606B                 # enemy planes left
GOT_EXTRA = 0x606C
DIFFICULTY = 0x606E
ROUND = 0x606F
PART = 0x6070                   # which part of the course: see tbl_parts
SCROLLS = 0x6200                # 1 = the course moves in this picture
SHIP = 0x6400
SPRITES = 0x6900                # copied to the sprite hardware in every picture
SCREEN = 0x8000


# ----------------------------------------------------------------------------- waiting
def wait_long():
    """rst 18h: true once the long timer has run out"""
    return dec(WAIT_HIGH) == 0


def wait():
    """rst 20h: true once both timers have run out"""
    return dec(WAIT) == 0 and wait_long()


def exploding():
    """rst 10h"""
    return m[SHIP + 7] == 1


def kind_of_part(mask):
    """is this one of the kinds of parts (1-8) in the mask?"""
    return mask >> (m[0x6071 + m[PART]] - 1 & 7) & 1


def random():
    v = m[RANDOM] + m[SPINS]
    r = (v & 0xFF) - m[CLOCK]
    v = m[RANDOM] = (r & 0xFF) + m[STICK] + (r < 0) & 0xFF
    return v


def hide(x):
    """object x is gone"""
    m[x] = 0
    m[SPRITES | m[x + 1]] = 0xFF


def before(x, slot):
    """the lower of two places in the sprite list goes to x, the other one is given back"""
    if m[x + 1] >= slot:
        m[x + 1], slot = slot, m[x + 1]
    return slot
