from pathlib import Path


def format_duration(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02}:{m:02}:{s:02}"


def format_srt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def parse_duration_str(value: str) -> float:
    """Parse MM:SS or HH:MM:SS into seconds. Returns 0.0 on failure."""
    if not value or not isinstance(value, str):
        return 0.0
    parts = value.strip().split(":")
    try:
        if len(parts) == 2:
            minutes, seconds = parts
            return int(minutes) * 60 + float(seconds)
        if len(parts) == 3:
            hours, minutes, seconds = parts
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    except (TypeError, ValueError):
        return 0.0
    return 0.0


def resolve_duration_sec(data: dict) -> float:
    """Resolve duration from transcript JSON (new or legacy realtime schema)."""
    if data.get("duration_sec") is not None:
        try:
            return float(data["duration_sec"])
        except (TypeError, ValueError):
            pass
    if data.get("duration_str"):
        parsed = parse_duration_str(data["duration_str"])
        if parsed > 0:
            return parsed
    segments = data.get("segments") or []
    if segments:
        try:
            return float(segments[-1].get("end", 0) or 0)
        except (TypeError, ValueError):
            return 0.0
    return 0.0


def build_transcript_payload(
    job_id: str,
    filename: str,
    model: str,
    language: str,
    segments: list,
    duration_sec=None,
    date_str=None,
    media_ext=None,
) -> dict:
    """Build the canonical transcription JSON schema used by upload and realtime."""
    from datetime import datetime

    segs = [
        {
            "start": float(s.get("start", 0) or 0),
            "end": float(s.get("end", 0) or 0),
            "text": s.get("text", ""),
        }
        for s in segments
    ]
    if duration_sec is None:
        duration_sec = float(segs[-1]["end"]) if segs else 0.0
    payload = {
        "job_id": job_id,
        "filename": filename,
        "date": date_str or datetime.now().strftime("%d/%m/%Y %H:%M"),
        "duration_sec": duration_sec,
        "segment_count": len(segs),
        "model": model,
        "language": language,
        "segments": segs,
    }
    if media_ext:
        payload["media_ext"] = media_ext if media_ext.startswith(".") else f".{media_ext}"
    return payload


def find_media_path(job_id: str):
    """Return Path to stored media for job_id, or None."""
    from config import EXTENSIONES_PERMITIDAS, MEDIA_DIR
    for ext in EXTENSIONES_PERMITIDAS | {".webm"}:
        path = MEDIA_DIR / f"{job_id}{ext}"
        if path.exists():
            return path
    return None


def delete_media(job_id: str) -> bool:
    path = find_media_path(job_id)
    if path and path.exists():
        path.unlink()
        return True
    return False


def promote_upload_to_media(job_id: str, upload_path: str):
    """Move upload file into MEDIA_DIR. Returns media_ext or None."""
    import shutil
    from config import MEDIA_DIR

    src = Path(upload_path)
    if not src.exists():
        return None
    ext = src.suffix.lower() or ".webm"
    dest = MEDIA_DIR / f"{job_id}{ext}"
    shutil.move(str(src), str(dest))
    return ext
