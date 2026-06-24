/**
 * units.js — Unit converter: dynamic dropdown population and conversion
 */

const UNIT_SETS = {
  length:      ['meter','kilometer','centimeter','millimeter','micrometer','nanometer','inch','foot','yard','mile','nautical mile','light-year'],
  weight:      ['kilogram','gram','milligram','tonne','pound','ounce','stone','imperial ton','US ton'],
  temperature: ['celsius','fahrenheit','kelvin'],
  area:        ['m²','km²','cm²','mm²','hectare','acre','sq ft','sq inch','sq yard','sq mile'],
  volume:      ['liter','milliliter','cubic meter','cubic cm','gallon (US)','gallon (UK)','quart','pint','cup','fluid ounce','tablespoon','teaspoon'],
  speed:       ['m/s','km/h','mph','knot','ft/s','mach'],
  pressure:    ['pascal','kilopascal','megapascal','bar','millibar','atm','psi','mmHg','torr'],
  energy:      ['joule','kilojoule','calorie','kilocalorie','watt-hour','kilowatt-hour','electron-volt','BTU','erg','foot-pound'],
  time:        ['second','millisecond','microsecond','nanosecond','minute','hour','day','week','month (30d)','year (365d)','decade','century'],
  data:        ['bit','byte','kilobyte','megabyte','gigabyte','terabyte','petabyte','kibibyte','mebibyte','gibibyte','tebibyte'],
  power:       ['watt','kilowatt','megawatt','horsepower','BTU/hour','calorie/second','foot-pound/second'],
  frequency:   ['hertz','kilohertz','megahertz','gigahertz','terahertz','rpm','rad/s'],
};

function updateUnitOptions() {
  const category = document.getElementById('unitCategory')?.value;
  const units = UNIT_SETS[category] || [];
  ['unitFrom','unitTo'].forEach((id, i) => {
    const sel = document.getElementById(id);
    if (!sel) return;
    sel.innerHTML = units.map((u, j) =>
      `<option value="${escapeHtml(u)}" ${(i===0 ? j===0 : j===1) ? 'selected' : ''}>${escapeHtml(u)}</option>`
    ).join('');
  });
  // Default To to second item
  const selTo = document.getElementById('unitTo');
  if (selTo && selTo.options.length > 1) selTo.selectedIndex = 1;
}

async function convertUnits() {
  const value    = parseFloat(document.getElementById('unitValue')?.value);
  const fromUnit = document.getElementById('unitFrom')?.value;
  const toUnit   = document.getElementById('unitTo')?.value;
  const category = document.getElementById('unitCategory')?.value;
  const resultBox = document.getElementById('unitResult');

  if (isNaN(value)) { toast('Enter a numeric value', 'warning'); return; }
  if (!fromUnit || !toUnit) { toast('Select units', 'warning'); return; }

  resultBox.innerHTML = '<div class="loading-spinner"></div>'; resultBox.classList.add('visible');

  try {
    const res = await apiFetch('/api/convert', {
      method: 'POST',
      body: JSON.stringify({ value, from_unit: fromUnit, to_unit: toUnit, category })
    });
    const data = await res.json();

    if (data.success) {
      const fmtVal = typeof data.result === 'number'
        ? (Math.abs(data.result) < 0.001 || Math.abs(data.result) >= 1e9
            ? data.result.toExponential(6) : (+data.result.toFixed(8)).toString())
        : String(data.result);

      resultBox.innerHTML = `
        <div class="result-value">${escapeHtml(fmtVal)} <span style="font-size:1rem;font-weight:400;color:var(--text-secondary)">${escapeHtml(toUnit)}</span></div>
        <div style="color:var(--text-muted);font-size:0.82rem;margin-top:0.4rem">
          ${escapeHtml(String(value))} ${escapeHtml(fromUnit)} = ${escapeHtml(fmtVal)} ${escapeHtml(toUnit)}
        </div>
        ${data.formula ? `<div style="font-size:0.78rem;color:var(--text-muted);margin-top:0.4rem;font-family:var(--font-mono)">${escapeHtml(data.formula)}</div>` : ''}`;

      // Quick cross-reference for common conversions
      if (data.all_results && Object.keys(data.all_results).length > 1) {
        const others = Object.entries(data.all_results)
          .filter(([k]) => k !== toUnit)
          .slice(0, 4);
        if (others.length > 0) {
          resultBox.innerHTML += `
            <div style="margin-top:0.75rem;border-top:1px solid rgba(255,255,255,0.05);padding-top:0.75rem">
              <div style="font-size:0.72rem;color:var(--text-muted);margin-bottom:0.4rem">ALSO EQUALS</div>
              <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:0.5rem">
                ${others.map(([unit, val]) => `
                  <div class="base-result-card">
                    <div class="base-result-label">${escapeHtml(unit)}</div>
                    <div class="base-result-value" style="font-size:0.85rem">${escapeHtml(String((+parseFloat(val).toFixed(6))))}</div>
                  </div>`).join('')}
              </div>
            </div>`;
        }
      }
    } else {
      resultBox.innerHTML = `<div style="color:#ef4444">⚠ ${escapeHtml(data.error || 'Conversion failed')}</div>`;
    }
  } catch (err) {
    resultBox.innerHTML = `<div style="color:#ef4444">⚠ Network error</div>`;
  }
}

// Real-time conversion on Enter
document.getElementById('unitValue')?.addEventListener('keydown', e => { if (e.key === 'Enter') convertUnits(); });
document.getElementById('unitFrom')?.addEventListener('change', () => { if (document.getElementById('unitValue')?.value) convertUnits(); });
document.getElementById('unitTo')?.addEventListener('change', () => { if (document.getElementById('unitValue')?.value) convertUnits(); });
