# Roadmap

## Implemented Features

- **Transcription**: Upload audio/video, transcribe with local Whisper models or OpenAI API, real-time progress, cancellation, download as JSON/TXT/SRT
- **Realtime**: Microphone transcription via SocketIO; saves with the same transcript schema as uploads
- **History**: List, rename, delete transcriptions
- **Summarization**: Single or multi-transcription summaries with 4 types (general, class notes, study guide, combined), 3 lengths, configurable language
- **Summary History**: List, rename, delete summaries
- **Settings**: Whisper model/language, AI provider (Ollama/Gemini), API keys, model selection
- **Theme**: Dark/light mode with localStorage persistence
- **Active Jobs**: Indicator showing running transcriptions
- **Hardening**: XSS escaping in frontend, concurrency semaphores, safer Flask defaults (debug off, CORS localhost, SECRET_KEY), structured logging, pytest suite, unified HF model detection
- **Study UX**: Synced media player on result, inline segment editing, in-transcript search, history search by name/content; media kept in `data/media/`

## Planned / Stub Features

- **Chat**: `placeholder.html` exists but no chat route is implemented yet. Intended for conversational interaction with transcriptions.
- **More AI providers**: Currently Ollama and Gemini. OpenAI GPT could be added as a summarization provider.

## Potential Improvements

- Persistent job tracking (survives server restart) — currently in-memory only
- WebSocket for upload progress instead of polling (realtime already uses SocketIO)
- User authentication
- Batch transcription (upload multiple files at once)
- Export summaries as PDF
- Speaker diarization
- Margin notes on segments
