import json
from pathlib import Path

from utils import build_transcript_payload, find_media_path, promote_upload_to_media


def test_build_payload_includes_media_ext():
    payload = build_transcript_payload(
        job_id="a" * 32,
        filename="a.mp3",
        model="base",
        language="es",
        segments=[{"start": 0, "end": 1, "text": "hola"}],
        media_ext=".mp3",
    )
    assert payload["media_ext"] == ".mp3"


def test_promote_upload_to_media(tmp_path, monkeypatch):
    import config
    import utils

    media = tmp_path / "media"
    media.mkdir()
    monkeypatch.setattr(config, "MEDIA_DIR", media)
    monkeypatch.setattr(utils, "MEDIA_DIR", media, raising=False)

    # promote imports MEDIA_DIR from config inside the function
    upload = tmp_path / "uploads"
    upload.mkdir()
    src = upload / ("b" * 32 + ".wav")
    src.write_bytes(b"RIFF")

    # Patch Path used via config.MEDIA_DIR inside promote
    monkeypatch.setattr("config.MEDIA_DIR", media)

    job_id = "b" * 32
    ext = promote_upload_to_media(job_id, str(src))
    assert ext == ".wav"
    assert (media / f"{job_id}.wav").exists()
    assert not src.exists()
    assert find_media_path(job_id) == media / f"{job_id}.wav"


def test_find_media_path_none_when_missing(monkeypatch, tmp_path):
    import config
    media = tmp_path / "media"
    media.mkdir()
    monkeypatch.setattr(config, "MEDIA_DIR", media)
    assert find_media_path("c" * 32) is None
