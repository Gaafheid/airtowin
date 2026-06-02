import socket
import time
import uuid
import logging
from zeroconf import ServiceInfo, Zeroconf

logger = logging.getLogger(__name__)


class MDNSAdvertiser:
    def __init__(self, name: str, port: int):
        self.name = name
        self.port = port

    def _local_ip(self) -> str:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        finally:
            s.close()

    def run(self):
        ip = self._local_ip()
        mac = uuid.getnode()
        device_id = ":".join(f"{(mac >> (i * 8)) & 0xFF:02x}" for i in reversed(range(6)))

        properties = {
            b"deviceid": device_id.encode(),
            b"features": b"0x5A7FFFF7,0x1E",
            b"model": b"AppleTV3,2",
            b"pi": b"b08f5a79-db29-4384-b456-a4784d9e6055",
            b"vv": b"2",
            b"flags": b"0x4",
        }

        info = ServiceInfo(
            "_airplay._tcp.local.",
            f"{self.name}._airplay._tcp.local.",
            addresses=[socket.inet_aton(ip)],
            port=self.port,
            properties=properties,
        )

        zc = Zeroconf()
        zc.register_service(info)
        logger.info("mDNS: advertising '%s' on %s:%d", self.name, ip, self.port)
        try:
            while True:
                time.sleep(1)
        finally:
            zc.unregister_service(info)
            zc.close()
