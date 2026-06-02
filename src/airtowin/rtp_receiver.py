import socket
import threading
import logging
from airtowin.decoder import VideoDecoder, AudioDecoder

logger = logging.getLogger(__name__)


class RTPReceiver:
    def __init__(self, port: int, crypto, frame_queue, stream_type: str):
        self.port = port
        self.crypto = crypto
        self.stream_type = stream_type
        self._running = False
        self._thread: threading.Thread | None = None
        self._decoder = (
            VideoDecoder(frame_queue) if stream_type == "video" else AudioDecoder()
        )

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info("RTP %s receiver on port %d", self.stream_type, self.port)

    def stop(self):
        self._running = False

    def _loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(1.0)
        sock.bind(("0.0.0.0", self.port))
        try:
            while self._running:
                try:
                    data, _ = sock.recvfrom(65535)
                    self._process(data)
                except socket.timeout:
                    continue
        finally:
            sock.close()

    def _process(self, data: bytes):
        if len(data) < 12:
            return
        payload = data[12:]  # skip 12-byte RTP header
        if self.stream_type == "video":
            payload = self.crypto.decrypt_video(payload)
        self._decoder.feed(payload)
