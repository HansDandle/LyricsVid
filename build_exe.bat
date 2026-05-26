@echo off
setlocal enabledelayedexpansion
title Lyrics Video Generator — Build

echo ============================================================
echo  Lyrics Video Generator — EXE Builder
echo ============================================================
echo.

:: ── 1. Check Python ────────────────────────────────────────────
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found on PATH. Install Python 3.10+ and try again.
    pause & exit /b 1
)

:: ── 2. Install / verify Python deps ───────────────────────────
echo [1/4] Installing Python dependencies...
pip install openai-whisper flask ffmpeg-python pyinstaller --quiet
if errorlevel 1 (
    echo [ERROR] pip install failed.
    pause & exit /b 1
)
echo       Done.

:: ── 3. Locate ffmpeg and copy to ffmpeg_bin\ ──────────────────
echo.
echo [2/4] Locating ffmpeg...

if not exist ffmpeg_bin mkdir ffmpeg_bin

:: Check if already present in ffmpeg_bin
if exist "ffmpeg_bin\ffmpeg.exe" if exist "ffmpeg_bin\ffprobe.exe" (
    echo       Found ffmpeg_bin\ffmpeg.exe and ffprobe.exe — using them.
    goto ffmpeg_ready
)

:: Try to find ffmpeg on PATH
for /f "delims=" %%i in ('where ffmpeg 2^>nul') do set FFMPEG_PATH=%%i
for /f "delims=" %%i in ('where ffprobe 2^>nul') do set FFPROBE_PATH=%%i

if defined FFMPEG_PATH if defined FFPROBE_PATH (
    echo       Found ffmpeg on PATH. Copying to ffmpeg_bin\...
    copy /y "!FFMPEG_PATH!"  "ffmpeg_bin\ffmpeg.exe"  >nul
    copy /y "!FFPROBE_PATH!" "ffmpeg_bin\ffprobe.exe" >nul
    echo       Copied.
    goto ffmpeg_ready
)

echo.
echo [NOTICE] ffmpeg.exe not found on PATH and not in ffmpeg_bin\.
echo.
echo   To bundle ffmpeg into the .exe, download a Windows build from:
echo     https://www.gyan.dev/ffmpeg/builds/
echo   Extract ffmpeg.exe and ffprobe.exe into:
echo     %CD%\ffmpeg_bin\
echo   Then re-run this script.
echo.
echo   Alternatively, users can install ffmpeg themselves and add it to PATH.
echo   Continuing build without bundled ffmpeg...
echo.

:ffmpeg_ready

:: ── 4. Run PyInstaller ─────────────────────────────────────────
echo [3/4] Running PyInstaller (this takes a few minutes)...
pyinstaller lyricsvid.spec --noconfirm
if errorlevel 1 (
    echo [ERROR] PyInstaller failed. See output above.
    pause & exit /b 1
)

:: ── 5. Done ────────────────────────────────────────────────────
echo.
echo [4/4] Build complete!
echo.
echo   Distributable folder:
echo     %CD%\dist\LyricsVideoGenerator\
echo.
echo   Share the entire LyricsVideoGenerator\ folder with users.
echo   They run LyricsVideoGenerator.exe — a browser tab opens automatically.
echo.
pause
