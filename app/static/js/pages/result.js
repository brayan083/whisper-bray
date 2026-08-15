const jobId = document.currentScript.dataset.jobId;

const VIDEO_EXTS = new Set(['.mp4', '.mov', '.mkv', '.webm']);

function fmt(sec) {
  const h = Math.floor(sec / 3600).toString().padStart(2, '0');
  const m = Math.floor((sec % 3600) / 60).toString().padStart(2, '0');
  const s = Math.floor(sec % 60).toString().padStart(2, '0');
  return `${h}:${m}:${s}`;
}

const progressTrack = document.getElementById('progressTrack');
const progressFill  = document.getElementById('progressFill');
const progressPct   = document.getElementById('progressPct');
const progressLabel = document.getElementById('progressLabel');
const tbody         = document.getElementById('tbody');
const processingEl  = document.getElementById('processing');
const resultEl      = document.getElementById('result');
const mediaEl       = document.getElementById('mediaEl');
const playerBar     = document.getElementById('playerBar');
const playerEmpty   = document.getElementById('playerEmpty');
const playBtn       = document.getElementById('playBtn');
const seekBar       = document.getElementById('seekBar');
const playerTime    = document.getElementById('playerTime');
const playerDuration = document.getElementById('playerDuration');
const transcriptSearch = document.getElementById('transcriptSearch');
const searchCount   = document.getElementById('searchCount');

let segmentsData = [];
let mediaReady = false;
let matchIndexes = [];
let matchCursor = -1;
let activeIndex = -1;

function showError(msg) {
  processingEl.style.display = 'none';
  const err = document.getElementById('error');
  err.hidden = false;
  err.innerHTML = '';
  const card = document.createElement('div');
  card.className = 'card';
  const p = document.createElement('p');
  p.textContent = `Error: ${msg}`;
  card.appendChild(p);
  const a = document.createElement('a');
  a.href = '/';
  a.className = 'btn btn-primary';
  a.textContent = 'Nueva transcripción';
  card.appendChild(a);
  err.appendChild(card);
}

function setupPlayer(data) {
  playerBar.hidden = false;
  const ext = (data.media_ext || '').toLowerCase();
  const mediaUrl = `/media/${jobId}`;

  const isVideo = VIDEO_EXTS.has(ext);
  playerBar.classList.toggle('is-video', isVideo);
  mediaEl.src = mediaUrl;

  const onReady = () => {
    mediaReady = true;
    playerEmpty.hidden = true;
    playBtn.disabled = false;
    seekBar.disabled = false;
  };
  const onFail = () => {
    mediaReady = false;
    playerEmpty.hidden = false;
    playBtn.disabled = true;
    seekBar.disabled = true;
  };

  mediaEl.addEventListener('loadedmetadata', onReady, { once: true });
  mediaEl.addEventListener('error', onFail, { once: true });
}

function syncActiveSegment() {
  if (!mediaReady) return;
  const t = mediaEl.currentTime;
  let idx = -1;
  for (let i = 0; i < segmentsData.length; i++) {
    const seg = segmentsData[i];
    if (t >= seg.start && t < (seg.end || seg.start + 0.01)) {
      idx = i;
      break;
    }
    if (t >= seg.start) idx = i;
  }
  if (idx === activeIndex) return;
  if (activeIndex >= 0) {
    const prev = tbody.children[activeIndex];
    if (prev) prev.classList.remove('active');
  }
  activeIndex = idx;
  if (idx >= 0) {
    const row = tbody.children[idx];
    if (row && !row.classList.contains('hidden-by-search')) {
      row.classList.add('active');
      row.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
  }
}

function seekTo(sec) {
  if (!mediaReady) return;
  mediaEl.currentTime = sec;
  mediaEl.play().catch(() => {});
  playBtn.textContent = 'Pause';
}

function renderSegmentText(text, query) {
  if (!query) return escapeHtml(text);
  const q = query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp(`(${q})`, 'gi');
  return escapeHtml(text).replace(re, '<mark>$1</mark>');
}

function applySearch() {
  const q = (transcriptSearch.value || '').trim();
  matchIndexes = [];
  const rows = [...tbody.children];
  rows.forEach((row, i) => {
    const seg = segmentsData[i];
    const text = seg?.text || '';
    const hit = !q || text.toLowerCase().includes(q.toLowerCase());
    row.classList.toggle('hidden-by-search', q && !hit);
    const textEl = row.querySelector('.segment-text');
    if (textEl && !row.classList.contains('editing')) {
      textEl.innerHTML = renderSegmentText(text, hit && q ? q : '');
    }
    if (q && hit) matchIndexes.push(i);
  });
  if (!q) {
    searchCount.textContent = '';
    matchCursor = -1;
  } else {
    searchCount.textContent = matchIndexes.length ? `1/${matchIndexes.length}` : '0';
    matchCursor = matchIndexes.length ? 0 : -1;
    if (matchCursor >= 0) focusMatch(0);
  }
}

function focusMatch(offset) {
  if (!matchIndexes.length) return;
  matchCursor = (matchCursor + offset + matchIndexes.length) % matchIndexes.length;
  searchCount.textContent = `${matchCursor + 1}/${matchIndexes.length}`;
  const row = tbody.children[matchIndexes[matchCursor]];
  if (row) row.scrollIntoView({ block: 'center', behavior: 'smooth' });
}

function startEdit(row, index) {
  if (row.classList.contains('editing')) return;
  const textEl = row.querySelector('.segment-text');
  const original = segmentsData[index].text;
  row.classList.add('editing');
  const ta = document.createElement('textarea');
  ta.className = 'segment-edit';
  ta.value = original;
  textEl.replaceWith(ta);
  ta.focus();
  ta.setSelectionRange(ta.value.length, ta.value.length);

  function cancel() {
    row.classList.remove('editing');
    const restored = document.createElement('div');
    restored.className = 'segment-text';
    restored.innerHTML = renderSegmentText(original, transcriptSearch.value.trim());
    restored.addEventListener('dblclick', () => startEdit(row, index));
    ta.replaceWith(restored);
  }

  async function save() {
    const next = ta.value.trim();
    if (!next || next === original) {
      cancel();
      return;
    }
    ta.disabled = true;
    try {
      const res = await fetch(`/transcript/${jobId}/segment`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ index, text: next }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error('save failed');
      segmentsData[index].text = data.text;
      row.classList.remove('editing');
      row.classList.add('saved-flash');
      setTimeout(() => row.classList.remove('saved-flash'), 600);
      const restored = document.createElement('div');
      restored.className = 'segment-text';
      restored.innerHTML = renderSegmentText(data.text, transcriptSearch.value.trim());
      restored.addEventListener('dblclick', () => startEdit(row, index));
      ta.replaceWith(restored);
    } catch (e) {
      ta.disabled = false;
      alert('No se pudo guardar el segmento.');
    }
  }

  ta.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { e.preventDefault(); cancel(); }
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); save(); }
  });
  ta.addEventListener('blur', () => {
    // small delay so Enter handler can run first
    setTimeout(() => {
      if (row.classList.contains('editing')) save();
    }, 120);
  });
}

function showResult(data) {
  segmentsData = data.segments || [];
  const duracion = data.duration_sec || 0;
  const filename = data.filename || '';
  const model = data.model || '';

  document.getElementById('stats').innerHTML = `
    ${filename ? `<h2 class="result-title">${escapeHtml(filename)}</h2>` : ''}
    <div class="stat-cards">
      <div class="stat-card">
        <span class="stat-label">Segmentos</span>
        <span class="stat-value">${segmentsData.length}</span>
      </div>
      <div class="stat-card">
        <span class="stat-label">Duración</span>
        <span class="stat-value">${fmt(duracion)}</span>
      </div>
      ${model ? `<div class="stat-card">
        <span class="stat-label">Modelo</span>
        <span class="stat-value">${escapeHtml(model)}</span>
      </div>` : ''}
    </div>
  `;

  tbody.innerHTML = '';
  segmentsData.forEach((seg, i) => {
    const row = document.createElement('div');
    row.className = 'segment-row';
    row.dataset.index = String(i);
    row.setAttribute('role', 'listitem');
    row.innerHTML = `
      <div class="segment-time" title="Ir a este momento">${fmt(seg.start)}<br>${fmt(seg.end)}</div>
      <div class="segment-text">${escapeHtml(seg.text)}</div>
    `;
    row.querySelector('.segment-time').addEventListener('click', () => seekTo(seg.start || 0));
    row.querySelector('.segment-text').addEventListener('dblclick', () => startEdit(row, i));
    tbody.appendChild(row);
  });

  setupPlayer(data);

  processingEl.style.display = 'none';
  resultEl.hidden = false;
  resultEl.classList.add('is-visible');
  resultEl.style.display = 'flex';
}

async function cancelJob() {
  const btn = document.getElementById('cancelBtn');
  btn.disabled = true;
  btn.textContent = 'Cancelando…';
  try {
    await fetch(`/cancel/${jobId}`, { method: 'POST' });
  } catch (e) {}
}

async function tryLoadResult() {
  try {
    const dataRes = await fetch(`/download/${jobId}?format=json`);
    if (dataRes.ok) {
      const data = await dataRes.json();
      if (data.segments) {
        showResult(data);
        return true;
      }
    }
  } catch (e) {}
  return false;
}

async function checkStatus() {
  const res = await fetch(`/status/${jobId}`);
  const d = await res.json();

  if (d.status === 'done' || d.status === 'not_found') {
    if (await tryLoadResult()) return true;
    if (d.status === 'not_found') {
      showError('Transcripción no encontrada.');
      return true;
    }
  }

  if (d.status === 'cancelled') {
    processingEl.style.display = 'none';
    const err = document.getElementById('error');
    err.hidden = false;
    err.innerHTML = '';
    const card = document.createElement('div');
    card.className = 'card';
    const p = document.createElement('p');
    p.textContent = 'Transcripción cancelada';
    card.appendChild(p);
    const a = document.createElement('a');
    a.href = '/';
    a.className = 'btn btn-primary';
    a.textContent = 'Nueva transcripción';
    card.appendChild(a);
    err.appendChild(card);
    return true;
  }

  if (d.status === 'error' || (typeof d.status === 'string' && d.status.startsWith('error'))) {
    const detail = d.status.startsWith('error:') || d.status.startsWith('error ')
      ? d.status.replace(/^error:\s*/, '')
      : 'Error al procesar la transcripción.';
    showError(detail);
    return true;
  }

  if (d.progress > 0) {
    progressTrack.classList.remove('indeterminate');
    progressFill.style.width = d.progress + '%';
    progressPct.textContent = d.progress + '%';
    progressLabel.textContent = `Transcribiendo… ${d.progress}%`;
  }
  return false;
}

// Player events
playBtn.addEventListener('click', () => {
  if (!mediaReady) return;
  if (mediaEl.paused) {
    mediaEl.play().catch(() => {});
    playBtn.textContent = 'Pause';
  } else {
    mediaEl.pause();
    playBtn.textContent = 'Play';
  }
});

mediaEl.addEventListener('loadedmetadata', () => {
  seekBar.max = mediaEl.duration || 0;
  playerDuration.textContent = fmt(mediaEl.duration || 0);
});
mediaEl.addEventListener('timeupdate', () => {
  playerTime.textContent = fmt(mediaEl.currentTime || 0);
  if (!seekBar.matches(':active')) {
    seekBar.value = mediaEl.currentTime || 0;
  }
  syncActiveSegment();
});
mediaEl.addEventListener('play', () => { playBtn.textContent = 'Pause'; });
mediaEl.addEventListener('pause', () => { playBtn.textContent = 'Play'; });
seekBar.addEventListener('input', () => {
  if (!mediaReady) return;
  mediaEl.currentTime = Number(seekBar.value);
});

transcriptSearch.addEventListener('input', applySearch);
transcriptSearch.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    e.preventDefault();
    focusMatch(e.shiftKey ? -1 : 1);
  }
});

document.addEventListener('keydown', (e) => {
  const tag = (e.target && e.target.tagName) || '';
  if (tag === 'INPUT' || tag === 'TEXTAREA' || e.target.isContentEditable) {
    return;
  }
  if (e.key === '/' ) {
    e.preventDefault();
    transcriptSearch.focus();
    transcriptSearch.select();
  }
  if (e.code === 'Space' && mediaReady) {
    e.preventDefault();
    playBtn.click();
  }
});

(async function init() {
  try {
    if (await checkStatus()) return;
  } catch (e) {}
  const pollTimer = setInterval(async () => {
    try {
      if (await checkStatus()) clearInterval(pollTimer);
    } catch (e) {}
  }, 1500);
})();
