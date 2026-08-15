from pathlib import Path

from config import EXTENSIONES_PERMITIDAS


def _is_allowed_upload(filename: str) -> bool:
    """Mirror the extension check used by POST /upload."""
    if not filename:
        return False
    return Path(filename).suffix.lower() in EXTENSIONES_PERMITIDAS


def test_allowed_extensions():
    for ext in (".mp4", ".mp3", ".m4a", ".wav", ".mov", ".mkv", ".webm"):
        assert _is_allowed_upload(f"audio{ext}") is True
        assert _is_allowed_upload(f"AUDIO{ext.upper()}") is True


def test_rejected_extensions():
    for name in ("file.exe", "doc.pdf", "note.txt", "archive.zip", "noext"):
        assert _is_allowed_upload(name) is False


def test_empty_filename_rejected():
    assert _is_allowed_upload("") is False
