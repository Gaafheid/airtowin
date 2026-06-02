import queue
import pystray
from PIL import Image, ImageDraw
import logging

logger = logging.getLogger(__name__)


class TrayIcon:
    def __init__(self, command_queue: queue.Queue):
        self.command_queue = command_queue
        self._icon: pystray.Icon | None = None

    def _make_image(self) -> Image.Image:
        img = Image.new("RGB", (64, 64), (0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse([4, 4, 60, 60], fill=(0, 122, 255))
        d.rounded_rectangle([20, 12, 44, 52], radius=4, outline="white", width=3)
        d.ellipse([29, 44, 35, 50], fill="white")
        return img

    def run(self):
        menu = pystray.Menu(
            pystray.MenuItem("AirToWin", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Show window", self._on_show),
            pystray.MenuItem("Quit", self._on_quit),
        )
        self._icon = pystray.Icon(
            name="AirToWin",
            icon=self._make_image(),
            title="AirToWin — waiting",
            menu=menu,
        )
        self._icon.run()

    def set_status(self, text: str):
        if self._icon:
            self._icon.title = f"AirToWin — {text}"

    def _on_show(self, icon, item):
        self.command_queue.put(("show",))

    def _on_quit(self, icon, item):
        self.command_queue.put(("quit",))
        icon.stop()
