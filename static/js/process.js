// Handles file processing and reset

async function processFiles() {
  const btn   = document.getElementById('process-btn');
  const label = document.getElementById('btn-label');
  btn.classList.add('loading');
  btn.disabled = true;
  label.textContent = 'Processing…';

  try {
    const res  = await fetch('/process', { method: 'POST' });
    const data = await res.json();
    if (data.error) { alert('Error: ' + data.error); return; }
    showResults(data.results);
  } catch (e) {
    alert('Unexpected error: ' + e.message);
  } finally {
    btn.classList.remove('loading');
    btn.disabled = state.exam.length === 0;
    label.textContent = '⚡ Process Files';
  }
}

async function resetAll() {
  if (!confirm('Clear all uploaded files and results?')) return;
  await fetch('/clear', { method: 'POST' });
  state.exam = []; state.tags = []; state.answer = [];
  ['exam', 'tags', 'answer'].forEach(renderList);
  syncBtn();
document.getElementById('results-section').style.display = 'none';
}
