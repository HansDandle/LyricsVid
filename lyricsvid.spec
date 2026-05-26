# lyricsvid.spec — PyInstaller build spec for Lyrics Video Generator
#
# Before running, place ffmpeg.exe and ffprobe.exe in a folder called
# "ffmpeg_bin" inside this project directory. The build script does this
# automatically if it finds ffmpeg on your PATH.
#
# Build with:   pyinstaller lyricsvid.spec
# Or use:       build_exe.bat

import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

project_dir = Path(SPECPATH)

# ---------------------------------------------------------------------------
# Data files to bundle
# ---------------------------------------------------------------------------
datas = []

# Flask templates
datas += [(str(project_dir / "templates"), "templates")]

# Whisper assets (mel filterbank, multilingual vocab, etc.)
datas += collect_data_files("whisper")

# ffmpeg binaries — expected in ./ffmpeg_bin/
ffmpeg_bin_dir = project_dir / "ffmpeg_bin"
if ffmpeg_bin_dir.exists():
    datas += [(str(ffmpeg_bin_dir), "ffmpeg_bin")]

# ---------------------------------------------------------------------------
# Hidden imports whisper / torch need
# ---------------------------------------------------------------------------
hiddenimports = [
    "whisper",
    "torch",
    "tqdm",
    "numba",
    "scipy",
    "tiktoken",
    "tiktoken_ext",
    "tiktoken_ext.openai_public",
]

# ---------------------------------------------------------------------------
# Build steps
# ---------------------------------------------------------------------------
a = Analysis(
    [str(project_dir / "launch.py")],
    pathex=[str(project_dir)],
    binaries=collect_dynamic_libs("torch"),
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "tkinter", "PyQt5", "wx"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LyricsVideoGenerator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,   # keep console so progress messages are visible
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="LyricsVideoGenerator",
)
