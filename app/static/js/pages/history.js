const checkAll = document.getElementById('checkAll');
const bulkBar = document.getElementById('bulkBar');
const selectedCount = document.getElementById('selectedCount');
const historyBody = document.getElementById('historyBody');

if (!historyBody || !bulkBar) {
  // Empty state — no interactive archive
} else {

function getRows() {
  return [...document.querySelectorAll('#historyBody .archive-row, #historyBody tr')];
}

function getChecked() {
  return [...document.querySelectorAll('.row-check:checked')];
}

function updateBulkBar() {
  const checked = getChecked();
  const rows = getRows();
  selectedCount.textContent = checked.length;
  bulkBar.classList.toggle('visible', checked.length > 0);
  rows.forEach(row => {
    const cb = row.querySelector('.row-check');
    row.classList.toggle('selected', cb && cb.checked);
  });
  if (checkAll) {
    checkAll.indeterminate = checked.length > 0 && checked.length < document.querySelectorAll('.row-check').length;
    checkAll.checked = checked.length === document.querySelectorAll('.row-check').length && checked.length > 0;
  }

  const btn = document.getElementById('btnSummarize');
  if (btn) {
    const show = checked.length >= 1 && checked.length <= 5;
    btn.hidden = !show;
    btn.style.display = show ? '' : 'none';
  }
}

if (checkAll) {
  checkAll.addEventListener('change', () => {
    document.querySelectorAll('.row-check').forEach(cb => { cb.checked = checkAll.checked; });
    updateBulkBar();
  });
}

historyBody.addEventListener('change', e => {
  if (e.target.classList.contains('row-check')) updateBulkBar();
});

function clearSelection() {
  document.querySelectorAll('.row-check').forEach(cb => { cb.checked = false; });
  if (checkAll) checkAll.checked = false;
  updateBulkBar();
}

function openDeleteModal() {
  const n = getChecked().length;
  document.querySelector('#deleteModalText strong').textContent = n;
  document.getElementById('deleteModal').classList.add('visible');
}

function closeDeleteModal() {
  document.getElementById('deleteModal').classList.remove('visible');
}

async function confirmDelete() {
  const ids = getChecked().map(cb => cb.value);
  closeDeleteModal();
  const res = await fetch('/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ job_ids: ids })
  });
  if (res.ok) {
    ids.forEach(id => {
      const row = document.querySelector(`#historyBody [data-job-id="${id}"]`);
      if (row) row.remove();
    });
    clearSelection();
    if (!document.querySelector('#historyBody .archive-row, #historyBody tr')) location.reload();
  }
}

historyBody.addEventListener('dblclick', e => {
  const cell = e.target.closest('.name-cell');
  if (!cell) return;
  const span = cell.querySelector('.name-text');
  const input = cell.querySelector('.name-input');
  span.hidden = true;
  span.style.display = 'none';
  input.hidden = false;
  input.style.display = '';
  input.focus();
  input.select();

  function save() {
    const newName = input.value.trim();
    if (newName && newName !== span.textContent) {
      span.textContent = newName;
      fetch(`/rename/${cell.dataset.jobId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newName })
      });
    }
    input.hidden = true;
    input.style.display = 'none';
    span.hidden = false;
    span.style.display = '';
  }

  input.addEventListener('blur', save, { once: true });
  input.addEventListener('keydown', ev => {
    if (ev.key === 'Enter') { ev.preventDefault(); input.blur(); }
    if (ev.key === 'Escape') { input.value = span.textContent; input.blur(); }
  });
});

const deleteModal = document.getElementById('deleteModal');
if (deleteModal) {
  deleteModal.addEventListener('click', e => {
    if (e.target === e.currentTarget) closeDeleteModal();
  });
}

function goSummarizeMulti() {
  const checked = getChecked();
  if (checked.length === 0 || checked.length > 5) return;

  if (checked.length === 1) {
    window.location.href = '/summarize/' + checked[0].value;
    return;
  }

  const list = document.getElementById('orderList');
  list.innerHTML = '';
  checked.forEach(cb => {
    const row = cb.closest('.archive-row, tr');
    const name = row.querySelector('.name-text').textContent;
    const dateEl = row.querySelector('.archive-meta span') || row.querySelectorAll('td')[2];
    const date = dateEl ? dateEl.textContent.trim() : '';
    const li = document.createElement('li');
    li.dataset.jobId = cb.value;
    li.innerHTML = `
      <span class="drag-handle">⠿</span>
      <span class="order-name">${escapeHtml(name)}</span>
      <span class="order-date">${escapeHtml(date)}</span>
      <div class="order-arrows">
        <button type="button" class="btn-arrow" onclick="moveItem(this,-1)" title="Subir">▲</button>
        <button type="button" class="btn-arrow" onclick="moveItem(this,1)" title="Bajar">▼</button>
      </div>`;
    list.appendChild(li);
  });
  document.getElementById('orderModal').classList.add('visible');
}

function moveItem(btn, dir) {
  const li = btn.closest('li');
  const list = li.parentElement;
  const items = [...list.children];
  const idx = items.indexOf(li);
  const target = idx + dir;
  if (target < 0 || target >= items.length) return;
  if (dir === -1) list.insertBefore(li, items[target]);
  else list.insertBefore(items[target], li);
}

function closeOrderModal() {
  document.getElementById('orderModal').classList.remove('visible');
}

function confirmOrder() {
  const items = [...document.querySelectorAll('#orderList li')];
  const ids = items.map(li => li.dataset.jobId);
  const params = new URLSearchParams();
  ids.forEach(id => params.append('ids', id));
  window.location.href = '/summarize_multi?' + params.toString();
}

document.addEventListener('click', e => {
  const modal = document.getElementById('orderModal');
  if (modal && e.target === modal) closeOrderModal();
});

const historySearch = document.getElementById('historySearch');
const historySearchCount = document.getElementById('historySearchCount');
const historyNoResults = document.getElementById('historyNoResults');
let searchTimer = null;

function applyHistoryFilter(matchIds) {
  const q = (historySearch?.value || '').trim().toLowerCase();
  const rows = getRows();
  let visible = 0;
  rows.forEach(row => {
    const id = row.dataset.jobId;
    const name = (row.querySelector('.name-text')?.textContent || '').toLowerCase();
    const nameHit = !q || name.includes(q);
    const show = !q || nameHit || (matchIds && matchIds.has(id));
    row.hidden = !show;
    if (show) visible++;
  });
  if (historySearchCount) historySearchCount.textContent = q ? String(visible) : '';
  if (historyNoResults) historyNoResults.hidden = visible !== 0;
}

async function runHistorySearch() {
  const q = (historySearch.value || '').trim();
  if (!q) {
    applyHistoryFilter(null);
    return;
  }
  const nameMatches = new Set();
  getRows().forEach(row => {
    const name = (row.querySelector('.name-text')?.textContent || '').toLowerCase();
    if (name.includes(q.toLowerCase())) nameMatches.add(row.dataset.jobId);
  });
  applyHistoryFilter(nameMatches);
  try {
    const res = await fetch('/history/search?q=' + encodeURIComponent(q));
    const data = await res.json();
    const ids = new Set([...(data.job_ids || []), ...nameMatches]);
    applyHistoryFilter(ids);
  } catch (e) {}
}

if (historySearch) {
  historySearch.addEventListener('input', () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(runHistorySearch, 220);
  });
}

window.clearSelection = clearSelection;
window.openDeleteModal = openDeleteModal;
window.closeDeleteModal = closeDeleteModal;
window.confirmDelete = confirmDelete;
window.goSummarizeMulti = goSummarizeMulti;
window.moveItem = moveItem;
window.closeOrderModal = closeOrderModal;
window.confirmOrder = confirmOrder;

}
