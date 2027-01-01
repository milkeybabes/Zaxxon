"""Window, keyboard / controllers, sound output and 60 Hz pacing."""
import argparse
import gc
import os
import sys
import time
import traceback
from pathlib import Path

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame

from . import config
from .display import Display
from .speaker import Buffer
from .video import W, H
from .roms import RomError
from . import assets

ROOT = Path(__file__).resolve().parent.parent


class Controls:
    """turns keys and controllers into what is held on the control panel"""
    def __init__(self, cfg, game):
        self.game = game
        self.keys = {}                               # key -> names
        self.taps = set()                            # keys pressed since the last frame, even if already let go
        self.before = set()
        self.hold = {}                               # presses to be kept up for some frames yet
        self.pads = []
        self.pause = []
        for name, keys in cfg.items():
            for k in keys if isinstance(keys, list) else [keys]:
                try:
                    code = pygame.key.key_code(k)
                except ValueError:
                    print(f'config.json: unknown key "{k}" for {name}')
                    continue
                if name == 'pause':
                    self.pause.append(code)
                else:
                    self.keys.setdefault(code, []).append(name)
        try:
            from pygame._sdl2 import controller
            controller.init()
            self.ctl = controller
            self.find_pads()
        except Exception:
            self.ctl = None

    def find_pads(self):
        self.pads = []
        if self.ctl:
            self.pads = [self.ctl.Controller(n) for n in range(self.ctl.get_count()) if self.ctl.is_controller(n)]

    def read_pad(self, p, on):
        P = pygame
        for b, n in ((P.CONTROLLER_BUTTON_A, 'fire'), (P.CONTROLLER_BUTTON_X, 'fire'), (P.CONTROLLER_BUTTON_RIGHTSHOULDER, 'fire'),
                     (P.CONTROLLER_BUTTON_B, 'fire'), (P.CONTROLLER_BUTTON_Y, 'fire'), (P.CONTROLLER_BUTTON_LEFTSHOULDER, 'fire'),
                     (P.CONTROLLER_BUTTON_START, 'start1'), (P.CONTROLLER_BUTTON_BACK, 'coin'),
                     (P.CONTROLLER_BUTTON_DPAD_LEFT, 'left'), (P.CONTROLLER_BUTTON_DPAD_RIGHT, 'right'),
                     (P.CONTROLLER_BUTTON_DPAD_UP, 'up'), (P.CONTROLLER_BUTTON_DPAD_DOWN, 'down')):
            if p.get_button(b):
                on.add(n)
        x, y = p.get_axis(P.CONTROLLER_AXIS_LEFTX) / 32767, p.get_axis(P.CONTROLLER_AXIS_LEFTY) / 32767
        for v, neg, pos in ((x, 'left', 'right'), (y, 'up', 'down')):
            if abs(v) > .45:
                on.add(neg if v < 0 else pos)

    def poll(self):
        held = pygame.key.get_pressed()
        on = {n for code, names in self.keys.items() if held[code] or code in self.taps for n in names}
        self.taps.clear()
        for p in self.pads:
            if p.attached():
                self.read_pad(p, on)
        for n in on - self.before:                   # a quick tap must last long enough for the program to see it
            self.hold[n] = 1 if n == 'coin' else 3
        self.before = set(on)
        on |= set(self.hold)
        self.hold = {n: k - 1 for n, k in self.hold.items() if k > 1}
        for a, b in (('left', 'right'), ('up', 'down')):     # a joystick can't be pushed both ways at once
            if a in on and b in on:
                on -= {a, b}
        self.game.controls(on)


def message(display, lines):
    screen = display.surface
    screen.fill((0, 0, 0))
    f = pygame.font.Font(None, 17)
    for n, l in enumerate(lines):
        t = f.render(l, True, (255, 255, 255))
        screen.blit(t, t.get_rect(center=(W // 2, H // 2 - 10 * len(lines) + 20 * n + 10)))
    display.flip()
    pygame.event.pump()


def main(argv=None):
    ap = argparse.ArgumentParser(prog='play.py', description='Zaxxon in Python. You need your own ROM set (MAME calls it "zaxxon").')
    ap.add_argument('roms', nargs='?', help='ROM zip or folder (default: a zip in the roms folder or next to play.py)')
    ap.add_argument('--fullscreen', action='store_true')
    ap.add_argument('--no-sound', action='store_true')
    ap.add_argument('--invincible', action='store_true', help='nothing can hurt you and the fuel lasts for ever')
    ap.add_argument('--fps', action='store_true', help='show frame rate and load')
    ap.add_argument('--record', metavar='FILE.wav', help='also save everything sent to the sound card')
    ap.add_argument('--frames', type=int, help=argparse.SUPPRESS)
    ap.add_argument('--replay', choices=['full','alt'], help='Replay the six-hit kill or missile-only clear')
    ap.add_argument('--from-frame', type=int, default=4, help='Start replay at this reference frame')
    a = ap.parse_args(argv)
    cfg = config.load(ROOT)
    cfg['game']['invincible'] |= a.invincible
    replay = None
    if a.replay:
        from .replay import Replay
        replay = Replay(ROOT / 'tests' / 'round', a.replay)
        cfg['game'] = config.DEFAULTS['game'].copy()
    full = a.fullscreen or bool(cfg['video']['fullscreen'])
    pygame.display.init()
    pygame.font.init()
    pygame.key.stop_text_input()                     # keep input methods (Chinese, Japanese...) out of the way of Shift and Ctrl
    pygame.joystick.init()
    try:
        hz = pygame.display.get_desktop_refresh_rates()[0]
    except Exception:
        hz = 0
    vsync = 59 <= hz <= 61

    screen = Display('Zaxxon (Python)', (W, H), full, vsync, bool(cfg['video']['smooth']))
    message(screen, ['Loading...'])
    from .cabinet import Game
    samples = assets.samples(ROOT)
    if not samples:
        print(f'No sounds: put the zip with the recordings (03.wav, 08.wav ...) into {ROOT / "samples"}')
    try:
        game = Game(assets.prepare(ROOT, a.roms), cfg, None if replay else ROOT / 'scores.dat', samples,
                    initial_spins=replay.idle[4] if replay else 0)
        if replay:
            while replay.frame < a.from_frame - 1 and not replay.done():
                replay.advance(game)
                if samples:
                    game.hear()
    except (RomError, OSError) as e:
        pygame.quit()
        print(f'\n{e}\n\nPut your Zaxxon zip in {ROOT / "roms"}, or run: python play.py path/to/zaxxon.zip')
        return 1

    def paint():
        px = pygame.surfarray.pixels2d(screen.surface)
        px[:] = game.video.draw()
        del px
    paint()
    controls = Controls(cfg['controls'], game)
    spk = Buffer(int(cfg['sound']['rate']), record=a.record) if cfg['sound']['enabled'] and not a.no_sound else None
    step, clock = 1 / 60, time.perf_counter
    paused, running, busy, shown, skipped, n, text = False, True, 0.0, 0, 0, 0, ''
    small = pygame.font.Font(None, 16)
    gc.collect()
    gc.freeze()
    gc.disable()                                     # no garbage-collection pauses while playing
    if spk:
        spk.wake()
    stat = due = clock()
    code = 0
    try:
        while running and n != a.frames:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN:
                    if not e.mod & pygame.KMOD_ALT:
                        controls.taps.add(e.key)
                    if e.key == pygame.K_ESCAPE:
                        running = False
                    elif e.key in (pygame.K_F9, pygame.K_F10):
                        screen.bezel(1 if e.key == pygame.K_F9 else 2)
                        due = clock()
                    elif e.key == pygame.K_F11 or e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT:
                        screen.toggle()
                        due = clock()
                    elif e.key in controls.pause:
                        paused = not paused
                elif e.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                    controls.find_pads()
            t = clock()
            if not paused:
                if replay:
                    if replay.done():
                        break
                    replay.advance(game)
                else:
                    controls.poll()
                    game.tick()
                n += 1
                if spk:
                    if spk.card.id:
                        spk.add(game.hear(spk.drift()))
                if n % 600 == 0:
                    game.save()
            if t - due < step or vsync or skipped >= 3:          # too slow? drop pictures, not game speed
                paint()
                if a.fps and text:
                    screen.surface.blit(small.render(text, True, (255, 255, 0), (0, 0, 0)), (2, H - 12))
                busy += clock() - t
                screen.flip()
                shown += 1
                skipped = 0
            else:
                skipped += 1
                busy += clock() - t
            due += step
            now = clock()
            if now - due > 0.1:
                due = now                            # after a hiccup, carry on rather than fast-forward
            elif vsync and now > due:
                due = now                            # the display sets the pace
            early = 0.004 if vsync else 0
            wait = due - clock() - early
            if wait > 0.002:
                time.sleep(wait - 0.0015)
            while clock() < due - early:
                pass
            if now - stat >= 1:
                text = f'{shown} fps  {busy / (now - stat) * 100:.0f}% busy' + (f'  {spk.gaps + spk.dropped} audio gaps' if spk else '')
                stat, shown, busy = now, 0, 0.0
                gc.collect(0)
    except KeyboardInterrupt:
        pass
    except Exception:
        traceback.print_exc()
        code = 1
    game.save()
    if a.fps:
        print(text)
    if spk:
        spk.close()
    screen.window.hide()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)                                   # skips pygame's own clean-up, which can hang
