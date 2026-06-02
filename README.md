# AirToWin

Lightweight AirPlay screen-mirroring receiver for Windows 11.  
Mirror your iPhone screen (video **and** audio) to your Surface Pro — no subscriptions, no cloud.

## How it works

```
iPhone (Screen Mirroring) ──AirPlay──► AirToWin (system tray)
                                              │
                                    mDNS advertises device
                                    RTSP handshake + key exchange
                                    H.264 video + AAC audio via RTP
                                              │
                                    Maximizable pygame window
```

Both devices must be on the **same network**.  
The iPhone's **Personal Hotspot** works perfectly: connect your Surface Pro to it, then open Screen Mirroring on your iPhone.

## Prerequisites

- Windows 11
- Python 3.11+ — [python.org](https://python.org)
- Inno Setup — [jrsoftware.org/isinfo.php](https://jrsoftware.org/isinfo.php) *(only needed to build the installer)*

## One-time setup: AirPlay RSA key

AirPlay encrypts the video stream. You need to supply the decryption key once.

1. Open the [RPiPlay project on GitHub](https://github.com/FD-/RPiPlay)
2. Navigate to `src/lib/rsa_keys.cpp`
3. Copy the PEM-encoded private key block (starts with `-----BEGIN RSA PRIVATE KEY-----`)
4. Save it as **`airplay_private.pem`** in this folder (same folder as this README)

> This file is listed in `.gitignore` and will never be committed.

## Run from source

```bat
pip install -r requirements.txt
python src/airtowin/main.py
```

AirToWin appears in your system tray. On your iPhone:  
**Control Center → Screen Mirroring → AirToWin**

**Window keyboard shortcuts:**

| Key | Action |
|-----|--------|
| `F` | Toggle fullscreen |
| `Esc` | Minimize to tray |

## Build the installer

```bat
build.bat
```

Then open `installer.iss` in Inno Setup and click **Compile**.  
Output: `dist\AirToWin-Setup.exe` — one installer, Python not required on the target machine.

Place `airplay_private.pem` in this folder before building so the installer bundles it automatically.

## Architecture

| Module | Responsibility |
|--------|---------------|
| `supervisor.py` | Wires all components together, owns startup |
| `mdns.py` | Bonjour/mDNS — makes the device visible to iPhone |
| `rtsp_server.py` | RTSP handshake, key exchange, stream negotiation |
| `crypto.py` | RSA key load, AES-128-CBC video decryption |
| `rtp_receiver.py` | UDP socket — receives raw RTP packets |
| `decoder.py` | H.264 video decode (pyav/FFmpeg) + AAC audio (sounddevice) |
| `window.py` | pygame display window, fullscreen, tray commands |
| `tray.py` | System tray icon (pystray) |

## License

MIT. The AirPlay RSA key (sourced from RPiPlay) is GPL-3.0 licensed — do not distribute compiled binaries commercially without complying with the GPL.
