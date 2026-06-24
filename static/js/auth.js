/**
 * auth.js — Auth helpers (supplementary to inline login.html logic)
 */
window.CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]')?.content || '';
