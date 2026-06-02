import os
import logging
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

logger = logging.getLogger(__name__)

# Place airplay_private.pem in the project root.
# Source: RPiPlay — https://github.com/FD-/RPiPlay — src/lib/rsa_keys.cpp
_KEY_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "airplay_private.pem")


class AirPlayCrypto:
    def __init__(self):
        self._rsa = self._load_rsa()
        self.aes_key: bytes | None = None
        self.aes_iv: bytes | None = None

    def _load_rsa(self):
        path = os.path.abspath(_KEY_PATH)
        if not os.path.exists(path):
            logger.error(
                "airplay_private.pem not found at %s\n"
                "Copy the PEM key from RPiPlay (src/lib/rsa_keys.cpp) and save it there.",
                path,
            )
            return None
        with open(path, "rb") as f:
            return serialization.load_pem_private_key(
                f.read(), password=None, backend=default_backend()
            )

    def setup_from_announce(self, plist: dict):
        if not self._rsa:
            raise RuntimeError("RSA key not loaded — see README")

        encrypted_key = plist.get("eA") or plist.get("encryptedAESKey")
        if encrypted_key:
            self.aes_key = self._rsa.decrypt(
                bytes(encrypted_key),
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA1()),
                    algorithm=hashes.SHA1(),
                    label=None,
                ),
            )

        iv = plist.get("aesIV")
        if iv:
            self.aes_iv = bytes(iv)[:16]

        logger.info("Crypto: AES key established")

    def decrypt_video(self, data: bytes) -> bytes:
        """AirPlay encrypts only whole 16-byte blocks at the start of each NAL unit."""
        if not self.aes_key or not self.aes_iv or len(data) < 16:
            return data
        n_blocks = (len(data) // 16) * 16
        cipher = Cipher(
            algorithms.AES(self.aes_key),
            modes.CBC(self.aes_iv),
            backend=default_backend(),
        )
        dec = cipher.decryptor()
        return dec.update(data[:n_blocks]) + data[n_blocks:]

    @property
    def ready(self) -> bool:
        return self.aes_key is not None
