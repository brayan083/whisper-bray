# Architecture

## Project Structure

```
sonus/
├── app/
│   ├── app.py              # Flask entry point, SocketIO, logging, CORS, blueprints
│   ├── config.py           # Paths, HF model detection, settings load/save
│   ├── jobs.py             # In-memory job state + concurrency semaphores
│   ├── transcriber.py      # Whisper wrapper (local + API), segment cleaning
│   ├── ai_service.py       # AI summarization (Ollama + Gemini providers)
│   ├── file_parser.py      # PDF/PPTX/DOCX attachment extraction
│   ├── utils.py            # Duration helpers, canonical transcript schema builder
│   ├── routes/
│   │   ├── __init__.py     # Exports all_blueprints list
│   │   ├── general.py      # Index, history, summaries, settings, delete/rename
│   │   ├── transcription.py # Upload, status polling, result, download, cancel
│   │   ├── summary.py      # Summarize (single + multi), status/result/download
│   │   └── realtime.py     # Mic/screen realtime + SocketIO events
│   ├── templates/          # Jinja2 templates (all extend base.html)
│   ├── static/
│   │   ├── css/base.css    # Design system variables + shared components
│   │   ├── css/pages/      # Per-page CSS files
│   │   └── js/
│   │       ├── theme.js    # Dark/light theme toggle
│   │       ├── escape.js   # HTML escaping for user-controlled strings
│   │       └── pages/      # Per-page JS files
│   └── data/
│       ├── settings.json   # Persisted user settings (no API keys)
│       ├── uploads/        # Temporary uploaded files (moved to media on success)
│       ├── media/          # Kept audio/video for synced playback
│       ├── transcripciones/ # Transcription JSON results
│       └── summary/        # Summary JSON results
├── tests/                  # pytest suite (PYTHONPATH=app pytest)
├── .env                    # API keys + Flask config
├── requirements.txt
└── CLAUDE.md
```

## Data Flow

### Transcription Flow
1. User uploads file via `POST /upload` with model + language options
2. File saved to `data/uploads/{job_id}{ext}`
3. Background thread acquires `transcription_slots` → `transcriber.transcribir_stream()` (faster-whisper) or `transcriber.transcribir_api()` (OpenAI API)
4. Segments emitted via `on_segment` callback → updates `job_progress` dict
5. On completion: segments cleaned via `limpiar_segmentos()`, saved as `data/transcripciones/{job_id}.json`, upload deleted
6. Frontend polls `GET /status/{job_id}` until `"done"` → shows result

### Realtime Flow
1. Browser streams audio chunks over SocketIO (`audio_chunk`)
2. Server runs faster-whisper on each chunk and emits `transcription` events
3. Client can `POST /realtime/save` → same JSON schema as upload transcriptions

### Summarization Flow
1. User picks a transcription (or up to 5 for multi-summary) → `GET /summarize/{job_id}` or `GET /summarize_multi?ids=...`
2. On form submit `POST`: background thread acquires `summary_slots`, builds prompt via `ai_service.build_prompt()` / `build_multi_prompt()`
3. Calls `ai_service.summarize()` → routes to Ollama or Gemini based on settings
4. Result saved as `data/summary/{job_id}_summary_{summary_id}.json` (or `multi_summary_{id}.json`)
5. Frontend polls `GET /summary_status/{summary_id}` until `"done"`

## Key Patterns

- **No database**: All persistence is JSON files on disk. In-memory dicts (`jobs`, `job_progress`, `summary_jobs`) track active work but are lost on restart.
- **Background threads**: Heavy work runs in `daemon=True` threads, gated by semaphores (1 transcription + 1 summary at a time).
- **Logging**: `logging` module in `app.py`; job errors are logged with detail, clients get generic `"error"` status.
- **Cancellation**: Transcription jobs support cancellation via `threading.Event` stored in `job_cancel_events`.
- **Blueprint organization**: Routes split into general, transcription, summary, realtime.
- **Settings**: Loaded from `data/settings.json` merged with env vars. API keys only come from `.env`, never persisted to JSON.
- **Model detection**: `get_installed_models()` scans Hugging Face cache for faster-whisper repos (plus legacy openai-whisper `.pt` files).
