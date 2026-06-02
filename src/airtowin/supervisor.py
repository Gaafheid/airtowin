import queue
import threading
import logging

from airtowin.mdns import MDNSAdvertiser
from airtowin.rtsp_server import RTSPServer
from airtowin.window import VideoWindow
from airtowin.tray import TrayIcon

logger = logging.getLogger(__name__)

RTSP_PORT = 7100


class Supervisor:
    def __init__(self):
        self.command_queue: queue.Queue = queue.Queue()
        self.frame_queue: queue.Queue = queue.Queue(maxsize=8)

        self.mdns = MDNSAdvertiser(name="AirToWin", port=RTSP_PORT)
        self.rtsp = RTSPServer(port=RTSP_PORT, frame_queue=self.frame_queue)
        self.tray = TrayIcon(command_queue=self.command_queue)
        self.window = VideoWindow(
            frame_queue=self.frame_queue,
            command_queue=self.command_queue,
        )

    def start(self):
        for target in (self.mdns.run, self.rtsp.run, self.tray.run):
            threading.Thread(target=target, daemon=True).start()
        logger.info("AirToWin ready — waiting for iPhone connection")
        self.window.run()  # blocks; owns the pygame main loop
