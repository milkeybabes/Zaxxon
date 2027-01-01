"""Hands the sound to the sound card.

The player and the sound card run on slightly different clocks, so the sound is played a hair faster or slower (0.4 % at the
very most, usually far less) to stay in step: the mixer simply makes a few samples more or less for each picture.
"""
import ctypes
import glob
import os
import sys
import time
import wave

import numpy as np
import pygame


class AudioSpec(ctypes.Structure):
    _fields_ = [('freq', ctypes.c_int), ('format', ctypes.c_uint16), ('channels', ctypes.c_uint8), ('silence', ctypes.c_uint8),
                ('samples', ctypes.c_uint16), ('padding', ctypes.c_uint16), ('size', ctypes.c_uint32),
                ('callback', ctypes.c_void_p), ('userdata', ctypes.c_void_p)]


def find_sdl():
    """the SDL2 library that pygame has already loaded"""
    d = os.path.dirname(pygame.__file__)
    places = [d + '/SDL2.dll', d + '/../pygame_ce.libs/libSDL2-2*', d + '/../pygame.libs/libSDL2-2*', d + '/.dylibs/libSDL2-2*']
    for p in places:
        for f in glob.glob(p):
            return ctypes.CDLL(os.path.abspath(f))
    return ctypes.CDLL({'win32': 'SDL2.dll', 'darwin': 'libSDL2-2.0.0.dylib'}.get(sys.platform, 'libSDL2-2.0.so.0'))


class SoundCard:
    """A queue that the sound card empties by itself.

    pygame can also call back into Python whenever the card wants more, but then drawing or waiting for the screen holds the
    sound up, and a good part of it gets lost. Here SDL's own thread does the feeding and never needs Python."""

    def __init__(self, rate, record=None):
        self.id = 0
        self.wav = None
        try:
            s = self.sdl = find_sdl()
            s.SDL_OpenAudioDevice.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.POINTER(AudioSpec), ctypes.c_void_p, ctypes.c_int]
            s.SDL_OpenAudioDevice.restype = ctypes.c_uint32
            s.SDL_QueueAudio.argtypes = [ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
            s.SDL_GetQueuedAudioSize.argtypes = s.SDL_CloseAudioDevice.argtypes = s.SDL_ClearQueuedAudio.argtypes = [ctypes.c_uint32]
            s.SDL_GetQueuedAudioSize.restype = ctypes.c_uint32
            s.SDL_PauseAudioDevice.argtypes = [ctypes.c_uint32, ctypes.c_int]
            s.SDL_GetError.restype = ctypes.c_char_p
            s.SDL_InitSubSystem.argtypes = [ctypes.c_uint32]
            want = AudioSpec(freq=rate, format=0x8010 if sys.byteorder == 'little' else 0x9010, channels=2, samples=512)
            if s.SDL_InitSubSystem(0x10) == 0:
                self.id = s.SDL_OpenAudioDevice(None, 0, ctypes.byref(want), None, 0)
            if not self.id:
                print('No sound:', (s.SDL_GetError() or b'').decode(errors='replace'))
        except (OSError, AttributeError) as e:
            print('No sound:', e)
        if record and self.id:                   # exactly what the sound card is given
            self.wav = wave.open(record, 'wb')
            self.wav.setnchannels(2)
            self.wav.setsampwidth(2)
            self.wav.setframerate(rate)

    def queued(self):
        """samples waiting to be played"""
        return self.sdl.SDL_GetQueuedAudioSize(self.id) // 4

    def put(self, x):
        x = np.ascontiguousarray(x)
        self.sdl.SDL_QueueAudio(self.id, x.ctypes.data, x.nbytes)
        if self.wav:
            self.wav.writeframesraw(x.tobytes())

    def clear(self):
        self.sdl.SDL_ClearQueuedAudio(self.id)

    def play(self, on):
        self.sdl.SDL_PauseAudioDevice(self.id, 0 if on else 1)

    def close(self):
        if self.id:
            self.sdl.SDL_CloseAudioDevice(self.id)
            self.id = 0
        if self.wav:
            self.wav.close()
            self.wav = None


class Buffer:
    """keeps a little sound in hand, and works out how far the player is running ahead of the sound card or behind it"""
    FULL = 9000

    def __init__(self, rate, target=3200, record=None):
        self.card = SoundCard(rate, record)
        self.target = target
        self.playing = False
        self.gaps = self.dropped = 0
        self.level = float(target)               # how much is waiting, averaged over a second or so

    def wake(self):
        """a sleeping sound card can take seconds to start: get it going on silence, so that no music is lost"""
        if not self.card.id:
            return
        self.card.put(np.zeros((self.target, 2), np.int16))
        self.card.play(True)
        self.playing = True
        end = time.perf_counter() + 4
        while self.card.queued() >= self.target and time.perf_counter() < end:
            pygame.event.pump()
            time.sleep(0.01)

    def drift(self):
        """how much more sound to make than usual, as a fraction: 0.4 % at the very most"""
        if self.playing:
            self.level += (self.card.queued() - self.level) / 60
        else:
            self.level = float(self.target)
        return max(-0.004, min(0.004, (self.target - self.level) / self.target * 0.01))

    def add(self, x):
        have = self.card.queued()
        if self.playing and not have:            # ran dry: gather some again before going on
            self.gaps += 1
            self.playing = False
            self.card.play(False)
        if have > self.FULL:                     # the card was slow to wake up: start afresh, or sound would lag the picture
            self.dropped += 1
            self.playing = False
            self.card.play(False)
            self.card.clear()
            have = 0
        self.card.put(x)
        if not self.playing and have + len(x) >= self.target:
            self.playing = True
            self.card.play(True)

    def close(self):
        self.card.close()
