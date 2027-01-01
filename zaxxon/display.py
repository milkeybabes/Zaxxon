"""The window. The game paints a small picture; the graphics card enlarges it to the window or the whole screen.

(pygame's own SCALED mode can crash when it switches to full screen on Windows, and it leaves borders.)
"""
from io import BytesIO
from zipfile import ZipFile, BadZipFile
import os
import sys
from pathlib import Path

os.environ.setdefault('SDL_WINDOWS_DPI_AWARENESS', 'permonitorv2')      # real pixels on scaled Windows desktops
if sys.platform == 'win32':
    os.environ.setdefault('SDL_RENDER_DRIVER', 'direct3d11')               # keeps its textures when the window changes size
import pygame
from pygame._sdl2.video import Renderer, Texture, Window


class Display:
    def __init__(self, title, size, full=False, vsync=False, smooth=False):
        self.w, self.h = size
        self.smooth = smooth
        self.vsync = vsync
        dw, dh = pygame.display.get_desktop_sizes()[0]
        n = max(1, int(min(dw * 0.85 / self.w, dh * 0.85 / self.h)))
        self.window = Window(title, (self.w * n, self.h * n), resizable=True)
        self.surface = pygame.Surface(size, 0, 32)                      # what the game paints on: 0x00RRGGBB
        self.art = 0
        self.images = {}
        self.textures = {}
        self.portrait = self.window.size
        self.full = False
        self.make_renderer()
        if full:
            self.toggle()

    def make_renderer(self):
        self.textures.clear()
        self.big = self.small = self.renderer = None                    # let go of the old one first
        self.renderer = Renderer(self.window, vsync=self.vsync, target_texture=True)
        self.renderer.draw_color = (0, 0, 0, 255)
        self.small = Texture(self.renderer, (self.w, self.h), streaming=True, scale_quality=1 if self.smooth else 0)

    def toggle(self):
        self.full = not self.full
        if self.full:
            self.window.set_fullscreen(True)                            # borderless, at the desktop's own resolution
        else:
            self.window.set_windowed()
        pygame.mouse.set_visible(not self.full)

    def bezel(self, choice):
        if choice and choice not in self.images:
            folder = Path(__file__).resolve().parents[1] / 'artwork'
            name = 'bezel.png' if choice == 1 else 'Bezel - Divemaster.png'
            try:
                if (folder / name).is_file():
                    image = pygame.image.load(str(folder / name))
                else:
                    with ZipFile(folder / 'zaxxon.zip') as archive:
                        member = next(n for n in archive.namelist() if Path(n).name.lower() == name.lower())
                        image = pygame.image.load(BytesIO(archive.read(member)), name)
                self.images[choice] = image
            except (OSError, BadZipFile, StopIteration, RuntimeError, pygame.error) as exc:
                print(f'Cannot load {name} from {folder} or its zaxxon.zip. {exc}')
                return
        old = self.art
        self.art = 0 if choice == old else choice
        if not self.full and bool(old) != bool(self.art):
            if self.art:
                self.portrait = self.window.size
                w,h = pygame.display.get_desktop_sizes()[0]
                scale = min(w/1920, h/1080)*0.85
                self.window.size = round(1920*scale),round(1080*scale)
            else:
                self.window.size = self.portrait
            w,h = pygame.display.get_desktop_sizes()[0]
            self.window.position = ((w-self.window.size[0])//2,(h-self.window.size[1])//2)

    def layout(self):
        W,H = self.window.size
        s = min(W/1920,H/1080)
        frame = pygame.Rect(0,0,round(1920*s),round(1080*s))
        frame.center = W//2,H//2
        x,y,w,h = (558,14,804,1050) if self.art==1 else (555,88,810,904)
        return frame, pygame.Rect(frame.x+round(x*s),frame.y+round(y*s),round(w*s),round(h*s))

    def artwork(self):
        # Filter the instruction cards once per window size, independently of the pixel art.
        size = self.layout()[0].size
        if self.art not in self.textures or self.textures[self.art][0] != size:
            image = self.images[self.art]
            texture = Texture.from_surface(self.renderer,pygame.transform.smoothscale(image,size))
            texture.blend_mode = pygame.BLENDMODE_BLEND
            self.textures[self.art] = size,texture
        return self.textures[self.art][1]

    def area(self):
        """where the picture goes: as large as fits without distorting it"""
        if self.art:
            return self.layout()[1]
        W, H = self.window.size
        s = min(W / self.w, H / self.h)
        w, h = round(self.w * s), round(self.h * s)
        return pygame.Rect((W - w) // 2, (H - h) // 2, w, h)

    def flip(self):
        try:
            self.draw()
        except pygame.error:                                            # the graphics driver was reset: start afresh
            self.make_renderer()
            self.draw()

    def draw(self):
        r, a = self.renderer, self.area()
        self.small.update(self.surface)
        source = self.small
        if not self.smooth and (a.w % self.w or a.h % self.h):
            # not a whole multiple: enlarge past the target with hard pixels, then shrink softly, so all pixels look equal
            n = min(-(-a.h // self.h), 8)
            if not self.big or self.big.width != self.w * n:
                self.big = Texture(r, (self.w * n, self.h * n), target=True, scale_quality=1)
            r.target = self.big
            self.small.draw(dstrect=(0, 0, self.w * n, self.h * n))
            r.target = None
            source = self.big
        r.clear()
        source.draw(dstrect=a)
        if self.art:
            self.artwork().draw(dstrect=self.layout()[0])
        r.present()

    def mouse(self):
        """pointer position inside the picture, 0..1 each way (outside it can be beyond)"""
        a = self.area()
        x, y = pygame.mouse.get_pos()
        return (x - a.x) / max(1, a.w), (y - a.y) / max(1, a.h)
