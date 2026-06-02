import queue
import logging
import pygame

logger = logging.getLogger(__name__)

DEFAULT_W = 390
DEFAULT_H = 844
TITLE = "AirToWin"
BG = (10, 10, 10)
BLUE = (0, 122, 255)
GRAY = (180, 180, 180)
DIM = (100, 100, 100)


class VideoWindow:
    def __init__(self, frame_queue: queue.Queue, command_queue: queue.Queue):
        self.frame_queue = frame_queue
        self.command_queue = command_queue
        self._w = DEFAULT_W
        self._h = DEFAULT_H
        self._running = False
        self._fullscreen = False
        self._screen: pygame.Surface | None = None

    def run(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self._screen = pygame.display.set_mode((self._w, self._h), pygame.RESIZABLE)
        self._running = True
        clock = pygame.time.Clock()
        self._draw_idle()

        while self._running:
            self._handle_events()
            self._handle_commands()
            self._render()
            clock.tick(60)

        pygame.quit()

    def _draw_idle(self):
        self._screen.fill(BG)
        try:
            font_big = pygame.font.SysFont("segoeui", 28, bold=True)
            font = pygame.font.SysFont("segoeui", 17)
        except Exception:
            font_big = pygame.font.Font(None, 32)
            font = pygame.font.Font(None, 22)

        lines = [
            ("AirToWin", font_big, BLUE),
            ("", font, GRAY),
            ("On your iPhone:", font, GRAY),
            ("Control Center  →  Screen Mirroring", font, GRAY),
            ('→  Select  "AirToWin"', font, (255, 255, 255)),
            ("", font, GRAY),
            ("Tip: connect Surface Pro to iPhone Hotspot", font, DIM),
            ("for a stable wireless connection", font, DIM),
            ("", font, DIM),
            ("F = fullscreen   Esc = minimize to tray", font, DIM),
        ]
        y = self._h // 2 - len(lines) * 18
        for text, f, color in lines:
            surf = f.render(text, True, color)
            rect = surf.get_rect(centerx=self._w // 2, y=y)
            self._screen.blit(surf, rect)
            y += 34
        pygame.display.flip()

    def _handle_events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self._running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    pygame.display.iconify()
                elif ev.key == pygame.K_f:
                    self._toggle_fullscreen()
            elif ev.type == pygame.VIDEORESIZE:
                self._w, self._h = ev.w, ev.h

    def _handle_commands(self):
        try:
            while True:
                cmd = self.command_queue.get_nowait()
                if cmd[0] == "show":
                    flags = pygame.FULLSCREEN if self._fullscreen else pygame.RESIZABLE
                    self._screen = pygame.display.set_mode((self._w, self._h), flags)
                elif cmd[0] == "quit":
                    self._running = False
        except queue.Empty:
            pass

    def _toggle_fullscreen(self):
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self._screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self._screen = pygame.display.set_mode((self._w, self._h), pygame.RESIZABLE)

    def _render(self):
        try:
            kind, data = self.frame_queue.get_nowait()
            if kind == "video":
                # pygame expects (width, height, channels); numpy gives (height, width, channels)
                surf = pygame.surfarray.make_surface(data.transpose(1, 0, 2))
                scaled = pygame.transform.smoothscale(surf, self._screen.get_size())
                self._screen.blit(scaled, (0, 0))
                pygame.display.flip()
        except queue.Empty:
            pass
