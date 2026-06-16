// Docker: nginx proxies /api -> backend:8000 | Local dev: direct port 8000
const API = (window.location.port === "5500") ? "http://localhost:8000" : "/api";

async function search() {
  const question = document.getElementById("question-input").value.trim();
  if (!question) return;

  setLoading(true);
  hideError();
  hide("results");

  // Step 1 status
  setStatus("Searching Wikipedia for top articles...");
  show("loading-status");

  try {
    // Small delay so user sees status messages
    await delay(600);
    setStatus("Loading articles, chunking and embedding with Gemini...");

    const res = await fetch(`${API}/search-and-answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    await delay(400);
    setStatus("Retrieving relevant context from ChromaDB...");
    await delay(400);

    let data;
    try { data = await res.json(); } catch { data = {}; }

    if (!res.ok) {
      showError(data.detail || `Server error (${res.status}). Check the backend terminal.`);
      return;
    }

    setStatus("Generating answer with Gemini...");
    await delay(300);

    renderResults(data);
    show("results");

  } catch (err) {
    showError(`Network error: Cannot reach backend at ${API}. Is uvicorn running?`);
  } finally {
    hide("loading-status");
    setLoading(false);
  }
}

function renderResults(data) {
  // Answer
  document.getElementById("answer-text").textContent = data.answer;

  // Sources
  const panel = document.getElementById("sources-panel");
  panel.innerHTML = data.sources
    .map((s, i) => `<div class="source-item"><span class="source-num">[${i + 1}]</span>${escapeHtml(s)}</div>`)
    .join("");
  panel.classList.remove("open");
  document.querySelector(".sources-toggle").textContent = `Show sources (${data.sources.length})`;

  // Article count header
  document.getElementById("articles-count").textContent =
    `${data.articles.length} Wikipedia articles searched — ${data.total_chunks} chunks vectorized`;

  // Article cards
  const grid = document.getElementById("articles-grid");
  grid.innerHTML = data.articles
    .map((a, i) => `
      <div class="article-card">
        <div class="article-num">Article ${i + 1}</div>
        <div class="article-title">${escapeHtml(a.title)}</div>
        <div class="article-summary">${escapeHtml(a.summary)}</div>
        <div class="article-footer">
          <span class="chunk-badge">${a.chunks} chunks</span>
          <a class="wiki-link" href="${a.url}" target="_blank" rel="noopener">Wikipedia &#8599;</a>
        </div>
      </div>
    `)
    .join("");
}

function toggleSources(id, btn) {
  const panel = document.getElementById(id);
  const isOpen = panel.classList.toggle("open");
  btn.textContent = isOpen
    ? "Hide sources"
    : `Show sources (${panel.children.length})`;
}

// ── Helpers ───────────────────────────────────────────────────

function setLoading(on) {
  document.getElementById("search-btn").disabled = on;
  document.getElementById("btn-text").textContent = on ? "Searching..." : "Search & Answer";
  document.getElementById("btn-spinner").classList.toggle("hidden", !on);
}

function setStatus(msg) {
  document.getElementById("status-text").textContent = msg;
}

function show(id) { document.getElementById(id).classList.remove("hidden"); }
function hide(id) { document.getElementById(id).classList.add("hidden"); }

function showError(msg) {
  const el = document.getElementById("search-error");
  el.textContent = msg;
  el.classList.remove("hidden");
}

function hideError() {
  document.getElementById("search-error").classList.add("hidden");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}
