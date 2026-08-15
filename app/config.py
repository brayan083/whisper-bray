import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
MEDIA_DIR = DATA_DIR / "media"
TRANSCRIPT_DIR = DATA_DIR / "transcripciones"
SUMMARY_DIR = DATA_DIR / "summary"
SETTINGS_FILE = DATA_DIR / "settings.json"

DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)
MEDIA_DIR.mkdir(exist_ok=True)
TRANSCRIPT_DIR.mkdir(exist_ok=True)
SUMMARY_DIR.mkdir(exist_ok=True)

EXTENSIONES_PERMITIDAS = {".mp4", ".mp3", ".m4a", ".wav", ".mov", ".mkv", ".webm"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}

ALL_WHISPER_MODELS = ["tiny", "base", "small", "medium", "large", "large-v2", "large-v3", "large-v3-turbo"]

# Hugging Face repo name fragments used by faster-whisper
_MODEL_REPO_PATTERNS = {
    "tiny": "faster-whisper-tiny",
    "base": "faster-whisper-base",
    "small": "faster-whisper-small",
    "medium": "faster-whisper-medium",
    "large": "faster-whisper-large-v2",  # legacy alias
    "large-v2": "faster-whisper-large-v2",
    "large-v3": "faster-whisper-large-v3",
    "large-v3-turbo": "faster-whisper-large-v3-turbo",
}

REALTIME_MODEL_LABELS = {
    "large-v3-turbo": "Turbo (rápido)",
    "large-v3": "Large v3 (preciso)",
    "medium": "Medium",
    "small": "Small (ligero)",
    "base": "Base (muy ligero)",
}


def _scan_hf_repos() -> set[str]:
    """Return lowercased Hugging Face repo ids present in the local cache."""
    try:
        from huggingface_hub import scan_cache_dir
        cache = scan_cache_dir()
        return {repo.repo_id.lower() for repo in cache.repos}
    except Exception:
        return set()


def _is_model_cached(model_name: str, cached_repos: set[str]) -> bool:
    pattern = _MODEL_REPO_PATTERNS.get(model_name, f"faster-whisper-{model_name}").lower()
    if any(pattern in repo for repo in cached_repos):
        return True
    # Backward compat: openai-whisper .pt cache
    whisper_pt = Path.home() / ".cache" / "whisper" / f"{model_name}.pt"
    return whisper_pt.exists()


def get_installed_models() -> list[dict]:
    """Return locally installed faster-whisper models + the API option."""
    cached_repos = _scan_hf_repos()
    installed = []
    for model_name in ALL_WHISPER_MODELS:
        if _is_model_cached(model_name, cached_repos):
            installed.append({"id": model_name, "label": model_name, "type": "local"})
    installed.append({"id": "whisper-api", "label": "Whisper API (OpenAI)", "type": "api"})
    return installed


def get_realtime_models() -> dict[str, str]:
    """Return {model_id: label} for realtime UI (HF cache only, with fallback)."""
    cached_repos = _scan_hf_repos()
    installed = {}
    for model_id, label in REALTIME_MODEL_LABELS.items():
        if _is_model_cached(model_id, cached_repos):
            installed[model_id] = label
    if installed:
        return installed
    return {"large-v3-turbo": REALTIME_MODEL_LABELS["large-v3-turbo"]}


# Keep backward compat: flat list of valid model ids
AVAILABLE_MODELS = [m for m in ALL_WHISPER_MODELS] + ["whisper-api"]
AVAILABLE_LANGUAGES = {
    "es": "Español", "en": "English", "fr": "Français", "de": "Deutsch",
    "pt": "Português", "it": "Italiano", "ja": "日本語", "zh": "中文",
    "ko": "한국어", "ru": "Русский", "ar": "العربية", "auto": "Auto-detectar",
}


def load_settings() -> dict:
    defaults = {
        "model": os.environ.get("WHISPER_MODEL", "large-v3-turbo"),
        "language": os.environ.get("WHISPER_LANGUAGE", "es"),
        "ollama_url": "http://localhost:11434",
        "ollama_model": "llama3.2",
        "ai_provider": "ollama",
        "gemini_api_key": "",
        "gemini_model": "gemini-2.5-pro",
        "openai_api_key": "",
    }
    if SETTINGS_FILE.exists():
        try:
            saved = json.loads(SETTINGS_FILE.read_text())
            defaults.update(saved)
        except Exception:
            pass
    # API keys: env vars take priority, never store in settings.json
    if os.environ.get("GEMINI_API_KEY"):
        defaults["gemini_api_key"] = os.environ["GEMINI_API_KEY"]
    if os.environ.get("OPENAI_API_KEY"):
        defaults["openai_api_key"] = os.environ["OPENAI_API_KEY"]
    return defaults


def save_settings(data: dict):
    # Don't persist API keys in settings.json — they belong in .env
    safe = {k: v for k, v in data.items() if k not in ("gemini_api_key", "openai_api_key")}
    SETTINGS_FILE.write_text(json.dumps(safe, indent=2))
