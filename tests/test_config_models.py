from unittest.mock import patch

from config import get_installed_models, get_realtime_models


def test_get_installed_models_includes_api_when_none_cached():
    with patch("config._scan_hf_repos", return_value=set()):
        with patch("config._is_model_cached", return_value=False):
            models = get_installed_models()
    assert len(models) == 1
    assert models[0]["id"] == "whisper-api"
    assert models[0]["type"] == "api"


def test_get_installed_models_detects_hf_cache():
    def fake_cached(model_name, cached_repos):
        return model_name == "large-v3-turbo"

    with patch("config._scan_hf_repos", return_value={"systran/faster-whisper-large-v3-turbo"}):
        with patch("config._is_model_cached", side_effect=fake_cached):
            models = get_installed_models()
    ids = [m["id"] for m in models]
    assert "large-v3-turbo" in ids
    assert "whisper-api" in ids


def test_get_realtime_models_fallback_when_empty():
    with patch("config._scan_hf_repos", return_value=set()):
        with patch("config._is_model_cached", return_value=False):
            models = get_realtime_models()
    assert models == {"large-v3-turbo": "Turbo (rápido)"}


def test_get_installed_models_survives_scan_exception():
    with patch("huggingface_hub.scan_cache_dir", side_effect=RuntimeError("boom")):
        models = get_installed_models()
    assert any(m["id"] == "whisper-api" for m in models)
