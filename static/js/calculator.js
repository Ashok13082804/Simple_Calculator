/**
 * calculator.js — Main calculator logic for all modes
 */

// ── State ─────────────────────────────────────────────────────────────────────
let currentMode = 'basic';
let currentExpr = '';
let lastResult  = '';
let statsChartInstance = null;
let pctType = 'percent_of';

// ── Mode Switching ────────────────────────────────────────────────────────────
function switchMode(mode) {
  currentMode = mode;
  document.querySelectorAll('.mode-tab').forEach(t => t.classList.toggle('active', t.dataset.mode === mode));
  document.querySelectorAll('.calc-panel').forEach(p => p.classList.remove('active'));
  const panel = document.getElementById(`panel-${mode}`);
  if (panel) panel.classList.add('active');

  // Scientific row visibility
  const sciRow = document.getElementById('sciRow');
  if (sciRow) sciRow.style.display = ['scientific', 'symbolic', 'complex'].includes(mode) ? 'flex' : 'none';
}

document.querySelectorAll('.mode-tab').forEach(tab => {
  tab.addEventListener('click', () => switchMode(tab.dataset.mode));
});

// ── Basic Calculator Input ────────────────────────────────────────────────────
function insertChar(ch) {
  currentExpr += ch;
  updateDisplay();
}

function insertFunc(fn) {
  currentExpr += fn;
  updateDisplay();
}

function delChar() {
  currentExpr = currentExpr.slice(0, -1);
  updateDisplay();
}

function clearCalc() {
  currentExpr = '';
  lastResult = '';
  document.getElementById('displayExpr').textContent = '0';
  document.getElementById('displayResult').textContent = '';
  document.getElementById('displayResult').className = 'display-result';
}

function updateDisplay() {
  const expr = document.getElementById('displayExpr');
  expr.textContent = currentExpr || '0';
}

// ── Keyboard Input ────────────────────────────────────────────────────────────
document.addEventListener('keydown', e => {
  if (!['basic','scientific','symbolic','complex'].includes(currentMode)) return;
  const panel = document.getElementById(`panel-${currentMode}`);
  if (!panel || !panel.classList.contains('active')) return;

  // Don't capture when focused on AI chat / other inputs
  if (['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)) return;

  if (/^[0-9+\-*/.()%]$/.test(e.key)) { e.preventDefault(); insertChar(e.key); }
  else if (e.key === 'Enter' || e.key === '=') { e.preventDefault(); calculate(); }
  else if (e.key === 'Backspace') { e.preventDefault(); delChar(); }
  else if (e.key === 'Escape') { e.preventDefault(); clearCalc(); }
  else if (e.key === '^') { e.preventDefault(); insertChar('**'); }
});

// ── Main Calculate ────────────────────────────────────────────────────────────
async function calculate() {
  if (!currentExpr.trim()) return;
  const resultEl = document.getElementById('displayResult');
  resultEl.textContent = '…';
  resultEl.className = 'display-result';

  try {
    const res = await apiFetch('/api/calculate', {
      method: 'POST',
      body: JSON.stringify({ expression: currentExpr, mode: currentMode })
    });
    const data = await res.json();

    if (data.success) {
      lastResult = data.result;
      resultEl.textContent = '= ' + data.result;
      resultEl.className = 'display-result';
      showResultBox(data);
      loadFormulas(currentExpr);
    } else {
      resultEl.textContent = '⚠ ' + (data.error || 'Error');
      resultEl.className = 'display-result error';
    }
  } catch (err) {
    resultEl.textContent = '⚠ Network error';
    resultEl.className = 'display-result error';
  }
}

// ── Show Result Box ───────────────────────────────────────────────────────────
function showResultBox(data) {
  // Find any visible result box in active panel
  const box = document.querySelector('.calc-panel.active .result-box');
  if (!box) return;

  let html = `<div class="result-value">${escapeHtml(data.result)}</div>`;

  if (data.exact && data.exact !== data.result) {
    html += `<div style="font-size:0.82rem;color:var(--text-secondary);margin-bottom:0.5rem">Exact: ${escapeHtml(data.exact)}</div>`;
  }

  if (data.steps && data.steps.length) {
    html += `<div class="result-steps">`;
    data.steps.forEach(s => {
      html += `<div class="step-item">
        <div class="step-num">${s.step}</div>
        <div class="step-desc">${escapeHtml(s.desc)}</div>
        ${s.value ? `<div class="step-val">${escapeHtml(s.value)}</div>` : ''}
      </div>`;
    });
    html += `</div>`;
  }

  // Special fields for symbolic mode
  if (data.type === 'symbolic') {
    const extras = [
      { label: 'Simplified', val: data.simplified },
      { label: 'Expanded',   val: data.expanded },
      { label: 'Factored',   val: data.factored },
      { label: 'Derivative', val: data.derivative },
      { label: 'Integral',   val: data.integral },
    ];
    html += `<div class="result-steps">`;
    extras.filter(e => e.val).forEach(e => {
      html += `<div class="step-item"><div class="step-desc">${e.label}</div><div class="step-val" style="font-family:var(--font-mono)">${escapeHtml(e.val)}</div></div>`;
    });
    html += `</div>`;
  }

  // Complex mode extras
  if (data.type === 'complex') {
    html += `<div class="result-steps">
      <div class="step-item"><div class="step-desc">Polar</div><div class="step-val">${escapeHtml(data.polar || '')}</div></div>
      <div class="step-item"><div class="step-desc">Conjugate</div><div class="step-val">${escapeHtml(data.conjugate || '')}</div></div>
    </div>`;
  }

  box.innerHTML = html;
  box.classList.add('visible');
}

// ── AI Explain ────────────────────────────────────────────────────────────────
async function showAIExplain() {
  if (!currentExpr) { toast('Enter an expression first', 'warning'); return; }
  switchAITab('explain', document.querySelector('.ai-tab'));
  const container = document.getElementById('explainContent');
  container.innerHTML = '<div class="loading-spinner"></div>';

  try {
    const res = await apiFetch('/api/ai/explain', {
      method: 'POST',
      body: JSON.stringify({ expression: currentExpr, result: lastResult, mode: currentMode })
    });
    const data = await res.json();

    let html = `<div class="explain-card">
      <div class="explain-title">🔍 Explanation</div>
      <div class="explain-text">${escapeHtml(data.explanation || '').replace(/\n/g, '<br/>')}</div>`;

    if (data.steps?.length) {
      html += `<div class="explain-steps">`;
      data.steps.forEach(s => {
        html += `<div class="step-item">
          <div class="step-num">${s.step}</div>
          <div class="step-desc">${escapeHtml(s.desc)}</div>
          ${s.value ? `<div class="step-val">${escapeHtml(s.value)}</div>` : ''}
        </div>`;
      });
      html += `</div>`;
    }

    if (data.tips?.length) {
      html += `<div style="margin-top:1rem;"><div class="explain-title">💡 Tips</div>`;
      data.tips.forEach(t => html += `<div class="explain-text">• ${escapeHtml(t)}</div>`);
      html += `</div>`;
    }

    html += `<div style="font-size:0.7rem;color:var(--text-muted);margin-top:0.75rem;">
      Powered by: ${data.llm_used ? 'Ollama LLM' : 'SymPy engine'}</div></div>`;
    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = `<div class="empty-state"><p>Failed to get explanation.</p></div>`;
  }
}

// ── Add to Favorites ──────────────────────────────────────────────────────────
async function addToFavorites() {
  if (!currentExpr || !lastResult) { toast('Calculate something first', 'warning'); return; }
  const name = prompt('Name this favorite:', currentExpr.slice(0, 40));
  if (!name) return;

  const res = await apiFetch('/api/favorites', {
    method: 'POST',
    body: JSON.stringify({ name, expression: currentExpr, result: lastResult })
  });
  const data = await res.json();
  if (data.success) toast('Added to favorites ⭐', 'success');
  else toast(data.error || 'Failed', 'error');
}

// ── Copy Result ───────────────────────────────────────────────────────────────
function copyResult() {
  if (lastResult) copyToClipboard(lastResult);
  else copyToClipboard(document.getElementById('displayResult').textContent);
}

// ── Equation Solver ───────────────────────────────────────────────────────────
async function solveEquation() {
  const equation  = document.getElementById('equationInput').value.trim();
  const type      = document.getElementById('equationType').value;
  const vars      = document.getElementById('equationVars').value.split(',').map(v => v.trim()).filter(Boolean);
  const resultBox = document.getElementById('equationResult');

  if (!equation) { toast('Enter an equation', 'warning'); return; }
  resultBox.innerHTML = '<div class="loading-spinner"></div>'; resultBox.classList.add('visible');

  try {
    const res = await apiFetch('/api/solve', {
      method: 'POST',
      body: JSON.stringify({ equation, type, variables: vars })
    });
    const data = await res.json();

    if (data.success) {
      let html = `<div class="result-value">${data.solutions.map(s => escapeHtml(s)).join(', ')}</div>`;
      if (data.steps?.length) {
        html += `<div class="result-steps">`;
        data.steps.forEach(s => {
          html += `<div class="step-item">
            <div class="step-num">${s.step}</div>
            <div class="step-desc">${escapeHtml(s.desc)}</div>
            ${s.value ? `<div class="step-val">${escapeHtml(s.value)}</div>` : ''}
          </div>`;
        });
        html += `</div>`;
      }
      resultBox.innerHTML = html;
    } else {
      resultBox.innerHTML = `<div style="color:#ef4444">⚠ ${escapeHtml(data.error || 'Error')}</div>`;
    }
  } catch (err) {
    resultBox.innerHTML = `<div style="color:#ef4444">⚠ Network error</div>`;
  }
}

// ── Matrix Calculator ─────────────────────────────────────────────────────────
function buildMatrixInputs() {
  const size = parseInt(document.getElementById('matrixSize').value);
  ['matA','matB'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.style.gridTemplateColumns = `repeat(${size}, 54px)`;
    el.innerHTML = '';
    for (let r = 0; r < size; r++)
      for (let c = 0; c < size; c++) {
        const inp = document.createElement('input');
        inp.type = 'text'; inp.className = 'matrix-cell';
        inp.value = (r === c) ? '1' : '0';
        inp.id = `${id}_${r}_${c}`;
        el.appendChild(inp);
      }
  });
  // Show/hide Matrix B
  const op = document.getElementById('matrixOp').value;
  const wrapper = document.getElementById('matBWrapper');
  if (wrapper) wrapper.style.display = ['add','subtract','multiply'].includes(op) ? '' : 'none';
}

document.getElementById('matrixOp')?.addEventListener('change', () => {
  const op = document.getElementById('matrixOp').value;
  const wrapper = document.getElementById('matBWrapper');
  if (wrapper) wrapper.style.display = ['add','subtract','multiply'].includes(op) ? '' : 'none';
});

function readMatrix(id) {
  const size = parseInt(document.getElementById('matrixSize').value);
  const mat = [];
  for (let r = 0; r < size; r++) {
    const row = [];
    for (let c = 0; c < size; c++)
      row.push(document.getElementById(`${id}_${r}_${c}`)?.value || '0');
    mat.push(row);
  }
  return mat;
}

async function computeMatrix() {
  const op  = document.getElementById('matrixOp').value;
  const matA = readMatrix('matA');
  const matB = ['add','subtract','multiply'].includes(op) ? readMatrix('matB') : null;
  const matrices = matB ? [matA, matB] : [matA];
  const resultBox = document.getElementById('matrixResult');
  resultBox.innerHTML = '<div class="loading-spinner"></div>'; resultBox.classList.add('visible');

  try {
    const res = await apiFetch('/api/matrix', {
      method: 'POST',
      body: JSON.stringify({ operation: op, matrices })
    });
    const data = await res.json();

    if (data.success) {
      let html = `<div class="explain-title">Result</div>`;
      // Render matrix as table if result is a list of lists
      if (Array.isArray(data.result_list) && Array.isArray(data.result_list[0])) {
        html += `<table style="border-collapse:collapse;font-family:var(--font-mono);font-size:0.85rem;">`;
        data.result_list.forEach(row => {
          html += '<tr>';
          row.forEach(cell => html += `<td style="padding:4px 10px;border:1px solid rgba(255,255,255,0.08);color:var(--brand-primary)">${escapeHtml(String(cell))}</td>`);
          html += '</tr>';
        });
        html += `</table>`;
      } else {
        html += `<div class="result-value">${escapeHtml(String(data.result))}</div>`;
      }
      if (data.steps?.length) {
        html += `<div class="result-steps">`;
        data.steps.forEach(s => html += `<div class="step-item"><div class="step-desc">${escapeHtml(s.desc)}</div>${s.value ? `<div class="step-val">${escapeHtml(s.value)}</div>` : ''}</div>`);
        html += `</div>`;
      }
      resultBox.innerHTML = html;
    } else {
      resultBox.innerHTML = `<div style="color:#ef4444">⚠ ${escapeHtml(data.error)}</div>`;
    }
  } catch (err) {
    resultBox.innerHTML = `<div style="color:#ef4444">⚠ Network error</div>`;
  }
}

// ── Base Converter ────────────────────────────────────────────────────────────
async function convertBase() {
  const value = document.getElementById('baseInput').value.trim();
  const fromBase = parseInt(document.getElementById('fromBase').value);
  const container = document.getElementById('baseResults');
  if (!value) { container.innerHTML = ''; return; }

  try {
    const res = await apiFetch('/api/baseconvert', {
      method: 'POST',
      body: JSON.stringify({ value, from_base: fromBase })
    });
    const data = await res.json();
    if (data.success) {
      const c = data.conversions;
      container.innerHTML = `
        <div class="base-result-card"><div class="base-result-label">Decimal (10)</div><div class="base-result-value">${escapeHtml(c.decimal)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Binary (2)</div><div class="base-result-value">${escapeHtml(c.binary)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Octal (8)</div><div class="base-result-value">${escapeHtml(c.octal)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Hexadecimal (16)</div><div class="base-result-value">${escapeHtml(c.hexadecimal)}</div></div>
      `;
    } else {
      container.innerHTML = `<div style="color:#ef4444;font-size:0.85rem">⚠ ${escapeHtml(data.error)}</div>`;
    }
  } catch (err) {
    container.innerHTML = `<div style="color:#ef4444;font-size:0.85rem">⚠ Network error</div>`;
  }
}

// ── Percentage Calculator ─────────────────────────────────────────────────────
function setPctType(type, btn) {
  pctType = type;
  document.querySelectorAll('.pct-tab').forEach(b => b.classList.remove('active'));
  btn?.classList.add('active');

  const container = document.getElementById('pctFields');
  const fieldMap = {
    percent_of:     [['a','Percentage (%)','25'],['b','Of Value','200']],
    percent_change: [['a','Old Value','100'],['b','New Value','150']],
    what_percent:   [['a','Value','50'],['b','Of Total','200']],
    add_percent:    [['a','Base Value','1000'],['b','Add % Rate','18']],
    remove_percent: [['a','Base Value','1000'],['b','Remove % Rate','10']],
  };
  const fields = fieldMap[type] || [];
  container.innerHTML = fields.map(([id, label, ph]) =>
    `<div class="pct-field">
       <label class="form-label">${label}</label>
       <input type="number" class="form-input" id="pct_${id}" placeholder="${ph}" value="${ph}" />
     </div>`).join('');
}

async function computePercentage() {
  const options = {
    type: pctType,
    a: parseFloat(document.getElementById('pct_a')?.value || 0),
    b: parseFloat(document.getElementById('pct_b')?.value || 100),
  };
  const resultBox = document.getElementById('pctResult');
  resultBox.innerHTML = '<div class="loading-spinner"></div>'; resultBox.classList.add('visible');

  try {
    const res = await apiFetch('/api/calculate', {
      method: 'POST',
      body: JSON.stringify({ expression: '', mode: 'percentage', options })
    });
    const data = await res.json();
    if (data.success) {
      let html = `<div class="result-value">${escapeHtml(data.result)}</div>`;
      if (data.steps?.length) {
        html += `<div class="result-steps">`;
        data.steps.forEach(s => html += `<div class="step-item"><div class="step-desc">${escapeHtml(s.desc)}</div><div class="step-val">${escapeHtml(s.value||'')}</div></div>`);
        html += `</div>`;
      }
      resultBox.innerHTML = html;
    } else {
      resultBox.innerHTML = `<div style="color:#ef4444">⚠ ${escapeHtml(data.error)}</div>`;
    }
  } catch (err) {
    resultBox.innerHTML = `<div style="color:#ef4444">⚠ Network error</div>`;
  }
}

// ── Load Formula Suggestions ──────────────────────────────────────────────────
async function loadFormulas(context = '') {
  const container = document.getElementById('formulasList');
  if (!container) return;

  try {
    const res = await apiFetch('/api/ai/formula_suggest', {
      method: 'POST',
      body: JSON.stringify({ context })
    });
    const data = await res.json();
    if (data.suggestions?.length) {
      container.innerHTML = data.suggestions.map(f => `
        <div class="formula-card" onclick="insertFormulaExpr('${escapeHtml(f.formula)}')">
          <div class="formula-name">${escapeHtml(f.name)}</div>
          <div class="formula-eq">${escapeHtml(f.formula)}</div>
          <div class="formula-desc">${escapeHtml(f.description)}</div>
        </div>`).join('');
    }
  } catch (err) {}
}

function insertFormulaExpr(formula) {
  // Insert formula into the expression
  currentExpr += formula;
  updateDisplay();
  // Switch to basic/scientific mode
  if (!['basic','scientific'].includes(currentMode)) switchMode('basic');
  toast('Formula inserted', 'info', 1500);
}

// ── AI Tab Switching ──────────────────────────────────────────────────────────
function switchAITab(tabName, btn) {
  document.querySelectorAll('.ai-content').forEach(c => c.classList.remove('active'));
  document.querySelectorAll('.ai-tab').forEach(b => b.classList.remove('active'));
  document.getElementById(`aiTab-${tabName}`)?.classList.add('active');
  // Find and activate correct tab button
  document.querySelectorAll('.ai-tab').forEach(b => {
    if (b.getAttribute('onclick')?.includes(`'${tabName}'`)) b.classList.add('active');
  });
}

// ── Dashboard stub ────────────────────────────────────────────────────────────
function switchDashSection(section) {
  document.querySelectorAll('.dash-section').forEach(s => s.classList.remove('active'));
  document.getElementById(section)?.classList.add('active');
}
