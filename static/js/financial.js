/**
 * financial.js — Financial calculator UI: form fields and chart rendering
 */

const FIN_FIELDS = {
  emi: [
    { id: 'principal',    label: 'Loan Amount',        type: 'number', ph: '500000',  val: '500000'  },
    { id: 'annual_rate',  label: 'Annual Interest (%)', type: 'number', ph: '8.5',    val: '8.5'     },
    { id: 'months',       label: 'Tenure (Months)',     type: 'number', ph: '24',     val: '24'      },
  ],
  compound_interest: [
    { id: 'principal',     label: 'Principal Amount',    type: 'number', ph: '10000', val: '10000'  },
    { id: 'rate',          label: 'Annual Rate (%)',      type: 'number', ph: '8',    val: '8'      },
    { id: 'compound_freq', label: 'Compounding (per yr)',type: 'number', ph: '12',   val: '12'     },
    { id: 'years',         label: 'Duration (Years)',     type: 'number', ph: '5',    val: '5'      },
  ],
  simple_interest: [
    { id: 'principal', label: 'Principal Amount', type: 'number', ph: '10000', val: '10000' },
    { id: 'rate',      label: 'Annual Rate (%)',  type: 'number', ph: '7',     val: '7'     },
    { id: 'years',     label: 'Duration (Years)', type: 'number', ph: '3',     val: '3'     },
  ],
  investment: [
    { id: 'initial',      label: 'Initial Amount',     type: 'number', ph: '50000', val: '50000' },
    { id: 'monthly',      label: 'Monthly SIP',        type: 'number', ph: '5000',  val: '5000'  },
    { id: 'annual_rate',  label: 'Expected Return (%)',type: 'number', ph: '12',    val: '12'    },
    { id: 'years',        label: 'Duration (Years)',    type: 'number', ph: '10',    val: '10'    },
  ],
  inflation: [
    { id: 'value', label: 'Current Value',    type: 'number', ph: '1000',  val: '1000'  },
    { id: 'rate',  label: 'Inflation Rate (%)',type: 'number', ph: '6',     val: '6'     },
    { id: 'years', label: 'Years',            type: 'number', ph: '10',    val: '10'    },
  ],
  profit_loss: [
    { id: 'cost',    label: 'Cost Price',    type: 'number', ph: '500',  val: '500'  },
    { id: 'selling', label: 'Selling Price', type: 'number', ph: '650',  val: '650'  },
  ],
  tax: [
    { id: 'income',    label: 'Annual Income',    type: 'number', ph: '1200000', val: '1200000' },
    { id: 'tax_rate',  label: 'Tax Rate (%)',      type: 'number', ph: '30',      val: '30'      },
    { id: 'deductions',label: 'Deductions',        type: 'number', ph: '150000',  val: '150000'  },
  ],
};

let finChartInstance = null;

function updateFinForm() {
  const type   = document.getElementById('finType')?.value;
  const fields = FIN_FIELDS[type] || [];
  const container = document.getElementById('finFields');
  if (!container) return;

  container.innerHTML = fields.map(f => `
    <div class="form-row">
      <label class="form-label" for="fin_${f.id}">${escapeHtml(f.label)}</label>
      <input type="${f.type}" class="form-input" id="fin_${f.id}"
             placeholder="${escapeHtml(f.ph)}" value="${escapeHtml(f.val)}" />
    </div>`).join('');

  // Clear results
  const res = document.getElementById('finResult');
  if (res) { res.innerHTML = ''; res.classList.remove('visible'); }
  const canvas = document.getElementById('finChart');
  if (canvas) canvas.style.display = 'none';
}

async function computeFinancial() {
  const type = document.getElementById('finType')?.value;
  const fields = FIN_FIELDS[type] || [];
  const params = {};
  fields.forEach(f => {
    const el = document.getElementById(`fin_${f.id}`);
    params[f.id] = parseFloat(el?.value || 0);
  });

  const resultBox = document.getElementById('finResult');
  resultBox.innerHTML = '<div class="loading-spinner"></div>'; resultBox.classList.add('visible');

  try {
    const res = await apiFetch('/api/financial', {
      method: 'POST',
      body: JSON.stringify({ type, params })
    });
    const data = await res.json();

    if (!data.success) {
      resultBox.innerHTML = `<div style="color:#ef4444">⚠ ${escapeHtml(data.error)}</div>`;
      return;
    }

    let html = renderFinResult(type, data.data);
    if (data.steps?.length) {
      html += `<div class="result-steps" style="margin-top:0.75rem">`;
      data.steps.forEach(s => html += `
        <div class="step-item">
          <div class="step-desc">${escapeHtml(s.desc)}</div>
          <div class="step-val">${escapeHtml(String(s.value || ''))}</div>
        </div>`);
      html += `</div>`;
    }
    resultBox.innerHTML = html;
    renderFinChart(type, data.data);
  } catch (err) {
    resultBox.innerHTML = `<div style="color:#ef4444">⚠ Network error</div>`;
  }
}

function renderFinResult(type, d) {
  const fmt = n => typeof n === 'number' ? n.toLocaleString(undefined, { maximumFractionDigits: 2 }) : String(n);

  if (type === 'emi') {
    return `
      <div class="result-value">EMI: ₹${fmt(d.emi)}/month</div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.75rem;margin-top:0.75rem">
        <div class="base-result-card"><div class="base-result-label">Total Payment</div><div class="base-result-value">₹${fmt(d.total)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Total Interest</div><div class="base-result-value">₹${fmt(d.interest)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Principal</div><div class="base-result-value">₹${fmt(d.principal)}</div></div>
      </div>`;
  }
  if (type === 'compound_interest') {
    return `
      <div class="result-value">₹${fmt(d.final_amount)}</div>
      <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:0.75rem;margin-top:0.75rem">
        <div class="base-result-card"><div class="base-result-label">Compound Interest</div><div class="base-result-value">₹${fmt(d.interest)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Principal</div><div class="base-result-value">₹${fmt(d.principal)}</div></div>
      </div>`;
  }
  if (type === 'investment') {
    return `
      <div class="result-value">₹${fmt(d.future_value)}</div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.75rem;margin-top:0.75rem">
        <div class="base-result-card"><div class="base-result-label">Invested</div><div class="base-result-value">₹${fmt(d.total_invested)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Returns</div><div class="base-result-value" style="color:var(--brand-green)">₹${fmt(d.returns)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Future Value</div><div class="base-result-value">₹${fmt(d.future_value)}</div></div>
      </div>`;
  }
  if (type === 'profit_loss') {
    const color = d.profit_loss >= 0 ? 'var(--brand-green)' : '#ef4444';
    return `<div class="result-value" style="color:${color}">${d.label}: ${fmt(Math.abs(d.profit_loss))} (${fmt(Math.abs(d.percentage))}%)</div>`;
  }
  if (type === 'tax') {
    return `
      <div class="result-value">Tax: ₹${fmt(d.tax)}</div>
      <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:0.75rem;margin-top:0.75rem">
        <div class="base-result-card"><div class="base-result-label">Taxable Income</div><div class="base-result-value">₹${fmt(d.taxable_income)}</div></div>
        <div class="base-result-card"><div class="base-result-label">Net Income</div><div class="base-result-value">₹${fmt(d.net_income)}</div></div>
      </div>`;
  }
  // Fallback
  const firstKey = Object.keys(d)[0];
  return `<div class="result-value">${fmt(d[firstKey])}</div>`;
}

function renderFinChart(type, d) {
  const canvas = document.getElementById('finChart');
  if (!canvas) return;

  if (finChartInstance) { finChartInstance.destroy(); finChartInstance = null; }

  let chartData = null;
  const isDark = document.documentElement.getAttribute('data-theme') !== 'light';
  const gridColor = isDark ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)';
  const textColor = isDark ? '#9896c8' : '#5c5a8a';

  if ((type === 'compound_interest' || type === 'simple_interest') && d.growth) {
    chartData = {
      type: 'line',
      data: {
        labels: d.growth.map(g => `Year ${g.year}`),
        datasets: [{ label: 'Amount (₹)', data: d.growth.map(g => g.amount), borderColor: '#6c63ff', backgroundColor: 'rgba(108,99,255,0.1)', fill: true, tension: 0.4 }]
      }
    };
  } else if (type === 'investment' && d.yearly) {
    chartData = {
      type: 'line',
      data: {
        labels: d.yearly.map(g => `Year ${g.year}`),
        datasets: [
          { label: 'Portfolio Value (₹)', data: d.yearly.map(g => g.value), borderColor: '#10b981', backgroundColor: 'rgba(16,185,129,0.1)', fill: true, tension: 0.4 }
        ]
      }
    };
  } else if (type === 'emi' && d.schedule) {
    chartData = {
      type: 'bar',
      data: {
        labels: d.schedule.map(m => `M${m.month}`),
        datasets: [
          { label: 'Principal', data: d.schedule.map(m => m.principal), backgroundColor: 'rgba(108,99,255,0.7)', stack: 'a' },
          { label: 'Interest',  data: d.schedule.map(m => m.interest),  backgroundColor: 'rgba(244,63,94,0.6)',  stack: 'a' },
        ]
      }
    };
  }

  if (!chartData) { canvas.style.display = 'none'; return; }

  canvas.style.display = '';
  finChartInstance = new Chart(canvas, {
    ...chartData,
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: textColor } } },
      scales: {
        x: { ticks: { color: textColor }, grid: { color: gridColor } },
        y: { ticks: { color: textColor }, grid: { color: gridColor } }
      }
    }
  });
}
