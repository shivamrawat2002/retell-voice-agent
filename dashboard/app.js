/* ──────────────────────────────────────────────────────────────
   app.js  –  RetellAI Dashboard frontend logic
   ────────────────────────────────────────────────────────────── */

const API = '';   // same origin

let allProducts = [];

// ── Section routing ──────────────────────────────────────────
function showSection(name) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.getElementById(`section-${name}`).classList.add('active');
  document.getElementById(`nav-${name}`).classList.add('active');

  const titles = {
    products: ['Product Catalog',  'Live data from products.xlsx — ask questions via phone'],
    calls:    ['Call Logs',        'Real-time call history from your RetellAI agent'],
    setup:    ['Setup Guide',      'Step-by-step instructions to go live'],
  };
  document.getElementById('page-title').textContent    = titles[name][0];
  document.getElementById('page-subtitle').textContent = titles[name][1];

  if (name === 'calls') loadCallLogs();
}

// ── Products ─────────────────────────────────────────────────
async function loadProducts() {
  try {
    const res  = await fetch(`${API}/api/products`);
    allProducts = await res.json();
    renderTable(allProducts);
  } catch (e) {
    document.getElementById('products-body').innerHTML =
      `<tr><td colspan="7" class="loading-cell" style="color:#f87171">⚠️ Failed to load products. Is the server running?</td></tr>`;
  }
}

async function loadStats() {
  try {
    const res  = await fetch(`${API}/api/stats`);
    const data = await res.json();
    const stock = data.stock_summary || {};

    // Remove shimmer
    document.querySelectorAll('.stat-card').forEach(c => c.classList.remove('shimmer'));

    document.getElementById('stat-total-val').textContent  = data.total_products ?? '—';
    document.getElementById('stat-instock-val').textContent= stock['In Stock']     ?? 0;
    document.getElementById('stat-low-val').textContent    = stock['Low Stock']    ?? 0;
    document.getElementById('stat-oos-val').textContent    = stock['Out of Stock'] ?? 0;

    const avg = data.avg_price;
    document.getElementById('stat-avg-val').textContent =
      avg ? '₹' + avg.toLocaleString('en-IN') : '—';

    // Populate category filter
    const cats = data.categories || [];
    const sel  = document.getElementById('cat-filter');
    cats.forEach(c => {
      const opt = document.createElement('option');
      opt.value = c; opt.textContent = c;
      sel.appendChild(opt);
    });
  } catch { /* ignore */ }
}

function renderTable(products) {
  const tbody = document.getElementById('products-body');
  if (!products.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="loading-cell">No products found.</td></tr>';
    return;
  }
  tbody.innerHTML = products.map(p => {
    const stockClass = p['Stock Status'] === 'In Stock'  ? 'in'
                     : p['Stock Status'] === 'Low Stock' ? 'low' : 'out';
    const price = Number(p['Price (INR)'] || 0).toLocaleString('en-IN');
    const rating = p['Rating'] ?? '—';
    const desc   = (p['Description'] || '').slice(0, 110) + ((p['Description'] || '').length > 110 ? '…' : '');
    return `
    <tr>
      <td><span class="sku-tag">${p['SKU'] || ''}</span></td>
      <td><span class="product-name">${p['Product Name'] || ''}</span></td>
      <td><span class="cat-badge">${p['Category'] || ''}</span></td>
      <td><span class="price-val">₹${price}</span></td>
      <td><span class="stock-badge ${stockClass}">${p['Stock Status'] || ''}</span></td>
      <td>
        <span class="rating-val">
          <span class="star">★</span>${rating}
        </span>
      </td>
      <td class="desc-cell">${desc}</td>
    </tr>`;
  }).join('');
}

// ── Filtering ─────────────────────────────────────────────────
function filterTable() {
  const q     = document.getElementById('search-input').value.toLowerCase();
  const cat   = document.getElementById('cat-filter').value;
  const stock = document.getElementById('stock-filter').value;

  const filtered = allProducts.filter(p => {
    const matchQ     = !q || JSON.stringify(p).toLowerCase().includes(q);
    const matchCat   = !cat   || p['Category']     === cat;
    const matchStock = !stock || p['Stock Status']  === stock;
    return matchQ && matchCat && matchStock;
  });
  renderTable(filtered);
}

// ── Reload data ───────────────────────────────────────────────
async function reloadData() {
  const btn = document.getElementById('reload-btn');
  btn.disabled = true;
  btn.innerHTML = `<div class="spinner" style="width:13px;height:13px;border-width:2px"></div> Reloading…`;
  try {
    await fetch(`${API}/api/reload-data`, { method: 'POST' });
    await Promise.all([loadProducts(), loadStats()]);
    showToast('✅ Data reloaded from Excel file');
  } catch {
    showToast('⚠️ Failed to reload data', 'error');
  }
  btn.disabled = false;
  btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg> Reload Data`;
}

// ── Call Logs ─────────────────────────────────────────────────
async function loadCallLogs() {
  const container = document.getElementById('calls-list');
  try {
    const res  = await fetch(`${API}/api/call-logs`);
    const logs = await res.json();

    document.getElementById('call-count-badge').textContent =
      logs.length === 1 ? '1 call' : `${logs.length} calls`;

    if (!logs.length) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.15 12a19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 3.07 1h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L7.09 8.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 21 16z"/></svg>
          </div>
          <p>No calls yet.</p>
          <small>Make a web call from the RetellAI dashboard to see logs here.</small>
        </div>`;
      return;
    }

    container.innerHTML = logs.map(log => {
      const statusClass = log.status === 'active' ? 'active' : 'ended';
      const startedAt   = log.started_at ? new Date(log.started_at).toLocaleString() : '—';
      const duration    = log.duration   ? `${log.duration}s` : '—';
      const transcript  = log.transcript || [];

      const transcriptHtml = transcript.length
        ? `<div class="transcript-wrap">${transcript.map(t => `
            <div class="transcript-msg">
              <span class="msg-role ${t.role}">${t.role === 'agent' ? '🤖 Agent' : '👤 User'}</span>
              <span class="msg-text">${escHtml(t.content || '')}</span>
            </div>`).join('')}</div>`
        : '';

      return `
      <div class="call-card">
        <div class="call-card-header">
          <span class="call-id-text">📞 ${log.call_id}</span>
          <span class="call-status-badge ${statusClass}">${log.status === 'active' ? '🟢 Active' : '⚫ Ended'}</span>
        </div>
        <div class="call-meta">
          <span>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            ${startedAt}
          </span>
          ${log.duration ? `<span>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 3l14 9-14 9V3z"/></svg>
            Duration: ${duration}
          </span>` : ''}
        </div>
        ${transcriptHtml}
      </div>`;
    }).join('');
  } catch {
    container.innerHTML = `<div class="empty-state"><p style="color:#f87171">⚠️ Failed to load call logs.</p></div>`;
  }
}

// ── Toast notifications ───────────────────────────────────────
function showToast(msg, type = 'success') {
  const t = document.createElement('div');
  t.style.cssText = `
    position:fixed; bottom:24px; right:24px; z-index:9999;
    background:${type === 'error' ? '#1f1015' : '#0f1a12'};
    border:1px solid ${type === 'error' ? 'rgba(239,68,68,.35)' : 'rgba(34,197,94,.35)'};
    color:${type === 'error' ? '#f87171' : '#4ade80'};
    padding:12px 20px; border-radius:10px;
    font-size:13px; font-weight:600;
    box-shadow:0 8px 32px rgba(0,0,0,.4);
    animation: slideUp .3s ease;
  `;
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3000);
}

// ── Server health check ───────────────────────────────────────
async function checkServerHealth() {
  const dot = document.querySelector('.status-dot');
  const pill = document.getElementById('server-status');
  try {
    await fetch(`${API}/api/stats`);
    dot.classList.add('active');
    pill.innerHTML = `<span class="status-dot active"></span>Server Online`;
  } catch {
    dot.classList.remove('active');
    pill.innerHTML = `<span class="status-dot"></span>Server Offline`;
  }
}

// ── Utils ─────────────────────────────────────────────────────
function escHtml(str) {
  return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

// ── Init ──────────────────────────────────────────────────────
(async function init() {
  await Promise.all([loadProducts(), loadStats()]);
  checkServerHealth();
  // Auto-refresh call logs every 10s if on calls page
  setInterval(() => {
    const callsSection = document.getElementById('section-calls');
    if (callsSection.classList.contains('active')) loadCallLogs();
  }, 10_000);
  // Health check every 30s
  setInterval(checkServerHealth, 30_000);
})();
