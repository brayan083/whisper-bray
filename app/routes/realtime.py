import json
import logging
import tempfile
import os
import uuid
from datetime import datetime
from pathlib import Path

from flask import Blueprint, jsonify, render_template, request

from config import MEDIA_DIR, REALTIME_MODEL_LABELS, TRANSCRIPT_DIR, get_realtime_models
from transcriber import _cargar_fw_modelo
from utils import build_transcript_payload, parse_duration_str

bp = Blueprint("realtime", __name__)
logger = logging.getLogger(__name__)


@bp.route("/realtime")
def realtime_page():
    installed = get_realtime_models()
    return render_template("realtime.html", active="realtime", rt_models=installed)


@bp.route("/realtime/save", methods=["POST"])
def save_realtime():
    """Save a realtime transcription; optional audio blob via multipart."""
    if request.content_type and "multipart/form-data" in request.content_type:
        segs_raw = request.form.get("segments", "[]")
        try:
            segs = json.loads(segs_raw)
        except Exception:
            return jsonify({"ok": False, "error": "bad_segments"}), 400
        model = request.form.get("model", "large-v3-turbo")
        language = request.form.get("language", "es")
        duration = request.form.get("duration", "00:00")
        audio_file = request.files.get("audio")
    else:
        data = request.get_json() or {}
        segs = data.get("segments", [])
        model = data.get("model", "large-v3-turbo")
        language = data.get("language", "es")
        duration = data.get("duration", "00:00")
        audio_file = None

    if not segs:
        return jsonify({"ok": False, "error": "empty"}), 400

    job_id = uuid.uuid4().hex
    now = datetime.now()
    duration_sec = parse_duration_str(duration)
    if duration_sec <= 0 and segs:
        try:
            duration_sec = float(segs[-1].get("end", 0) or 0)
        except (TypeError, ValueError):
            duration_sec = 0.0

    media_ext = None
    if audio_file and audio_file.filename:
        ext = Path(audio_file.filename).suffix.lower() or ".webm"
        if ext not in {".webm", ".wav", ".mp3", ".m4a", ".ogg"}:
            ext = ".webm"
        dest = MEDIA_DIR / f"{job_id}{ext}"
        audio_file.save(str(dest))
        media_ext = ext

    transcript_data = build_transcript_payload(
        job_id=job_id,
        filename=f"Grabación {now.strftime('%Y-%m-%d %H:%M')}",
        model=model,
        language=language,
        segments=segs,
        duration_sec=duration_sec,
        date_str=now.strftime("%d/%m/%Y %H:%M"),
        media_ext=media_ext,
    )

    out = TRANSCRIPT_DIR / f"{job_id}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(transcript_data, f, ensure_ascii=False, indent=2)

    return jsonify({"ok": True, "job_id": job_id})


def register_socketio_events(socketio):
    @socketio.on("audio_chunk")
    def handle_audio_chunk(data):
        """Receive audio chunk from browser, transcribe, and emit text back."""
        audio_bytes = data.get("audio")
        language = data.get("language", "es")
        model_name = data.get("model", "large-v3-turbo")
        time_offset = data.get("timeOffset", 0)
        if not audio_bytes:
            return

        if model_name not in REALTIME_MODEL_LABELS:
            model_name = "large-v3-turbo"

        tmp = tempfile.NamedTemporaryFile(suffix=".webm", delete=False)
        try:
            tmp.write(audio_bytes)
            tmp.close()

            model = _cargar_fw_modelo(model_name)
            lang = None if language == "auto" else language
            segments, _ = model.transcribe(tmp.name, language=lang, beam_size=1, best_of=1)

            for seg in segments:
                text = seg.text.strip()
                if text:
                    socketio.emit("transcription", {
                        "text": text,
                        "start": seg.start,
                        "end": seg.end,
                        "timeOffset": time_offset,
                    })
        except Exception:
            logger.exception("Realtime transcription error")
            socketio.emit("transcription_error", {"error": "Error al transcribir el audio."})
        finally:
            os.unlink(tmp.name)

    @socketio.on("stop_realtime")
    def handle_stop():
        socketio.emit("realtime_stopped")
