# Lyrics Video Generator

Turn any MP3 and lyrics file into a music video with timed, burned-in subtitles. Optionally add a background image. All processing runs locally on your machine — nothing is uploaded to a server.

---

## Download & Run (no coding required)

> **Download the latest release:**
> [https://github.com/HansDandle/LyricsVid/releases/latest](https://github.com/HansDandle/LyricsVid/releases/latest)

1. Download and unzip `LyricsVideoGenerator.zip`
2. Double-click **`LyricsVideoGenerator.exe`**
3. Your browser opens automatically at `http://localhost:5000`
4. Upload your MP3, lyrics `.txt`, and (optionally) a background image
5. Click **Generate Video** and wait — then download your video

> **Note:** Windows may show a SmartScreen warning on first run since the app is unsigned. Click "More info" → "Run anyway".

---

## Lyrics File Format

Plain `.txt` file, one line per lyric line. Blank lines are ignored. Line numbers at the start of lines are stripped automatically.

```
I dashed out at seven, thought I'd make it in by eight,
But Mopac's like a parking lot, so it's hurry up and wait.
```

---

## Run from Source

Requires Python 3.10+ and [ffmpeg](https://www.gyan.dev/ffmpeg/builds/) on your PATH.

```bash
git clone https://github.com/HansDandle/LyricsVid.git
cd LyricsVid
pip install -r requirements.txt
python launch.py
```

Then open [http://localhost:5000](http://localhost:5000).

### Command-line usage

```bash
python generate_video.py --audio "song.mp3" --lyrics "lyrics.txt"
python generate_video.py --audio "song.mp3" --lyrics "lyrics.txt" --background "cover.jpg" --model base
```

| Flag | Default | Description |
|---|---|---|
| `--audio` | *(required)* | Path to MP3/WAV/FLAC |
| `--lyrics` | *(required)* | Path to lyrics `.txt` |
| `--background` | black | Optional JPG/PNG background image |
| `--output` | `<audio>_video.mp4` | Output file path |
| `--model` | `tiny` | Whisper model: `tiny` / `base` / `small` |

---

## Build the EXE yourself

Requires ffmpeg on PATH (it gets copied into the bundle automatically).

```bash
build_exe.bat
```

Output is in `dist\LyricsVideoGenerator\`. Zip that folder to distribute.

---

## How it works

1. **Whisper** transcribes the audio to get timed text segments
2. Each lyric line is matched to the closest segment using fuzzy text similarity
3. A `.srt` subtitle file is generated with the original lyrics text and aligned timestamps
4. **ffmpeg** renders a 1280×720 video: your background (or black) + audio + burned-in subtitles

---

## Requirements (source)

- Python 3.10+
- ffmpeg + ffprobe on PATH — [download here](https://www.gyan.dev/ffmpeg/builds/)
- `pip install -r requirements.txt` installs: `openai-whisper`, `flask`, `ffmpeg-python`
