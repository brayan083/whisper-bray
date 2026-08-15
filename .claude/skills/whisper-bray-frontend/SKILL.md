---
name: whisper-bray-frontend
description: >
  Design system and frontend development guide for the Sonus Flask transcription app.
  USE THIS SKILL whenever the user asks to change, improve, add, or redesign any UI element,
  template, page, component, color, style, or visual aspect of the Sonus / Whisper Bray app.
  Trigger on prompts like: "cambia el diseño", "mejora la UI", "agrega un componente",
  "nueva pantalla", "actualiza los colores", "hazlo más moderno", or any request that involves
  touching app/templates/ or visual/CSS changes in this project.
---

# Sonus — Frontend Design System (Studio / sonic)

## Project context

Flask app that transcribes audio/video using Whisper. Templates are Jinja2 in `app/templates/`, all extending `base.html`. No build step / no CSS frameworks.

- Shared tokens + components: `app/static/css/base.css`
- Page styles: `app/static/css/pages/*.css`
- Shell scripts: `theme.js`, `escape.js`, `shell.js`

**Rule: design-system changes go in `base.css` / `base.html`. Page-specific styles go in `css/pages/`.**

Direction: **Studio / sonic** — ink charcoal tool for audio, not a generic purple AI dashboard.

---

## Color palette

```css
:root, [data-theme="dark"] {
  --bg: #0B0D10;
  --sidebar: #0E1116;
  --surface: #12151A;
  --surface2: #1A1E26;
  --border: #2A303C;
  --border-subtle: #1C2129;

  --accent: #2DD4BF;          /* teal — primary CTA / active nav */
  --accent-hover: #14B8A6;
  --accent-glow: rgba(45, 212, 191, 0.18);
  --accent-ink: #0B0D10;      /* text on primary buttons */

  --live: #F5A524;            /* amber — recording / live only */
  --live-dim: rgba(245, 165, 36, 0.15);

  --green: #34D399;
  --red: #F87171;
  --text: #E8EAED;
  --text-dim: #9AA3B2;
  --muted: #5C6570;

  --font-display: 'Syne', system-ui, sans-serif;
  --font-ui: 'DM Sans', system-ui, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, monospace;
}
```

Light theme keeps the same roles (warm gray + teal). Do **not** reintroduce violet/fuchsia as primary accents.

### Color usage

- Primary actions / active nav: `--accent` (teal)
- Timestamps / mono meta: `--font-mono` + `--text-dim` or `--accent`
- Recording / live: `--live` (amber) only
- Never more than two accent hues on one screen

---

## Typography

| Use | Font | Notes |
|-----|------|-------|
| Brand / page titles | Syne (`--font-display`) | letter-spacing slightly tight |
| UI body / controls | DM Sans (`--font-ui`) | default on `body` |
| Timestamps / duration | JetBrains Mono (`--font-mono`) | tabular |

---

## Shell

- Rail sidebar (~200px) with SVG stroke icons (no emoji nav)
- Mobile: hamburger + drawer (`shell.js`) under 768px
- Topbar: title + theme toggle (moon/sun SVGs)
- Content enter: short fade/slide; respect `prefers-reduced-motion`

---

## Components

Prefer existing classes:

```html
<button class="btn btn-primary">Transcribir</button>
<button class="btn btn-ghost">Cancelar</button>
<button class="btn btn-live">Grabar</button>
<div class="card">…</div>
<span class="badge badge-cyan">Gemini</span>
<span class="badge badge-live">Live</span>
```

History rows use `.archive-row`. Transcript reading uses `.segment-row` (time mono + text). Active jobs use `.session-strip` / `.session-chip`.

---

## Page patterns

1. **Transcribir** — Dominant dropzone; options in collapsible panel; single primary CTA
2. **Result** — Processing centered; done = sticky header + segment reader (not dense table)
3. **Realtime** — Studio mic + amber live pulse; transcript stream beside/below
4. **Histories** — Archive list, bulk bar, empty states with one CTA
5. **Summaries** — Single-column document form; result as typed article
6. **Settings** — Section cards with clear labels

---

## Do / Don’t

**Do**
- Use CSS variables; keep SVG icons
- Escape user strings with `escapeHtml` before `innerHTML`
- Preserve JS hook IDs (`#fileInput`, `#tbody`, `.row-check`, etc.)

**Don’t**
- Bring back Inter + violet/fuchsia as the brand look
- Spam emoji in nav/CTAs
- Add multi-layer glow / oversized pills for decoration
- Break polling / SocketIO contracts when restyling
