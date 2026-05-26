"""
launch.py — Entry point for the packaged desktop app.

When run as a PyInstaller .exe:
  - Adds the bundled ffmpeg/ffprobe binaries to PATH
  - Opens http://localhost:5000 in the default browser
  - Starts the Flask server (blocking)

When run directly as `python launch.py` it behaves identically to `python app.py`,
just with the auto-open browser bonus.
"""

import os
import sys
import threading
import time
import webbrowser
from pathlib import Path


def _setup_frozen_env():
    """When frozen, wire up bundled ffmpeg and correct base paths."""
    # _MEIPASS is the temp folder PyInstaller extracts bundled data into
    bundle_dir = Path(sys._MEIPASS)
    ffmpeg_bin = bundle_dir / "ffmpeg_bin"
    if ffmpeg_bin.exists():
        os.environ["PATH"] = str(ffmpeg_bin) + os.pathsep + os.environ.get("PATH", "")

    # Tell app.py where to root uploads/outputs (next to the .exe, not in temp)
    os.environ["LYRICSVID_BASE"] = str(Path(sys.executable).parent)


if getattr(sys, "frozen", False):
    _setup_frozen_env()


def _open_browser():
    time.sleep(1.8)  # give Flask a moment to start
    webbrowser.open("http://localhost:5000")


if __name__ == "__main__":
    threading.Thread(target=_open_browser, daemon=True).start()

    # Import app after env is configured so path constants resolve correctly
    from app import app
    print("Starting Lyrics Video Generator at http://localhost:5000")
    print("Press Ctrl+C to quit.\n")
    app.run(host="127.0.0.1", port=5000, debug=False)
