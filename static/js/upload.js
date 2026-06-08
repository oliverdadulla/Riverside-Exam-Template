// Handles all file uploading, drag & drop, and file list rendering

function syncBtn() {
  document.getElementById('process-btn').disabled = state.exam.length === 0;
}

function renderList(type) {
  const el  = document.getElementById(`fl-${type}`);
  const arr = state[type];
  if (!arr.length) {
    el.innerHTML = '<div class="empty-note">No files uploaded</div>';
    return;
  }
  el.innerHTML = arr.map(f => `
    <div class="file-item">
      <div class="file-info">
        <div class="file-name" title="${f.filename}">📄 ${f.filename}</div>
        <div class="file-base">base: <strong>${f.base}</strong></div>
      </div>
      <button class="rm-btn" onclick="removeFile('${type}','${f.filename}')" title="Remove">✕</button>
    </div>`).join('');
}

async function handleFiles(type, files) {
  const valid = Array.from(files).filter(
    f => f.name.endsWith('.xlsx') && !f.name.startsWith('~$')
  );
  if (!valid.length) return;

  const fd = new FormData();
  fd.append('type', type);
  valid.forEach(f => fd.append('files', f));

  const res  = await fetch('/upload', { method: 'POST', body: fd });
  const data = await res.json();
  if (!data.uploaded) return;

  data.uploaded.forEach(f => {
    if (!state[type].find(x => x.filename === f.filename)) state[type].push(f);
  });
  renderList(type);
  syncBtn();
}

async function removeFile(type, filename) {
  await fetch(`/remove/${type}/${encodeURIComponent(filename)}`, { method: 'DELETE' });
  state[type] = state[type].filter(f => f.filename !== filename);
  renderList(type);
  syncBtn();
}

// ── Individual drop zones ──────────────────────────────
['exam', 'tags', 'answer'].forEach(t => {
  const z = document.getElementById(`dz-${t}`);
  z.addEventListener('dragover',  e => { e.preventDefault(); z.classList.add('drag-over'); });
  z.addEventListener('dragleave', () => z.classList.remove('drag-over'));
  z.addEventListener('drop', e => {
    e.preventDefault();
    z.classList.remove('drag-over');
    handleFiles(t, e.dataTransfer.files);
  });
});
