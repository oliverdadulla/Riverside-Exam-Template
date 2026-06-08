// Handles bulk file upload — auto-sorts files by filename suffix

const SUFFIX_MAP = {
  _exam_template:  'exam',
  _examtemplate:   'exam',
  _tags:           'tags',
  _correct_answer: 'answer',
  _correctanswer:  'answer',
};

function detectType(filename) {
  const s = filename.toLowerCase().replace('.xlsx', '');
  for (const [suffix, type] of Object.entries(SUFFIX_MAP)) {
    if (s.endsWith(suffix)) return type;
  }
  return null;
}

async function handleBulk(files) {
  const valid = Array.from(files).filter(
    f => f.name.endsWith('.xlsx') && !f.name.startsWith('~$')
  );
  if (!valid.length) return;

  const groups = { exam: [], tags: [], answer: [], unknown: [] };
  valid.forEach(f => {
    const t = detectType(f.name);
    (t ? groups[t] : groups.unknown).push(f);
  });

  await Promise.all(['exam', 'tags', 'answer'].map(async type => {
    if (!groups[type].length) return;
    const fd = new FormData();
    fd.append('type', type);
    groups[type].forEach(f => fd.append('files', f));
    const res  = await fetch('/upload', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.uploaded) {
      data.uploaded.forEach(f => {
        if (!state[type].find(x => x.filename === f.filename)) state[type].push(f);
      });
    }
  }));

  ['exam', 'tags', 'answer'].forEach(renderList);
  syncBtn();

  const sorted = valid.length - groups.unknown.length;
  const countEl = document.getElementById('bulk-count');
  countEl.style.display = 'block';
  countEl.textContent = `${sorted} file${sorted !== 1 ? 's' : ''} sorted`;

  if (groups.unknown.length) {
    alert(
      `⚠️ ${groups.unknown.length} file(s) could not be auto-sorted (no recognized suffix):\n\n` +
      groups.unknown.map(f => f.name).join('\n') +
      `\n\nPlease upload them manually into the correct section.`
    );
  }
}

// ── Bulk drop zone events ──────────────────────────────
const bulkZone = document.getElementById('bulk-zone');
bulkZone.addEventListener('dragover',  e => { e.preventDefault(); bulkZone.classList.add('drag-over'); });
bulkZone.addEventListener('dragleave', () => bulkZone.classList.remove('drag-over'));
bulkZone.addEventListener('drop', e => {
  e.preventDefault();
  bulkZone.classList.remove('drag-over');
  handleBulk(e.dataTransfer.files);
});
