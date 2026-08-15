from utils import (
    build_transcript_payload,
    parse_duration_str,
    resolve_duration_sec,
)


def test_parse_duration_mm_ss():
    assert parse_duration_str("01:30") == 90.0
    assert parse_duration_str("00:00") == 0.0


def test_parse_duration_hh_mm_ss():
    assert parse_duration_str("01:02:03") == 3723.0


def test_parse_duration_invalid():
    assert parse_duration_str("") == 0.0
    assert parse_duration_str("bad") == 0.0
    assert parse_duration_str(None) == 0.0


def test_build_transcript_payload_canonical_fields():
    payload = build_transcript_payload(
        job_id="a" * 32,
        filename="Grabación test",
        model="large-v3-turbo",
        language="es",
        segments=[{"start": 0, "end": 4.2, "text": "Hola"}],
        duration_sec=4.2,
        date_str="06/08/2026 12:00",
    )
    assert payload["job_id"] == "a" * 32
    assert payload["filename"] == "Grabación test"
    assert payload["date"] == "06/08/2026 12:00"
    assert payload["duration_sec"] == 4.2
    assert payload["segment_count"] == 1
    assert payload["model"] == "large-v3-turbo"
    assert payload["language"] == "es"
    assert len(payload["segments"]) == 1
    assert "duration_str" not in payload


def test_resolve_duration_prefers_duration_sec():
    assert resolve_duration_sec({"duration_sec": 12.5, "duration_str": "00:01"}) == 12.5


def test_resolve_duration_legacy_duration_str():
    assert resolve_duration_sec({"duration_str": "02:05"}) == 125.0


def test_resolve_duration_from_last_segment():
    data = {"segments": [{"start": 0, "end": 9.5, "text": "x"}]}
    assert resolve_duration_sec(data) == 9.5
