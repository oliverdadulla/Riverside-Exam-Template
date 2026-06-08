// Handles rendering of processing results

function showResults(results) {
  const section = document.getElementById('results-section');
  const grid    = document.getElementById('results-grid');
  section.style.display = 'block';
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });

  grid.innerHTML = results.map(r => {
    const isErr   = r.status === 'error';
    const hasWarn = r.warnings && r.warnings.length;
    const cls     = isErr ? 'error' : hasWarn ? 'warn' : '';

    const badges = [
      `<span class="badge blue">${r.rows} rows</span>`,
      r.tags    ? `<span class="badge purple">🏷️ Tags ✓</span>`   : `<span class="badge amber">🏷️ No Tags</span>`,
      r.answers ? `<span class="badge green">✅ Answers ✓</span>` : `<span class="badge amber">No Answers</span>`,
      isErr     ? `<span class="badge red">Error</span>`          : `<span class="badge green">Done ✓</span>`,
    ].join('');

    const warns = hasWarn
      ? `<div class="warn-list">${r.warnings.map(w => `<div class="warn-item">⚠️ ${w}</div>`).join('')}</div>`
      : '';

    const errMsg = isErr ? `<div class="err-msg">❌ ${r.error}</div>` : '';

    const dlBtn = r.output
      ? `<a class="dl-btn" href="/download/${encodeURIComponent(r.output)}">⬇ ${r.output}</a>`
      : '';

    return `
      <div class="result-card ${cls}">
        <div class="result-name">${r.base}</div>
        <div class="badges">${badges}</div>
        ${warns}${errMsg}${dlBtn}
      </div>`;
  }).join('');
}
