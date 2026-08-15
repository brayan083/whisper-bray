# Frontend

## Template System

All templates extend `base.html` which provides:
- Studio rail navigation with SVG icons and active state
- Topbar with page title, mobile menu toggle, theme toggle
- Content area with short enter animation
- `theme.js`, `escape.js`, `shell.js` (mobile drawer)

### Templates

| Template | Page | Active |
|----------|------|--------|
| `index.html` | Upload / Transcribir | `transcribe` |
| `result.html` | Transcription result (reader + player + search/edit) | `transcribe` |
| `realtime.html` | Live studio transcription | `realtime` |
| `history.html` | Transcription archive (+ search) | `history` |
| `summarize.html` | Single summary form | `summarize` |
| `summarize_multi.html` | Multi summary form | `summarize` |
| `summary_result.html` | Summary document result | `summarize` |
| `summary_history.html` | Summary archive | `summaries` |
| `settings.html` | App settings | `settings` |
| `placeholder.html` | Stub pages | — |

## Design system — Studio / sonic

Defined in `static/css/base.css`.

| Token | Value / role |
|-------|----------------|
| Background | Ink charcoal `#0B0D10` / `#12151A` |
| Accent | Teal `#2DD4BF` (CTAs, active nav) |
| Live | Amber `#F5A524` (recording only) |
| Display font | Syne |
| UI font | DM Sans |
| Mono | JetBrains Mono (timestamps, durations) |

Dark is default. Light theme uses the same system (warm gray + teal).

### Component classes

- `.card`, `.card-accent`
- `.btn`, `.btn-primary`, `.btn-secondary`, `.btn-ghost`, `.btn-danger`, `.btn-live`, `.btn-sm`
- `.badge`, `.badge-cyan`, `.badge-live`, `.badge-muted`
- `.session-strip`, `.session-chip` — active jobs
- `.empty-state`
- `.archive-row` — history lists
- `.segment-row` — transcript reader (`.active`, `.editing`, search highlights)
- `.player-bar` — synced media controls on result

## JavaScript

- `theme.js` — dark/light toggle + SVG icons
- `shell.js` — mobile sidebar drawer
- `escape.js` — `escapeHtml` for dynamic HTML
- `pages/index.js` — upload + session strip polling
- `pages/result.js` — status poll, synced player, segment edit, in-transcript search (`/` / Space)
- `pages/history.js` — selection, rename, multi-summarize order, history search
- `pages/realtime.js` — SocketIO + MediaRecorder (+ archive blob on save)
- `pages/summary_result.js` — summary poll + markdown render

## Branding

- Name: **Sonus**
- Direction: Studio / sonic audio tool (not generic AI dashboard)
- Logo: waveform mark in teal (SVG)
