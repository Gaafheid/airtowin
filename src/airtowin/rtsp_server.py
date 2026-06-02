import asyncio
import plistlib
import logging
from airtowin.crypto import AirPlayCrypto
from airtowin.rtp_receiver import RTPReceiver

logger = logging.getLogger(__name__)

VIDEO_RTP_PORT = 7200
AUDIO_RTP_PORT = 7201


class RTSPSession:
    def __init__(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        frame_queue,
    ):
        self.reader = reader
        self.writer = writer
        self.frame_queue = frame_queue
        self.crypto = AirPlayCrypto()
        self._video_recv: RTPReceiver | None = None
        self._audio_recv: RTPReceiver | None = None

    async def handle(self):
        peer = self.writer.get_extra_info("peername")
        logger.info("iPhone connected from %s", peer)
        try:
            while True:
                req = await self._read_request()
                if req is None:
                    break
                await self._dispatch(req)
        except (asyncio.IncompleteReadError, ConnectionResetError):
            pass
        finally:
            if self._video_recv:
                self._video_recv.stop()
            if self._audio_recv:
                self._audio_recv.stop()
            logger.info("iPhone disconnected")

    async def _read_request(self):
        lines = []
        while True:
            raw = await self.reader.readline()
            if not raw:
                return None
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            if line == "":
                break
            lines.append(line)
        if not lines:
            return None
        parts = lines[0].split(" ", 2)
        method = parts[0]
        uri = parts[1] if len(parts) > 1 else "*"
        headers = {}
        for l in lines[1:]:
            if ": " in l:
                k, v = l.split(": ", 1)
                headers[k.lower()] = v
        body = b""
        if "content-length" in headers:
            body = await self.reader.readexactly(int(headers["content-length"]))
        return {"method": method, "uri": uri, "headers": headers, "body": body}

    async def _dispatch(self, req):
        m = req["method"]
        seq = req["headers"].get("cseq", "0")
        if m == "OPTIONS":
            await self._send(seq, 200, "OK", {
                "Public": (
                    "ANNOUNCE, SETUP, RECORD, PAUSE, FLUSH, "
                    "TEARDOWN, OPTIONS, GET_PARAMETER, SET_PARAMETER"
                )
            })
        elif m == "ANNOUNCE":
            await self._on_announce(req, seq)
        elif m == "SETUP":
            await self._on_setup(req, seq)
        elif m == "RECORD":
            await self._send(seq, 200, "OK", {"Audio-Latency": "0"})
        elif m == "TEARDOWN":
            await self._send(seq, 200, "OK", {})
        elif m in ("FLUSH", "SET_PARAMETER"):
            await self._send(seq, 200, "OK", {})
        elif m == "GET_PARAMETER":
            await self._send(seq, 200, "OK", {}, b"volume: 1.0\r\n")
        else:
            await self._send(seq, 501, "Not Implemented", {})

    async def _on_announce(self, req, seq):
        ct = req["headers"].get("content-type", "")
        if "apple-binary-plist" in ct and req["body"]:
            try:
                plist = plistlib.loads(req["body"])
                self.crypto.setup_from_announce(plist)
            except Exception as e:
                logger.error("ANNOUNCE plist parse failed: %s", e)
                await self._send(seq, 400, "Bad Request", {})
                return
        await self._send(seq, 200, "OK", {})

    async def _on_setup(self, req, seq):
        uri = req["uri"].lower()
        if "video" in uri:
            self._video_recv = RTPReceiver(
                port=VIDEO_RTP_PORT,
                crypto=self.crypto,
                frame_queue=self.frame_queue,
                stream_type="video",
            )
            self._video_recv.start()
            await self._send(seq, 200, "OK", {
                "Transport": f"RTP/AVP/UDP;unicast;mode=record;server_port={VIDEO_RTP_PORT}",
                "Session": "1",
            })
        else:
            self._audio_recv = RTPReceiver(
                port=AUDIO_RTP_PORT,
                crypto=self.crypto,
                frame_queue=self.frame_queue,
                stream_type="audio",
            )
            self._audio_recv.start()
            await self._send(seq, 200, "OK", {
                "Transport": f"RTP/AVP/UDP;unicast;mode=record;server_port={AUDIO_RTP_PORT}",
                "Session": "1",
            })

    async def _send(self, seq, code, status, headers, body=b""):
        resp = f"RTSP/1.0 {code} {status}\r\nCSeq: {seq}\r\n"
        for k, v in headers.items():
            resp += f"{k}: {v}\r\n"
        if body:
            resp += f"Content-Length: {len(body)}\r\n"
        resp += "\r\n"
        self.writer.write(resp.encode() + body)
        await self.writer.drain()


class RTSPServer:
    def __init__(self, port: int, frame_queue):
        self.port = port
        self.frame_queue = frame_queue

    def run(self):
        asyncio.run(self._serve())

    async def _serve(self):
        srv = await asyncio.start_server(self._on_client, "0.0.0.0", self.port)
        logger.info("RTSP server listening on :%d", self.port)
        async with srv:
            await srv.serve_forever()

    async def _on_client(self, reader, writer):
        session = RTSPSession(reader, writer, self.frame_queue)
        await session.handle()
        writer.close()
