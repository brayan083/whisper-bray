const fileInput = document.getElementById('fileInput');
const fileInfo  = document.getElementById('fileInfo');
const submitBtn = document.getElementById('submitBtn');
const dropArea  = document.getElementById('dropArea');
const form      = document.getElementById('uploadForm');

function formatBytes(b) {
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + ' KB';
  return (b / (1024 * 1024)).toFixed(1) + ' MB';
}

fileInput.addEventListener('change', () => {
  const f = fileInput.files[0];
  if (f) {
    fileInfo.textContent = `${f.name}  ·  ${formatBytes(f.size)}`;
    fileInfo.classList.add('visible');
    submitBtn.disabled = false;
  }
});

dropArea.addEventListener('dragover', (e) => { e.preventDefault(); dropArea.classList.add('dragover'); });
dropArea.addEventListener('dragleave', () => dropArea.classList.remove('dragover'));
dropArea.addEventListener('drop', (e) => {
  e.preventDefault();
  dropArea.classList.remove('dragover');
  if (e.dataTransfer.files.length) {
    fileInput.files = e.dataTransfer.files;
    fileInput.dispatchEvent(new Event('change'));
  }
});

const modelSelect = document.querySelector('select[name="model"]');
const deviceLabel = document.getElementById('deviceLabel');
if (modelSelect && deviceLabel) {
  const syncDevice = () => {
    deviceLabel.textContent = modelSelect.value === 'whisper-api' ? 'OpenAI Cloud' : 'CPU';
  };
  modelSelect.addEventListener('change', syncDevice);
  syncDevice();
}

form.addEventListener('submit', () => {
  submitBtn.disabled = true;
  submitBtn.textContent = 'Subiendo…';
  if (window.startJobPolling) window.startJobPolling();
});

(function pollActiveJobs() {
  const banner = document.getElementById('activeJobsBanner');
  let intervalId = null;

  async function check() {
    try {
      const res = await fetch('/active-jobs');
      const active = await res.json();
      if (active.length > 0) {
        const chips = active.map(j => {
          const name = escapeHtml(j.filename || 'archivo');
          const pct = j.progress > 0
            ? `<span class="pct">${j.progress}%</span>`
            : '';
          const jobId = encodeURIComponent(j.job_id);
          return `<a class="session-chip" href="/result/${jobId}">${name}${pct}</a>`;
        }).join('');
        banner.innerHTML = `<span class="session-strip-label">En curso</span>${chips}`;
        banner.className = 'session-strip';
        banner.hidden = false;
        startPolling();
      } else {
        banner.hidden = true;
        stopPolling();
      }
    } catch (e) {}
  }

  function startPolling() {
    if (!intervalId) intervalId = setInterval(check, 2000);
  }
  function stopPolling() {
    if (intervalId) { clearInterval(intervalId); intervalId = null; }
  }

  window.startJobPolling = () => { check(); startPolling(); };
  check();
})();
