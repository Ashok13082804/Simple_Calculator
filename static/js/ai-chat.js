/**
 * ai-chat.js — AI Chat, RAG search, and Formula panel interactions
 */

let chatHistory = [];

// ── Send Chat Message ─────────────────────────────────────────────────────────
async function sendChat() {
  const input   = document.getElementById('chatInput');
  const message = input.value.trim();
  if (!message) return;

  // Add user message to UI
  appendChatMsg(message, 'user');
  input.value = '';
  chatHistory.push({ role: 'user', content: message });

  // Typing indicator
  const typingId = 'typing_' + Date.now();
  appendChatMsg('…', 'ai', typingId);

  try {
    const res = await apiFetch('/api/ai/chat', {
      method: 'POST',
      body: JSON.stringify({ message, history: chatHistory.slice(-10) })
    });
    const data = await res.json();

    // Remove typing indicator
    document.getElementById(typingId)?.remove();

    const response = data.response || 'Sorry, I could not generate a response.';
    appendChatMsg(response, 'ai');
    chatHistory.push({ role: 'assistant', content: response });

    // Show formula if returned
    if (data.formula) {
      appendFormulaChip(data.formula);
    }
  } catch (err) {
    document.getElementById(typingId)?.remove();
    appendChatMsg('Network error. Please try again.', 'ai');
  }
}

function appendChatMsg(text, role, id = null) {
  const messages = document.getElementById('chatMessages');
  if (!messages) return;

  const div = document.createElement('div');
  div.className = `chat-msg ${role === 'user' ? 'user-msg' : 'ai-msg'}`;
  if (id) div.id = id;

  const avatar = role === 'user' ? '👤' : '🤖';
  // Convert markdown-like bold/italic/code
  const formatted = formatChatText(text);

  div.innerHTML = `
    <div class="chat-avatar">${avatar}</div>
    <div class="chat-bubble">${formatted}</div>
  `;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

function formatChatText(text) {
  return escapeHtml(text)
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, `<code style="font-family:var(--font-mono);background:rgba(108,99,255,0.15);padding:1px 5px;border-radius:4px">$1</code>`)
    .replace(/\*(.*?)\*/g, '<em style="color:var(--brand-accent)">$1</em>')
    .replace(/\n/g, '<br/>')
    .replace(/•/g, '&bullet;');
}

function appendFormulaChip(formula) {
  const messages = document.getElementById('chatMessages');
  const chip = document.createElement('div');
  chip.style.cssText = `
    margin-left:2rem; display:inline-block; padding:0.3rem 0.75rem;
    background:rgba(108,99,255,0.12); border:1px solid rgba(108,99,255,0.25);
    border-radius:20px; font-family:var(--font-mono); font-size:0.78rem;
    color:var(--brand-primary); cursor:pointer; margin-bottom:0.5rem;
  `;
  chip.textContent = '📐 ' + formula;
  chip.title = 'Click to insert into calculator';
  chip.onclick = () => {
    if (typeof insertFormulaExpr === 'function') insertFormulaExpr(formula);
    else { toast('Formula: ' + formula, 'info', 4000); }
  };
  messages.appendChild(chip);
  messages.scrollTop = messages.scrollHeight;
}

// ── Clear Chat ────────────────────────────────────────────────────────────────
function clearChat() {
  chatHistory = [];
  const msgs = document.getElementById('chatMessages');
  if (!msgs) return;
  msgs.innerHTML = `
    <div class="chat-msg ai-msg">
      <div class="chat-avatar">🤖</div>
      <div class="chat-bubble">Chat cleared! How can I help you with math?</div>
    </div>`;
}

// ── RAG Search ────────────────────────────────────────────────────────────────
async function ragSearch() {
  const query   = document.getElementById('ragQuery')?.value.trim();
  const results = document.getElementById('ragResults');
  if (!query || !results) { toast('Enter a search query', 'warning'); return; }

  results.innerHTML = '<div class="loading-spinner"></div>';

  try {
    const res = await apiFetch('/api/rag/search', {
      method: 'POST',
      body: JSON.stringify({ query, n_results: 6 })
    });
    const data = await res.json();

    if (!data.results?.length) {
      results.innerHTML = `<p style="color:var(--text-secondary);font-size:0.85rem;text-align:center;padding:1rem">No results found for "<em>${escapeHtml(query)}</em>"</p>`;
      return;
    }

    results.innerHTML = data.results.map(r => `
      <div class="rag-result-card">
        <div class="rag-result-text">${escapeHtml(r.text)}</div>
        <div class="rag-result-meta">
          <span>${escapeHtml(r.metadata?.category || r.metadata?.source || 'Knowledge Base')}</span>
          <span class="rag-score">Relevance: ${(r.score * 100).toFixed(0)}%</span>
        </div>
      </div>`).join('');
  } catch (err) {
    results.innerHTML = `<p style="color:#ef4444;font-size:0.85rem;padding:1rem">⚠ Search failed. Please try again.</p>`;
  }
}

// Also support "Ask" mode (full RAG answer generation)
async function ragAsk() {
  const query   = document.getElementById('ragQuery')?.value.trim();
  const results = document.getElementById('ragResults');
  if (!query) return;

  results.innerHTML = '<div class="loading-spinner"></div>';

  try {
    const res = await apiFetch('/api/rag/ask', {
      method: 'POST',
      body: JSON.stringify({ question: query })
    });
    const data = await res.json();

    let html = `
      <div class="rag-result-card" style="border-color:rgba(108,99,255,0.3)">
        <div style="font-size:0.78rem;font-weight:600;color:var(--brand-primary);margin-bottom:0.5rem">🤖 AI Answer</div>
        <div class="rag-result-text">${formatChatText(data.answer || '')}</div>
      </div>`;

    if (data.context_used?.length) {
      html += `<div style="font-size:0.72rem;color:var(--text-muted);margin-top:0.5rem">
        Retrieved ${data.context_used.length} relevant documents from ${data.retrieval_source || 'knowledge base'}
      </div>`;
    }
    results.innerHTML = html;
  } catch (err) {
    results.innerHTML = `<p style="color:#ef4444;font-size:0.85rem;padding:1rem">⚠ Query failed.</p>`;
  }
}

// Enter key in RAG search
document.getElementById('ragQuery')?.addEventListener('keydown', e => {
  if (e.key === 'Enter') {
    if (e.shiftKey) ragAsk();
    else ragSearch();
  }
});

// ── AI Tab Switching (override global) ───────────────────────────────────────
window.switchAITab = function(tabName, btn) {
  document.querySelectorAll('.ai-content').forEach(c => c.classList.remove('active'));
  document.querySelectorAll('.ai-tab').forEach(b => b.classList.remove('active'));
  document.getElementById(`aiTab-${tabName}`)?.classList.add('active');
  if (btn) {
    btn.classList.add('active');
  } else {
    document.querySelectorAll('.ai-tab').forEach(b => {
      if (b.getAttribute('onclick')?.includes(`'${tabName}'`)) b.classList.add('active');
    });
  }
};
