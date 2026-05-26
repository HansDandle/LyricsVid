"""
generate_video.py — Create a lyrics music video from an MP3 and a lyrics text file.

Usage:
    python generate_video.py --audio "song.mp3" --lyrics "song lyrics.txt"
    python generate_video.py --audio "song.mp3" --lyrics "song lyrics.txt" --output "out.mp4" --model tiny

The script:
  1. Transcribes the audio with Whisper to get timed segments.
  2. Aligns each lyrics line to the closest Whisper segment by text similarity.
  3. Writes a .srt subtitle file using the original lyrics text with aligned timestamps.
  4. Renders a 1280x720 black-background video with burned-in subtitles via ffmpeg.

Requirements:
    pip install openai-whisper ffmpeg-python
    ffmpeg must be on PATH (https://ffmpeg.org/download.html)
"""

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import whisper


def _ffmpeg_cmd(name: str) -> str:
    """Return the path to ffmpeg or ffprobe, preferring a bundled copy."""
    if getattr(sys, "frozen", False):
        bundled = Path(sys._MEIPASS) / "ffmpeg_bin" / (name + (".exe" if sys.platform == "win32" else ""))
        if bundled.exists():
            return str(bundled)
    return name  # fall back to system PATH


FFMPEG  = _ffmpeg_cmd("ffmpeg")
FFPROBE = _ffmpeg_cmd("ffprobe")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_lyrics(path: str) -> list[str]:
    """Return non-empty lines from the lyrics file, stripping line numbers."""
    lines = []
    with open(path, encoding="utf-8") as f:
        for raw in f:
            # strip optional leading line-number prefix (e.g. "1\t" or "1 ")
            text = re.sub(r"^\d+[\t ]+", "", raw).strip()
            if text:
                lines.append(text)
    return lines


def normalize(text: str) -> str:
    """Lowercase, strip punctuation for fuzzy matching."""
    return re.sub(r"[^\w\s]", "", text.lower())


def align_lyrics(lyrics: list[str], segments: list[dict]) -> list[dict]:
    """
    Match each lyrics line to the best Whisper segment by text similarity.
    Returns a list of dicts: {start, end, text} using lyrics text + segment times.

    Strategy:
      - Walk through segments in order, assigning each lyrics line to the
        segment whose normalized text best matches it.
      - Once a segment is used, advance the search window so lyrics stay
        in chronological order.
    """
    seg_texts = [normalize(s["text"]) for s in segments]
    result = []
    seg_cursor = 0

    for lyric in lyrics:
        normed = normalize(lyric)
        # Search from seg_cursor to end for the best match
        search_pool = seg_texts[seg_cursor:]
        if not search_pool:
            # No more segments — reuse the last segment's end time
            last = segments[-1]
            result.append({"start": last["end"], "end": last["end"] + 3.0, "text": lyric})
            continue

        matches = difflib.get_close_matches(normed, search_pool, n=1, cutoff=0.0)
        # get_close_matches returns the best string match; find its index
        best_idx = seg_cursor
        if matches:
            try:
                best_idx = seg_cursor + search_pool.index(matches[0])
            except ValueError:
                pass

        seg = segments[best_idx]
        result.append({"start": seg["start"], "end": seg["end"], "text": lyric})
        seg_cursor = best_idx + 1  # advance so next line is at or after this segment

    return result


def format_srt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int(round((seconds % 1) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(entries: list[dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for i, e in enumerate(entries, 1):
            start = format_srt_time(e["start"])
            # End = next line's start (or +3s for the last line)
            if i < len(entries):
                end_sec = entries[i]["start"]
            else:
                end_sec = e["end"] + 1.0
            end = format_srt_time(end_sec)
            f.write(f"{i}\n{start} --> {end}\n{e['text']}\n\n")


def get_audio_duration(audio_path: str) -> float:
    """Use ffprobe to get audio duration in seconds."""
    result = subprocess.run(
        [
            FFPROBE, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_path,
        ],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def render_video(
    audio_path: str,
    srt_path: str,
    output_path: str,
    duration: float,
    bg_image_path: str | None = None,
) -> None:
    """Render video with audio and burned subtitles via ffmpeg.

    Uses bg_image_path as a looped background if provided, otherwise black.
    """
    safe_srt = srt_path.replace("\\", "/").replace(":", "\\:")

    subtitle_style = (
        "FontName=Arial,FontSize=26,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=40"
    )
    sub_filter = f"subtitles='{safe_srt}':force_style='{subtitle_style}'"

    if bg_image_path:
        vf = f"scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,{sub_filter}"
        cmd = [
            FFMPEG, "-y",
            "-loop", "1", "-i", bg_image_path,
            "-i", audio_path,
            "-vf", vf,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            "-t", str(duration),
            output_path,
        ]
    else:
        cmd = [
            FFMPEG, "-y",
            "-f", "lavfi",
            "-i", f"color=c=black:s=1280x720:r=24:d={duration}",
            "-i", audio_path,
            "-vf", sub_filter,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            output_path,
        ]

    print("\n[ffmpeg] Rendering video...")
    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate a lyrics music video.")
    parser.add_argument("--audio",   required=True, help="Path to the MP3 file")
    parser.add_argument("--lyrics",  required=True, help="Path to the lyrics text file")
    parser.add_argument("--output",  default=None,  help="Output MP4 path (default: <audio stem>_video.mp4)")
    parser.add_argument("--model",      default="tiny", help="Whisper model: tiny/base/small (default: tiny)")
    parser.add_argument("--background", default=None,   help="Optional background image (JPG/PNG)")
    args = parser.parse_args()

    audio_path  = os.path.abspath(args.audio)
    lyrics_path = os.path.abspath(args.lyrics)
    output_path = os.path.abspath(args.output) if args.output else \
        os.path.splitext(audio_path)[0] + "_video.mp4"
    bg_path     = os.path.abspath(args.background) if args.background else None

    if not os.path.exists(audio_path):
        sys.exit(f"Audio file not found: {audio_path}")
    if not os.path.exists(lyrics_path):
        sys.exit(f"Lyrics file not found: {lyrics_path}")
    if bg_path and not os.path.exists(bg_path):
        sys.exit(f"Background image not found: {bg_path}")

    # 1. Load lyrics
    print(f"[1/4] Loading lyrics from: {lyrics_path}")
    lyrics = load_lyrics(lyrics_path)
    print(f"      {len(lyrics)} lines loaded.")

    # 2. Transcribe with Whisper
    print(f"\n[2/4] Transcribing with Whisper ({args.model} model — this may take a minute)...")
    model = whisper.load_model(args.model)
    result = model.transcribe(audio_path, word_timestamps=False, verbose=False)
    segments = result["segments"]
    print(f"      {len(segments)} segments detected.")

    # 3. Align lyrics to segments
    print("\n[3/4] Aligning lyrics to transcript segments...")
    entries = align_lyrics(lyrics, segments)
    srt_path = os.path.splitext(output_path)[0] + ".srt"
    write_srt(entries, srt_path)
    print(f"      SRT written to: {srt_path}")

    # 4. Render video
    if bg_path:
        print(f"\n[4/4] Rendering video with background image: {bg_path}")
    else:
        print(f"\n[4/4] Rendering video (black background) to: {output_path}")
    duration = get_audio_duration(audio_path)
    render_video(audio_path, srt_path, output_path, duration, bg_image_path=bg_path)

    print(f"\nDone! Video saved to: {output_path}")


if __name__ == "__main__":
    main()
