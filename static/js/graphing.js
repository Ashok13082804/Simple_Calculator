/**
 * graphing.js — Plotly.js 2D/3D/Polar/Parametric graph rendering
 */

async function plotGraph() {
  const type    = document.getElementById('graphType').value;
  const fn1     = document.getElementById('graphFn1')?.value.trim() || '';
  const fn2     = document.getElementById('graphFn2')?.value.trim() || '';
  const xMin    = parseFloat(document.getElementById('xMin')?.value ?? -10);
  const xMax    = parseFloat(document.getElementById('xMax')?.value ?? 10);
  const plotDiv = document.getElementById('graphPlot');

  if (!fn1) { toast('Enter at least one function', 'warning'); return; }
  if (xMin >= xMax) { toast('x min must be less than x max', 'warning'); return; }

  plotDiv.innerHTML = '<div class="loading-spinner" style="height:200px"></div>';

  const functions = [fn1, fn2].filter(Boolean);

  try {
    const res = await apiFetch('/api/graph', {
      method: 'POST',
      body: JSON.stringify({ functions, x_range: [xMin, xMax], type })
    });
    const data = await res.json();

    if (!data.success) {
      plotDiv.innerHTML = `<div style="padding:2rem;color:#ef4444;text-align:center">⚠ ${escapeHtml(data.error)}</div>`;
      return;
    }

    renderPlot(plotDiv, data.traces, type);
  } catch (err) {
    plotDiv.innerHTML = `<div style="padding:2rem;color:#ef4444;text-align:center">⚠ Network error</div>`;
  }
}

function renderPlot(container, traces, type) {
  const isDark = document.documentElement.getAttribute('data-theme') !== 'light';

  const layout = {
    paper_bgcolor: 'transparent',
    plot_bgcolor: isDark ? 'rgba(13,13,26,0.6)' : 'rgba(245,245,255,0.6)',
    font: { family: 'JetBrains Mono, monospace', color: isDark ? '#9896c8' : '#5c5a8a', size: 11 },
    margin: { l: 50, r: 20, t: 30, b: 50 },
    legend: { bgcolor: 'transparent', bordercolor: 'rgba(108,99,255,0.2)', font: { color: isDark ? '#c4b5fd' : '#6c63ff' } },
    xaxis: {
      gridcolor: isDark ? 'rgba(108,99,255,0.1)' : 'rgba(108,99,255,0.15)',
      zerolinecolor: isDark ? 'rgba(108,99,255,0.3)' : 'rgba(108,99,255,0.4)',
      tickfont: { color: isDark ? '#9896c8' : '#5c5a8a' }
    },
    yaxis: {
      gridcolor: isDark ? 'rgba(108,99,255,0.1)' : 'rgba(108,99,255,0.15)',
      zerolinecolor: isDark ? 'rgba(108,99,255,0.3)' : 'rgba(108,99,255,0.4)',
      tickfont: { color: isDark ? '#9896c8' : '#5c5a8a' }
    },
    autosize: true,
  };

  const colors = ['#6c63ff','#06b6d4','#10b981','#f59e0b','#f43f5e','#a855f7'];

  const styledTraces = traces.map((tr, i) => {
    if (tr.error) return null;
    const color = colors[i % colors.length];
    if (type === '3d') {
      return {
        ...tr,
        type: 'surface',
        colorscale: [
          [0, isDark ? '#1a1a35' : '#e0e0f5'],
          [0.5, color],
          [1, isDark ? '#6c63ff' : '#a855f7']
        ],
        opacity: 0.85,
        showscale: false,
      };
    }
    return {
      ...tr,
      line: { color, width: 2.5 },
      mode: 'lines',
    };
  }).filter(Boolean);

  if (type === '3d') {
    layout.scene = {
      xaxis: { gridcolor: 'rgba(108,99,255,0.1)', backgroundcolor: 'transparent' },
      yaxis: { gridcolor: 'rgba(108,99,255,0.1)', backgroundcolor: 'transparent' },
      zaxis: { gridcolor: 'rgba(108,99,255,0.1)', backgroundcolor: 'transparent' },
      bgcolor: 'transparent',
    };
  }

  const config = {
    responsive: true,
    displayModeBar: true,
    modeBarButtonsToRemove: ['sendDataToCloud','select2d','lasso2d'],
    displaylogo: false,
    toImageButtonOptions: { format: 'png', filename: 'smart_calc_graph', scale: 2 }
  };

  Plotly.newPlot(container, styledTraces, layout, config);

  // Re-render on theme change
  container._plotType = type;
  container._traces = traces;
}

// Update graph type UI
document.getElementById('graphType')?.addEventListener('change', function() {
  const type = this.value;
  const inputs = document.getElementById('graphFunctionInputs');
  if (!inputs) return;
  const fn1Label = inputs.querySelector('label');
  const fn2Row = inputs.querySelectorAll('.form-row')[1];

  if (type === '3d') {
    if (fn1Label) fn1Label.textContent = 'f(x, y) =';
    document.getElementById('graphFn1').placeholder = 'x**2 + y**2';
    if (fn2Row) fn2Row.style.display = 'none';
  } else if (type === 'polar') {
    if (fn1Label) fn1Label.textContent = 'r(θ) =';
    document.getElementById('graphFn1').placeholder = '1 + cos(theta)';
    if (fn2Row) fn2Row.style.display = '';
  } else if (type === 'parametric') {
    if (fn1Label) fn1Label.textContent = 'x(t) =';
    document.getElementById('graphFn1').placeholder = 'cos(t)';
    document.getElementById('graphFn2').placeholder = 'sin(t)';
    if (fn2Row) fn2Row.style.display = '';
    const fn2Label = fn2Row?.querySelector('label');
    if (fn2Label) fn2Label.textContent = 'y(t) =';
  } else {
    if (fn1Label) fn1Label.textContent = 'f(x) =';
    document.getElementById('graphFn1').placeholder = 'sin(x)';
    if (fn2Row) fn2Row.style.display = '';
    const fn2Label = fn2Row?.querySelector('label');
    if (fn2Label) fn2Label.textContent = 'g(x) = (optional)';
  }
});

// Enter key in graph inputs
document.getElementById('graphFn1')?.addEventListener('keydown', e => { if (e.key === 'Enter') plotGraph(); });
document.getElementById('graphFn2')?.addEventListener('keydown', e => { if (e.key === 'Enter') plotGraph(); });
