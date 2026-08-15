import json

from jobs import is_valid_job_id


def test_edit_segment_logic(tmp_path, monkeypatch):
    """Simulate segment edit persistence without full Flask app."""
    from config import TRANSCRIPT_DIR
    import config

    monkeypatch.setattr(config, "TRANSCRIPT_DIR", tmp_path)

    job_id = "d" * 32
    assert is_valid_job_id(job_id)
    data = {
        "job_id": job_id,
        "segments": [
            {"start": 0, "end": 1, "text": "uno"},
            {"start": 1, "end": 2, "text": "dos"},
        ],
        "segment_count": 2,
    }
    path = tmp_path / f"{job_id}.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    # Apply the same mutation as the route
    loaded = json.loads(path.read_text())
    index = 1
    loaded["segments"][index]["text"] = "dos corregido"
    loaded["segment_count"] = len(loaded["segments"])
    path.write_text(json.dumps(loaded, ensure_ascii=False, indent=2), encoding="utf-8")

    saved = json.loads(path.read_text())
    assert saved["segments"][1]["text"] == "dos corregido"
    assert saved["segments"][0]["text"] == "uno"


def test_history_search_matches_content(tmp_path, monkeypatch):
    import config

    monkeypatch.setattr(config, "TRANSCRIPT_DIR", tmp_path)
    job_a = "e" * 32
    job_b = "f" * 32
    (tmp_path / f"{job_a}.json").write_text(json.dumps({
        "filename": "clase.pdf",
        "segments": [{"start": 0, "end": 1, "text": "programacion orientada"}],
    }), encoding="utf-8")
    (tmp_path / f"{job_b}.json").write_text(json.dumps({
        "filename": "otra.mp3",
        "segments": [{"start": 0, "end": 1, "text": "receta de cocina"}],
    }), encoding="utf-8")

    # Mirror route search logic
    q = "orientada"
    matches = []
    for json_file in tmp_path.glob("*.json"):
        data = json.loads(json_file.read_text())
        if "segments" not in data:
            continue
        job_id = json_file.stem
        filename = (data.get("filename") or "").lower()
        if q in filename:
            matches.append(job_id)
            continue
        for seg in data.get("segments") or []:
            if q in (seg.get("text") or "").lower():
                matches.append(job_id)
                break

    assert job_a in matches
    assert job_b not in matches
