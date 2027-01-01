"""One-time Rev D import. Cache decoded pixels and the addressable Z80 table space."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile
import numpy as np
from . import roms
from .video import Video

def prepare(root, given=None):
    target = root / 'data' / 'zaxxon-v1.npz'
    if target.is_file() and not given:
        try:
            with np.load(target, allow_pickle=False) as data:
                return {k:data[k] for k in ('program','letters','strip','pictures','palette','text_colour')}
        except (OSError, KeyError, ValueError, EOFError, BadZipFile):
            print('Cache unreadable. Trying a fresh import.')
    path, _ = roms.find(root, given)
    raw = roms.load(Path(given) if given else path)
    v = Video(raw, bytearray(65536))
    data = dict(program=raw['program'], letters=v.letters, strip=v.strip,
                pictures=np.stack([s[0][0] for s in v.sprites]),
                palette=v.palette, text_colour=v.text_colour)
    target.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
        try:
            np.savez_compressed(temp, **data)
        except Exception:
            temp.close()
            Path(temp.name).unlink(missing_ok=True)
            raise
    os.replace(temp.name,target)
    print(f'Imported Rev D graphics and tables into {target}. The ROM zip can now be removed.')
    return data

def samples(root):
    # Only inspect the optional recordings directory on normal launches.
    folder = root / 'samples'
    for path in [*sorted(folder.glob('*.zip')), folder]:
        if path.exists():
            try:
                names={n.split('/')[-1].lower() for n,_ in roms.files(path)}
                if {'03.wav','20.wav'} <= names:
                    return path
            except roms.RomError:
                continue
