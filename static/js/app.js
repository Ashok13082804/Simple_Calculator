/**
 * app.js — Global utilities: CSRF fetch, toast notifications, helpers
 */

// ── CSRF-aware fetch wrapper ──────────────────────────────────────────────────
window.apiFetch = async function(url, options = {}) {
  const token = document.querySelector('meta[name="csrf-token"]')?.content || window.CSRF_TOKEN || '';
  options.headers = {
    'Content-Type': 'application/json',
    'X-CSRFToken': token,
    ...(options.headers || {})
  };
  return fetch(url, options);
};

// ── Toast Notifications ───────────────────────────────────────────────────────
window.toast = (function() {
  let container = null;

  function getContainer() {
    if (!container) {
      container = document.createElement('div');
      container.style.cssText = `
        position:fixed; bottom:1.5rem; right:1.5rem; z-index:9999;
        display:flex; flex-direction:column-reverse; gap:0.5rem;
      `;
      document.body.appendChild(container);
    }
    return container;
  }

  return function(message, type = 'info', duration = 3000) {
    const colors = {
      info:    { bg: 'rgba(108,99,255,0.15)', border: 'rgba(108,99,255,0.4)', text: '#c4b5fd' },
      success: { bg: 'rgba(16,185,129,0.15)',  border: 'rgba(16,185,129,0.4)',  text: '#6ee7b7' },
      error:   { bg: 'rgba(239,68,68,0.15)',   border: 'rgba(239,68,68,0.4)',   text: '#fca5a5' },
      warning: { bg: 'rgba(245,158,11,0.15)',  border: 'rgba(245,158,11,0.4)',  text: '#fde68a' },
    };
    const c = colors[type] || colors.info;
    const el = document.createElement('div');
    el.style.cssText = `
      padding:0.7rem 1.1rem; border-radius:10px; font-size:0.875rem;
      background:${c.bg}; border:1px solid ${c.border}; color:${c.text};
      backdrop-filter:blur(12px); max-width:340px; animation:slideIn 0.3s ease;
      cursor:pointer; font-family:var(--font-ui);
    `;
    el.textContent = message;
    el.onclick = () => el.remove();
    getContainer().appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity 0.3s'; setTimeout(() => el.remove(), 300); }, duration);
  };
})();

// ── Escape HTML ───────────────────────────────────────────────────────────────
window.escapeHtml = function(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
};

// ── Format number ─────────────────────────────────────────────────────────────
window.formatNum = function(n) {
  const f = parseFloat(n);
  if (isNaN(f)) return String(n);
  if (Math.abs(f) >= 1e10 || (Math.abs(f) < 1e-4 && f !== 0))
    return f.toExponential(4);
  return f.toLocaleString(undefined, { maximumFractionDigits: 8 });
};

// ── Copy to clipboard ─────────────────────────────────────────────────────────
window.copyToClipboard = async function(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast('Copied to clipboard', 'success', 1500);
  } catch {
    toast('Copy failed', 'error');
  }
};

// ── Debounce ──────────────────────────────────────────────────────────────────
window.debounce = function(fn, delay) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), delay); };
};

// ── Keyboard shortcuts ────────────────────────────────────────────────────────
document.addEventListener('keydown', e => {
  // Alt+T: toggle theme
  if (e.altKey && e.key === 't') { e.preventDefault(); window.themeManager?.toggle(); }
  // Alt+C: go to calculator
  if (e.altKey && e.key === 'c') { e.preventDefault(); window.location.href = '/calculator'; }
  // Alt+D: go to dashboard
  if (e.altKey && e.key === 'd') { e.preventDefault(); window.location.href = '/dashboard'; }
  // Escape: close modals
  if (e.key === 'Escape') { document.querySelectorAll('.modal.open').forEach(m => m.classList.remove('open')); }
});

// ── Auto-dismiss flash messages ───────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.flash').forEach(f => {
    setTimeout(() => { f.style.opacity = '0'; f.style.transition = 'opacity 0.5s'; setTimeout(() => f.remove(), 500); }, 4000);
  });
});

// ── Global CSRF ───────────────────────────────────────────────────────────────
window.CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]')?.content || '';
