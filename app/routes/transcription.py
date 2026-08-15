import json
import logging
import threading
import uuid
from pathlib import Path

from flask import Blueprint, Response, jsonify, redirect, render_template, request, send_file, url_for

import transcriber
from config import (
    AVAILABLE_LANGUAGES, AVAILABLE_MODELS, EXTENSIONES_PERMITIDAS,
    TRANSCRIPT_DIR, UPLOAD_DIR, load_settings,
)
from jobs import (
    cleanup_old_jobs, is_valid_job_id, job_cancel_events, job_filenames,
    job_progress, jobs, transcription_slots,
)
from utils import (
    build_transcript_payload, find_media_path, format_duration, format_srt_time,
    promote_upload_to_media,
)

bp = Blueprint("transcription", __name__)
logger = logging.getLogger(__name__)


def _cleanup_upload(job_id: str):
    for ext in EXTENSIONES_PERMITIDAS | {".webm"}:
        p = UPLOAD_DIR / f"{job_id}{ext}"
        if p.exists():
            p.unlink()
            break


def _run_transcription(job_id: str, audio_path: str, original_filename: str,
                       modelo: str = "large-v3-turbo", idioma: str = "es"):
    short_id = job_id[:8]
    cancel_event = job_cancel_events.get(job_id)
    acquired = transcription_slots.acquire(blocking=True)
    try:
        logger.info("[%s] Iniciando transcripcion: %s", short_id, original_filename)
        logger.info("[%s] Modelo: %s | Idioma: %s", short_id, modelo, idioma)
        try:
            total_duration = transcriber.get_duration(audio_path)
            if total_duration:
                logger.info("[%s] Duracion del audio: %s", short_id, format_duration(total_duration))

            segmentos = []

            def on_segment(seg):
                segmentos.append(seg)
                if total_duration and total_duration > 0:
                    pct = min(99, int(seg["end"] / total_duration * 100))
                    job_progress[job_id] = pct
                    logger.info(
                        "[%s] %s%% -- segmento %s (%s / %s)",
                        short_id, pct, len(segmentos),
                        format_duration(seg["end"]), format_duration(total_duration),
                    )

            if modelo == "whisper-api":
                from config import load_settings as _load_cfg
                api_key = _load_cfg().get("openai_api_key", "")
                if not api_key:
                    raise ValueError("No se ha configurado la API key de OpenAI. Ve a Configuración para agregarla.")
                transcriber.transcribir_api(audio_path, api_key, idioma=idioma, on_segment=on_segment, cancel_event=cancel_event)
            else:
                transcriber.transcribir_stream(audio_path, on_segment, modelo=modelo, idioma=idioma, cancel_event=cancel_event)

            raw_count = len(segmentos)
            segmentos = transcriber.limpiar_segmentos(segmentos)
            logger.info("[%s] Limpieza: %s -> %s segmentos", short_id, raw_count, len(segmentos))

            media_ext = promote_upload_to_media(job_id, audio_path)
            if not media_ext:
                # Fallback: still clean upload dir if move failed somehow
                _cleanup_upload(job_id)

            duracion = segmentos[-1]["end"] if segmentos else 0
            data = build_transcript_payload(
                job_id=job_id,
                filename=original_filename,
                model=modelo,
                language=idioma,
                segments=segmentos,
                duration_sec=duracion,
                media_ext=media_ext,
            )
            out = TRANSCRIPT_DIR / f"{job_id}.json"
            with open(out, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            job_progress[job_id] = 100
            jobs[job_id] = "done"
            logger.info("[%s] Completado -- %s segmentos, %s", short_id, len(segmentos), format_duration(duracion))
            cleanup_old_jobs()
        except transcriber.TranscriptionCancelled:
            jobs[job_id] = "cancelled"
            logger.info("[%s] Cancelado por el usuario", short_id)
            _cleanup_upload(job_id)
        except Exception as e:
            jobs[job_id] = "error"
            logger.exception("[%s] Error: %s", short_id, e)
            _cleanup_upload(job_id)
        finally:
            job_cancel_events.pop(job_id, None)
            job_filenames.pop(job_id, None)
    finally:
        if acquired:
            transcription_slots.release()


@bp.route("/upload", methods=["POST"])
def upload():
    archivo = request.files.get("video")
    if not archivo or not archivo.filename:
        return "No se recibio ningun archivo.", 400

    ext = Path(archivo.filename).suffix.lower()
    if ext not in EXTENSIONES_PERMITIDAS:
        return f"Formato no soportado: {ext}", 400

    cfg = load_settings()
    modelo = request.form.get("model", cfg["model"])
    idioma = request.form.get("language", cfg["language"])
    if modelo not in AVAILABLE_MODELS:
        modelo = cfg["model"]
    if idioma not in AVAILABLE_LANGUAGES:
        idioma = cfg["language"]

    job_id = uuid.uuid4().hex
    upload_path = UPLOAD_DIR / f"{job_id}{ext}"
    archivo.save(str(upload_path))

    jobs[job_id] = "processing"
    job_cancel_events[job_id] = threading.Event()
    job_filenames[job_id] = archivo.filename
    t = threading.Thread(
        target=_run_transcription,
        args=(job_id, str(upload_path), archivo.filename, modelo, idioma),
        daemon=True,
    )
    t.start()

    return redirect(url_for("transcription.result", job_id=job_id))


@bp.route("/cancel/<job_id>", methods=["POST"])
def cancel(job_id: str):
    if not is_valid_job_id(job_id):
        return jsonify({"ok": False, "error": "not_found"})
    ev = job_cancel_events.get(job_id)
    if ev:
        ev.set()
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "not_cancellable"})


@bp.route("/active-jobs")
def active_jobs():
    active = [
        {"job_id": jid, "progress": job_progress.get(jid, 0), "filename": job_filenames.get(jid, "")}
        for jid, st in jobs.items() if st == "processing"
    ]
    return jsonify(active)


@bp.route("/status/<job_id>")
def status(job_id: str):
    if not is_valid_job_id(job_id):
        return jsonify({"status": "not_found", "progress": 0})
    estado = jobs.get(job_id, "not_found")
    progress = job_progress.get(job_id, 0)
    return jsonify({"status": estado, "progress": progress})


@bp.route("/result/<job_id>")
def result(job_id: str):
    if not is_valid_job_id(job_id):
        return "Job no encontrado.", 404
    return render_template("result.html", job_id=job_id, active="transcribe")


@bp.route("/media/<job_id>")
def media(job_id: str):
    if not is_valid_job_id(job_id):
        return "No encontrado.", 404
    path = find_media_path(job_id)
    if not path:
        # Fallback: check media_ext from transcript JSON
        transcript = TRANSCRIPT_DIR / f"{job_id}.json"
        if transcript.exists():
            data = json.loads(transcript.read_text())
            ext = data.get("media_ext")
            if ext:
                from config import MEDIA_DIR
                candidate = MEDIA_DIR / f"{job_id}{ext}"
                if candidate.exists():
                    path = candidate
    if not path:
        return "Media no disponible.", 404
    return send_file(str(path), conditional=True)


@bp.route("/transcript/<job_id>/segment", methods=["POST"])
def edit_segment(job_id: str):
    if not is_valid_job_id(job_id):
        return jsonify({"ok": False, "error": "not_found"}), 404
    path = TRANSCRIPT_DIR / f"{job_id}.json"
    if not path.exists():
        return jsonify({"ok": False, "error": "not_found"}), 404

    body = request.get_json() or {}
    try:
        index = int(body.get("index"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "bad_index"}), 400
    text = body.get("text")
    if text is None or not isinstance(text, str):
        return jsonify({"ok": False, "error": "bad_text"}), 400
    text = text.strip()
    if not text:
        return jsonify({"ok": False, "error": "empty"}), 400

    data = json.loads(path.read_text())
    segments = data.get("segments") or []
    if index < 0 or index >= len(segments):
        return jsonify({"ok": False, "error": "out_of_range"}), 400

    segments[index]["text"] = text
    data["segments"] = segments
    data["segment_count"] = len(segments)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    return jsonify({"ok": True, "index": index, "text": text})


@bp.route("/download/<job_id>")
def download(job_id: str):
    if not is_valid_job_id(job_id):
        return "Job no encontrado.", 404
    path = TRANSCRIPT_DIR / f"{job_id}.json"
    if not path.exists():
        return "Transcripcion no encontrada.", 404
    data = json.loads(path.read_text())

    fmt = request.args.get("format", "json")
    base_name = Path(data.get("filename", "transcripcion")).stem
    segments = data.get("segments", [])

    if fmt == "txt":
        lines = [seg["text"] for seg in segments]
        content = "\n".join(lines)
        return Response(content, mimetype="text/plain",
                        headers={"Content-Disposition": f'attachment; filename="{base_name}.txt"'})

    if fmt == "srt":
        srt_lines = []
        for i, seg in enumerate(segments, 1):
            start = format_srt_time(seg["start"])
            end = format_srt_time(seg["end"])
            srt_lines.append(f"{i}\n{start} --> {end}\n{seg['text']}\n")
        content = "\n".join(srt_lines)
        return Response(content, mimetype="text/plain",
                        headers={"Content-Disposition": f'attachment; filename="{base_name}.srt"'})

    filename = base_name + ".json"
    return send_file(str(path), as_attachment=True, download_name=filename)
