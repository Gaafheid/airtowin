import queue
import logging
import numpy as np

logger = logging.getLogger(__name__)


class VideoDecoder:
    """Decodes H.264 NAL units and puts numpy RGB frames on frame_queue."""

    def __init__(self, frame_queue: queue.Queue):
        self.frame_queue = frame_queue
        self._buf = b""
        self._codec = None
        self._init_codec()

    def _init_codec(self):
        try:
            import av
            self._codec = av.CodecContext.create("h264", "r")
        except Exception as e:
            logger.error("Failed to init H.264 decoder: %s", e)

    def feed(self, data: bytes):
        if not self._codec or not data:
            return
        self._buf += data
        self._try_decode()

    def _try_decode(self):
        import av
        try:
            pkt = av.Packet(self._buf)
            for frame in self._codec.decode(pkt):
                rgb = frame.to_ndarray(format="rgb24")
                self._push(rgb)
            self._buf = b""
        except Exception:
            pass

    def _push(self, frame: np.ndarray):
        try:
            self.frame_queue.put_nowait(("video", frame))
        except queue.Full:
            try:
                self.frame_queue.get_nowait()
                self.frame_queue.put_nowait(("video", frame))
            except queue.Empty:
                pass


class AudioDecoder:
    """Decodes AAC audio and plays it via sounddevice."""

    def __init__(self):
        self._codec = None
        self._out = None
        self._init()

    def _init(self):
        try:
            import av
            import sounddevice as sd
            self._codec = av.CodecContext.create("aac", "r")
            self._out = sd.OutputStream(samplerate=44100, channels=2, dtype="float32")
            self._out.start()
        except Exception as e:
            logger.error("Audio init failed: %s", e)

    def feed(self, data: bytes):
        if not self._codec or not data:
            return
        try:
            import av
            pkt = av.Packet(data)
            for frame in self._codec.decode(pkt):
                samples = frame.to_ndarray(format="fltp")
                left = samples[0]
                right = samples[1] if samples.shape[0] > 1 else samples[0]
                stereo = np.stack([left, right], axis=-1).astype("float32")
                self._out.write(stereo)
        except Exception:
            pass
