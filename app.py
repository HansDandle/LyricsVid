"""
app.py — Web UI for the lyrics video generator.

Run:
    python app.py

Then open http://localhost:5000 in your browser.
Upload an MP3 and a lyrics .txt file, wait for processing, then download the video.
"""

import os
import re
import sys
import threading
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

from generate_video import align_lyrics, get_audio_duration, load_lyrics, render_video, write_srt

import whisper

# When frozen by PyInstaller, LYRICSVID_BASE is set to the .exe's directory so
# uploads and outputs land somewhere persistent rather than the temp bundle dir.
_BASE = Path(os.environ["LYRICSVID_BASE"]) if "LYRICSVID_BASE" in os.environ else Path(__file__).parent

UPLOAD_DIR = _BASE / "uploads"
OUTPUT_DIR = _BASE / "outputs"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Resolve templates dir whether running from source or frozen bundle
_TEMPLATES = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "templates"
app = Flask(__name__, template_folder=str(_TEMPLATES))
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB upload limit

# In-memory job store: { job_id: { status, message, output_file } }
jobs: dict[str, dict] = {}


def safe_filename(name: str) -> str:
    return re.sub(r"[^\w\-. ]", "_", name)


def process_job(job_id: str, audio_path: Path, lyrics_path: Path, model_name: str, bg_path: Path | None = None):
    def update(status: str, message: str):
        jobs[job_id]["status"] = status
        jobs[job_id]["message"] = message

    try:
        update("running", "Loading lyrics...")
        lyrics = load_lyrics(str(lyrics_path))

        update("running", f"Transcribing audio with Whisper ({model_name} model)…")
        model = whisper.load_model(model_name)
        result = model.transcribe(str(audio_path), word_timestamps=False, verbose=False)
        segments = result["segments"]

        update("running", "Aligning lyrics to transcript…")
        entries = align_lyrics(lyrics, segments)

        srt_path = OUTPUT_DIR / f"{job_id}.srt"
        write_srt(entries, str(srt_path))

        output_path = OUTPUT_DIR / f"{job_id}.mp4"
        update("running", "Rendering video (this takes a minute)…")
        duration = get_audio_duration(str(audio_path))
        render_video(str(audio_path), str(srt_path), str(output_path), duration,
                     bg_image_path=str(bg_path) if bg_path else None)

        jobs[job_id]["output_file"] = str(output_path)
        update("done", "Video ready!")

    except Exception as e:
        update("error", f"Error: {e}")
    finally:
        for p in [audio_path, lyrics_path] + ([bg_path] if bg_path else []):
            try:
                p.unlink()
            except Exception:
                pass


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    audio_file  = request.files.get("audio")
    lyrics_file = request.files.get("lyrics")
    bg_file     = request.files.get("background")
    model_name  = request.form.get("model", "tiny")

    if not audio_file or not lyrics_file:
        return jsonify({"error": "Both audio and lyrics files are required."}), 400

    if model_name not in ("tiny", "base", "small"):
        model_name = "tiny"

    job_id = uuid.uuid4().hex

    audio_path  = UPLOAD_DIR / f"{job_id}_{safe_filename(audio_file.filename)}"
    lyrics_path = UPLOAD_DIR / f"{job_id}_{safe_filename(lyrics_file.filename)}"
    audio_file.save(audio_path)
    lyrics_file.save(lyrics_path)

    bg_path = None
    if bg_file and bg_file.filename:
        bg_path = UPLOAD_DIR / f"{job_id}_{safe_filename(bg_file.filename)}"
        bg_file.save(bg_path)

    jobs[job_id] = {"status": "queued", "message": "Queued…", "output_file": None}
    thread = threading.Thread(
        target=process_job,
        args=(job_id, audio_path, lyrics_path, model_name, bg_path),
        daemon=True,
    )
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/status/<job_id>")
def status(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Unknown job"}), 404
    return jsonify({
        "status":  job["status"],
        "message": job["message"],
        "ready":   job["status"] == "done",
    })


@app.route("/download/<job_id>")
def download(job_id: str):
    job = jobs.get(job_id)
    if not job or job["status"] != "done":
        return jsonify({"error": "Not ready"}), 404
    return send_file(job["output_file"], as_attachment=True, download_name="lyrics_video.mp4")


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
