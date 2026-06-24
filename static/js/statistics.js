/**
 * statistics.js — Statistical analysis UI and Chart.js visualizations
 */

let statsChartInstance = null;

async function computeStats() {
  const rawData   = document.getElementById('statsData')?.value.trim();
  const operation = document.getElementById('statsOp')?.value;
  const resultBox = document.getElementById('statsResult');
  const canvas    = document.getElementById('statsChart');

  if (!rawData) { toast('Enter a dataset', 'warning'); return; }

  const numbers = rawData.split(',').map(s => parseFloat(s.trim())).filter(n => !isNaN(n));
  if (numbers.length < 2) { toast('Enter at least 2 numbers', 'warning'); return; }

  resultBox.innerHTML = '<div class="loading-spinner"></div>'; resultBox.classList.add('visible');
  if (canvas) canvas.style.display = 'none';
  if (statsChartInstance) { statsChartInstance.destroy(); statsChartInstance = null; }

  try {
    const res = await apiFetch('/api/statistics', {
      method: 'POST',
      body: JSON.stringify({ data: numbers, operation })
    });
    const data = await res.json();

    if (!data.success) {
      resultBox.innerHTML = `<div style="color:#ef4444">⚠ ${escapeHtml(data.error)}</div>`;
      return;
    }

    resultBox.innerHTML = renderStatsResult(operation, data.result);
    renderStatsChart(operation, numbers, data.result, canvas);
  } catch (err) {
    resultBox.innerHTML = `<div style="color:#ef4444">⚠ Network error</div>`;
  }
}

function renderStatsResult(operation, r) {
  const fmt = n => typeof n === 'number' ? (+n.toFixed(6)).toString() : String(n);

  if (operation === 'summary') {
    return `
      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:0.6rem">
        ${Object.entries({
          'Count': r.count, 'Mean': fmt(r.mean), 'Median': fmt(r.median), 'Mode': fmt(r.mode),
          'Std Dev': fmt(r.std_dev), 'Variance': fmt(r.variance),
          'Min': fmt(r.min), 'Max': fmt(r.max), 'Range': fmt(r.range),
          'Q1': fmt(r.q1), 'Q3': fmt(r.q3), 'IQR': fmt(r.iqr),
          'Skewness': fmt(r.skewness), 'Kurtosis': fmt(r.kurtosis),
        }).map(([k,v]) => `
          <div class="base-result-card">
            <div class="base-result-label">${k}</div>
            <div class="base-result-value">${escapeHtml(String(v))}</div>
          </div>`).join('')}
      </div>`;
  }

  if (operation === 'regression') {
    return `
      <div class="result-value">y = ${fmt(r.slope)}x + ${fmt(r.intercept)}</div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.6rem;margin-top:0.75rem">
        <div class="base-result-card"><div class="base-result-label">Slope (m)</div><div class="base-result-value">${fmt(r.slope)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Intercept (b)</div><div class="base-result-value">${fmt(r.intercept)}</div></div>
        <div class="base-result-card"><div class="base-result-label">R² Score</div><div class="base-result-value" style="color:var(--brand-green)">${fmt(r.r_squared)}</div></div>
      </div>
      ${r.r_squared >= 0.9 ? `<div style="color:var(--brand-green);font-size:0.8rem;margin-top:0.5rem">✓ Strong linear correlation (R²≥0.9)</div>` :
        r.r_squared >= 0.7 ? `<div style="color:var(--brand-amber);font-size:0.8rem;margin-top:0.5rem">~ Moderate correlation</div>` :
        `<div style="color:#ef4444;font-size:0.8rem;margin-top:0.5rem">✗ Weak correlation</div>`}`;
  }

  if (operation === 'distribution') {
    return `
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.6rem">
        <div class="base-result-card"><div class="base-result-label">Mean (μ)</div><div class="base-result-value">${fmt(r.mean)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Std Dev (σ)</div><div class="base-result-value">${fmt(r.std_dev)}</div></div>
        <div class="base-result-card"><div class="base-result-label">68-95-99.7%</div><div class="base-result-value">±1σ±2σ±3σ</div></div>
      </div>`;
  }

  if (operation === 'correlation') {
    const color = Math.abs(r.correlation) > 0.8 ? 'var(--brand-green)' :
                  Math.abs(r.correlation) > 0.5 ? 'var(--brand-amber)' : '#ef4444';
    return `
      <div class="result-value" style="color:${color}">r = ${fmt(r.correlation)}</div>
      <div style="font-size:0.85rem;color:var(--text-secondary);margin-top:0.5rem">${escapeHtml(r.interpretation || '')}</div>`;
  }

  // Fallback
  return `<pre style="font-size:0.82rem;color:var(--text-primary)">${JSON.stringify(r, null, 2)}</pre>`;
}

function renderStatsChart(operation, numbers, result, canvas) {
  if (!canvas) return;
  const isDark = document.documentElement.getAttribute('data-theme') !== 'light';
  const gridColor = isDark ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)';
  const textColor = isDark ? '#9896c8' : '#5c5a8a';

  canvas.style.display = '';

  if (operation === 'summary') {
    // Box-and-whisker approximation via bar with sorted data
    const sorted = [...numbers].sort((a,b) => a-b);
    statsChartInstance = new Chart(canvas, {
      type: 'bar',
      data: {
        labels: sorted.map((_, i) => `#${i+1}`),
        datasets: [{
          label: 'Values',
          data: sorted,
          backgroundColor: sorted.map(v => v >= result.mean ? 'rgba(108,99,255,0.7)' : 'rgba(6,182,212,0.7)'),
          borderRadius: 4,
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { afterLabel: (ctx) => `Mean: ${(+result.mean).toFixed(3)}` } }
        },
        scales: {
          x: { ticks: { color: textColor }, grid: { color: gridColor } },
          y: { ticks: { color: textColor }, grid: { color: gridColor } }
        }
      }
    });

  } else if (operation === 'regression' && result.points) {
    const half = Math.floor(numbers.length / 2);
    const xs = numbers.slice(0, half);
    const ys = numbers.slice(half, half*2);
    statsChartInstance = new Chart(canvas, {
      type: 'scatter',
      data: {
        datasets: [
          { label: 'Data Points', data: xs.map((x,i) => ({x, y: ys[i]})), backgroundColor: 'rgba(108,99,255,0.8)', pointRadius: 6 },
          { label: 'Regression Line', data: result.points, borderColor: '#f43f5e', type: 'line', pointRadius: 0, borderWidth: 2, tension: 0 },
        ]
      },
      options: {
        responsive: true,
        plugins: { legend: { labels: { color: textColor } } },
        scales: {
          x: { ticks: { color: textColor }, grid: { color: gridColor } },
          y: { ticks: { color: textColor }, grid: { color: gridColor } }
        }
      }
    });

  } else if (operation === 'distribution' && result.pdf_points) {
    statsChartInstance = new Chart(canvas, {
      type: 'line',
      data: {
        labels: result.pdf_points.map(p => p.x.toFixed(2)),
        datasets: [{
          label: 'Normal PDF',
          data: result.pdf_points.map(p => p.y),
          borderColor: '#6c63ff',
          backgroundColor: 'rgba(108,99,255,0.15)',
          fill: true, tension: 0.4, pointRadius: 0,
        }]
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: textColor }, grid: { color: gridColor } },
          y: { ticks: { color: textColor }, grid: { color: gridColor } }
        }
      }
    });
  }
}
