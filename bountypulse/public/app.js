const state = {
  bounties: [],
  stats: null,
};

const els = {
  pool: document.getElementById('stat-pool'),
  count: document.getElementById('stat-count'),
  spam: document.getElementById('stat-spam'),
  updated: document.getElementById('stat-updated'),
  tbody: document.getElementById('bounty-tbody'),
  search: document.getElementById('search-input'),
  source: document.getElementById('source-filter'),
  minAmount: document.getElementById('min-amount-filter'),
  verifiedOnly: document.getElementById('verified-only'),
  form: document.getElementById('subscribe-form'),
  email: document.getElementById('sub-email'),
  stack: document.getElementById('sub-stack'),
  subBtn: document.getElementById('sub-btn'),
  subStatus: document.getElementById('sub-status'),
  payModal: document.getElementById('pay-modal'),
  payModalClose: document.getElementById('pay-modal-close'),
  payRemarkEmail: document.getElementById('pay-remark-email'),
  copyRemarkBtn: document.getElementById('copy-remark-btn'),
  payDoneBtn: document.getElementById('pay-done-btn'),
  altCheckoutLink: document.getElementById('alt-checkout-link'),
  payModalFeedback: document.getElementById('pay-modal-feedback'),
};

function openPayModal(email, checkoutUrl) {
  els.payRemarkEmail.textContent = email;
  els.payModalFeedback.textContent = '';
  if (checkoutUrl) {
    els.altCheckoutLink.href = checkoutUrl;
    els.altCheckoutLink.hidden = false;
  } else {
    els.altCheckoutLink.hidden = true;
  }
  els.payModal.hidden = false;
}

function closePayModal() {
  els.payModal.hidden = true;
}

els.payModalClose.addEventListener('click', closePayModal);
els.payModal.addEventListener('click', (e) => {
  if (e.target === els.payModal) closePayModal();
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !els.payModal.hidden) closePayModal();
});

els.copyRemarkBtn.addEventListener('click', async () => {
  const txt = els.payRemarkEmail.textContent.trim();
  try {
    await navigator.clipboard.writeText(txt);
    els.copyRemarkBtn.textContent = '已复制 ✓';
    setTimeout(() => { els.copyRemarkBtn.textContent = '复制'; }, 1800);
  } catch {
    els.payModalFeedback.textContent = '请手动复制上方邮箱：' + txt;
  }
});

els.payDoneBtn.addEventListener('click', () => {
  els.payModalFeedback.textContent = '✓ 已登记！核对微信备注邮箱后将立刻向 ' + els.payRemarkEmail.textContent + ' 开通 Pro 通道。';
});

function fmtMoney(n) {
  return '$' + Number(n || 0).toLocaleString('en-US', { maximumFractionDigits: 0 });
}

function escapeHtml(str) {
  return String(str || '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function renderTable() {
  const q = els.search.value.trim().toLowerCase();
  const src = els.source.value;
  const minAmt = Number(els.minAmount.value || 0);
  const verifiedOnly = els.verifiedOnly.checked;

  const filtered = state.bounties.filter((b) => {
    if (verifiedOnly && !b.verified_payout) return false;
    if (src !== 'all' && b.source !== src) return false;
    if (b.amount_usd < minAmt) return false;
    if (q) {
      const hay = `${b.title} ${b.org} ${b.language} ${b.source} ${(b.tags || []).join(' ')}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (!filtered.length) {
    els.tbody.innerHTML = '<tr><td colspan="6" class="loading-cell">No bounties match your current filters.</td></tr>';
    return;
  }

  els.tbody.innerHTML = filtered
    .map((b) => {
      const verifiedTag = b.verified_payout
        ? '<span class="tag tag-verified">✓ Verified Payout</span>'
        : '<span class="tag">Unverified</span>';
      const tagsHtml = (b.tags || [])
        .slice(0, 3)
        .map((t) => `<span class="tag">${escapeHtml(t)}</span>`)
        .join('');

      return `
        <tr>
          <td class="amount-cell">
            ${fmtMoney(b.amount_usd)}
            <span class="token-sub">${escapeHtml(b.token)}</span>
          </td>
          <td><span class="ev-badge">${fmtMoney(b.ev_usd)} EV</span></td>
          <td>
            <span class="org-name">${escapeHtml(b.org)}</span>
            <span class="source-meta">${escapeHtml(b.source)} · ${escapeHtml(b.language)}</span>
          </td>
          <td>
            <div class="issue-title">${escapeHtml(b.title)}</div>
            <div class="tag-row">${verifiedTag}${tagsHtml}</div>
          </td>
          <td class="comp-text">${escapeHtml(b.competition_label)}</td>
          <td>
            <a class="btn btn-secondary btn-sm" href="${escapeHtml(b.url)}" target="_blank" rel="noopener noreferrer">Open ↗</a>
          </td>
        </tr>
      `;
    })
    .join('');
}

async function loadData() {
  try {
    const res = await fetch('data/bounties.json?t=' + Date.now());
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const data = await res.json();
    state.bounties = data.bounties || [];
    state.stats = data.stats || {};

    els.pool.textContent = fmtMoney(state.stats.total_pool_usd);
    els.count.textContent = `${state.stats.active_count || 0} (${state.stats.verified_count || 0} verified)`;
    els.spam.textContent = `${state.stats.spam_filtered_count || 0} blocked`;
    els.updated.textContent = (data.generated_at || '').replace('T', ' ').slice(0, 16) + ' UTC';
    renderTable();
  } catch (err) {
    els.tbody.innerHTML = `<tr><td colspan="6" class="loading-cell">Failed to load live feed: ${escapeHtml(err.message)}</td></tr>`;
  }
}

['input', 'change'].forEach((evt) => {
  els.search.addEventListener(evt, renderTable);
  els.source.addEventListener(evt, renderTable);
  els.minAmount.addEventListener(evt, renderTable);
  els.verifiedOnly.addEventListener(evt, renderTable);
});

els.form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const email = els.email.value.trim();
  const stack = els.stack.value.trim();
  if (!email) return;

  els.subBtn.disabled = true;
  els.subStatus.textContent = 'Saving your Pro Sniper seat...';
  try {
    const res = await fetch('/api/subscribe', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, stack }),
    });
    const out = await res.json();
    if (!res.ok) throw new Error(out.error || 'Request failed');
    els.subStatus.textContent = '✓ 已登记邮箱 ' + email + '，请在弹窗中完成微信扫码付款。';
    openPayModal(email, out.checkout_url || null);
  } catch (err) {
    els.subStatus.textContent = 'Could not submit: ' + err.message;
  } finally {
    els.subBtn.disabled = false;
  }
});

loadData();
