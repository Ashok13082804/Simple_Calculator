/**
 * dashboard.js — Dashboard-specific utilities
 */

// Sidebar link switching (handled inline in dashboard.html but exported here for nav)
document.addEventListener('DOMContentLoaded', () => {
  // Highlight active nav link on load
  const path = window.location.pathname;
  document.querySelectorAll('.nav-link').forEach(link => {
    link.classList.toggle('active', link.getAttribute('href') === path);
  });
});
