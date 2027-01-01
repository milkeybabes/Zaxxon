"""Settings, kept in config.json next to play.py (created on the first run)."""
import json
from pathlib import Path

DEFAULTS = {
    'video': {'fullscreen': False, 'smooth': False},
    'sound': {'enabled': True, 'rate': 48000, 'volume': 100},
    'game': {'lives': 3, 'extra_life': 10000, 'up_means_climb': False, 'invincible': False},
    'controls': {'up': ['up'], 'down': ['down'], 'left': ['left'], 'right': ['right'], 'fire': ['left ctrl', 'z'],
                 'start1': ['1', 'return'], 'start2': ['2'], 'coin': ['5', 'c'], 'pause': ['p']},
}


def load(folder):
    c = json.loads(json.dumps(DEFAULTS))
    f = Path(folder) / 'config.json'
    if f.exists():
        try:
            merge(c, json.loads(f.read_text(encoding='utf-8')))
        except ValueError as e:
            print(f'config.json was not understood ({e}); using the standard settings')
    else:
        try:
            f.write_text(json.dumps(DEFAULTS, indent=2), encoding='utf-8')
        except OSError:
            pass
    return c


def merge(into, new):
    for k, v in new.items():
        if isinstance(v, dict) and isinstance(into.get(k), dict):
            merge(into[k], v)
        else:
            into[k] = v


def switches(game):
    """the two DIP switches inside the machine"""
    v = 0x40                                                             # sound on, upright cabinet
    v |= {20000: 0x01, 30000: 0x02, 40000: 0x00}.get(int(game['extra_life']), 0x03)
    v |= {4: 0x10, 5: 0x20, 0: 0x00}.get(int(game['lives']), 0x30)       # 0: as many as you like
    return v, 0x33                                                       # one coin, one credit
