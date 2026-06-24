/**
 * Theme Manager — Dark / Light mode toggle
 * Persists preference in localStorage
 */
(function () {
  const STORAGE_KEY = 'smart-calc-theme';

  function getTheme() {
    return localStorage.getItem(STORAGE_KEY) ||
           (window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem(STORAGE_KEY, theme);
    // Sync icon
    const btn = document.getElementById('themeToggle');
    if (btn) {
      btn.title = theme === 'dark' ? 'Switch to Light mode' : 'Switch to Dark mode';
    }
    // Sync with server profile (non-blocking)
    if (window.CSRF_TOKEN) {
      fetch('/auth/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': window.CSRF_TOKEN },
        body: JSON.stringify({ preferred_theme: theme })
      }).catch(() => {});
    }
  }

  window.themeManager = {
    toggle() { applyTheme(getTheme() === 'dark' ? 'light' : 'dark'); },
    set(t)   { applyTheme(t); },
    get()    { return getTheme(); }
  };

  // Apply immediately to prevent flash
  applyTheme(getTheme());
})();
