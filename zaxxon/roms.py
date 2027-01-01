"""Finds the chips of the game, by checksum, and the recorded sounds."""
import io
import wave
import zipfile
import zlib
from pathlib import Path

import numpy as np

CHIPS = {'program': (0x6E2B4A30, 0x1C9EA398, 0x1C123EF9), 'letters': (0x07BF8C52, 0xC215EDCB), 'blocks': (0x6E07BB68, 0x0A5BCE6A, 0xA5BF1465),
         'sprites': (0xEAF0DD4B, 0x1C5369C7, 0xAB4E8A9A), 'map': (0x28D65063, 0x6284C200, 0xA95E61FD, 0x7E42691F), 'colours': (0x6CC6695B, 0xDEAA21F7)}
NAMES = {0x6E2B4A30: 'zaxxon_rom3d.u27', 0x1C9EA398: 'zaxxon_rom2d.u28', 0x1C123EF9: 'zaxxon_rom1d.u29'}


class RomError(Exception):
    pass


def files(path):
    path = Path(path)
    if path.is_dir():
        for f in sorted(path.iterdir()):
            if f.is_file() and f.stat().st_size < 5_000_000 and f.suffix.lower() != '.zip':
                yield f.name, f.read_bytes()
    elif path.is_file():
        try:
            with zipfile.ZipFile(path) as z:
                for i in z.infolist():
                    if not i.is_dir() and i.file_size < 5_000_000:
                        yield i.filename, z.read(i)
        except zipfile.BadZipFile:
            raise RomError(f'{path.name} is not a zip file.') from None
    else:
        raise RomError(f'No ROMs found at {path}.')


def load(path):
    have = {zlib.crc32(d): d for _, d in files(path)}
    missing = [c for cs in CHIPS.values() for c in cs if c not in have]
    if len(missing) == sum(map(len, CHIPS.values())):
        raise RomError(f'No Zaxxon ROMs found in {Path(path).name}.')
    if missing:
        raise RomError(f'{Path(path).name} is not the complete Zaxxon set that MAME calls "zaxxon" (rev D). Missing: ' +
                       ', '.join(NAMES.get(c, f'{c:08x}') for c in missing))
    return {k: np.frombuffer(b''.join(have[c] for c in cs), np.uint8) for k, cs in CHIPS.items()}


def find(root, given=None):
    """the ROM zip and the zip with the sounds: they are told apart by what is in them"""
    places = [Path(given).expanduser()] if given else []
    for d in (root / 'roms', root / 'samples', root, Path.cwd()):
        if d.is_dir():
            places += sorted(d.glob('*.zip')) + [d]
    rom = sound = None
    for p in dict.fromkeys(places):
        try:
            if p.is_dir():
                names = [f.name.lower() for f in p.iterdir()]
            else:
                with zipfile.ZipFile(p) as z:
                    names = [n.rsplit('/', 1)[-1].lower() for n in z.namelist()]
        except (OSError, zipfile.BadZipFile):
            continue
        if not rom and 'zaxxon.u72' in names:
            rom = p
        if not sound and '03.wav' in names and '20.wav' in names:
            sound = p
    return rom or (Path(given).expanduser() if given else root / 'roms'), sound


def load_samples(path, rate):
    """name -> samples, brought to the rate of the sound card"""
    r = {}
    for name, d in files(path):
        name = name.rsplit('/', 1)[-1].lower()
        if not name.endswith('.wav'):
            continue
        with wave.open(io.BytesIO(d)) as w:
            if w.getsampwidth() == 2:
                x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32)
            else:
                x = (np.frombuffer(w.readframes(w.getnframes()), np.uint8).astype(np.float32) - 128) * 256
            x = x.reshape(-1, w.getnchannels()).mean(1)
            n = max(1, round(len(x) * rate / w.getframerate()))
            r[name[:-4]] = np.interp(np.arange(n) * (len(x) / n), np.arange(len(x)), x).astype(np.float32)
    return r
