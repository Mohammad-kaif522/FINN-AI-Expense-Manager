const CATS = {Food:'#d9822b',Transport:'#2f7da8',Shopping:'#9b5da5',Bills:'#5b6b73',Health:'#c4453c',Fun:'#3e9c6b',Education:'#b8960f',Other:'#8a9a94'};
let cur = new Date(), data = null;
const $ = id => document.getElementById(id);
const inr = n => '₹' + Math.round(n).toLocaleString('en-IN');
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const mkey = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0');

async function api(path, opts = {}) {
  const r = await fetch('/api' + path, {headers: {'Content-Type': 'application/json'}, ...opts});
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw new Error(typeof e.detail === 'string' ? e.detail : 'Something went wrong. Try again.');
  }
  return r.status === 204 ? null : r.json();
}

async function refresh() {
  try { data = await api('/summary?month=' + mkey(cur)); render(); $('aiText').textContent = ''; }
  catch (e) { $('parsed').innerHTML = '<span class="err">Can’t reach the Finn server. Start it with python run.py</span>'; }
}

function render() {
  const tb = Object.values(data.budgets).reduce((a, b) => a + b, 0);
  $('monthName').textContent = cur.toLocaleString('en-IN', {month: 'long', year: 'numeric'});
  const base = tb > 0 ? tb : data.income, left = base - data.spent;
  $('left').textContent = (left < 0 ? '−' : '') + inr(Math.abs(left));
  $('left').className = 'left num' + (left < 0 ? ' neg' : '');
  $('stats').innerHTML = `<div><b>${inr(data.income)}</b><span>Income</span></div><div><b>${inr(data.spent)}</b><span>Spent</span></div><div><b>${tb > 0 ? inr(tb) : 'Not set'}</b><span>Total budget</span></div>`;
  const max = Math.max(data.spent, tb, 1), cats = Object.entries(data.by_category).sort((a, b) => b[1] - a[1]);
  $('bar').innerHTML = cats.map(([c, v]) => `<i style="width:${v / max * 100}%;background:${CATS[c] || CATS.Other}" title="${esc(c)}: ${inr(v)}"></i>`).join('') + (tb > 0 ? `<span class="marker" style="left:calc(${tb / max * 100}% - 1px)"></span>` : '');
  $('markerLbl').textContent = tb > 0 ? `Black line marks your ${inr(tb)} budget.` : (data.income > 0 ? 'Showing spend against income. Set category limits below for a real budget.' : '');
  $('legend').innerHTML = cats.map(([c, v]) => `<span><i class="dot" style="background:${CATS[c] || CATS.Other}"></i>${esc(c)} ${inr(v)}</span>`).join('');
  $('insights').innerHTML = data.insights.map(i => `<li class="${i.warn ? 'warn' : ''}">${esc(i.text)}</li>`).join('');
  $('budgets').innerHTML = Object.keys(CATS).map(c => {
    const s = data.by_category[c] || 0, l = data.budgets[c] || 0, p = l ? Math.min(s / l, 1) * 100 : (s ? 100 : 0);
    return `<div class="budget"><span>${c}</span><div class="track"><i style="width:${p}%;background:${l && s > l ? 'var(--bad)' : CATS[c]};opacity:${l ? 1 : .35}"></i></div><button class="limit" data-cat="${c}" aria-label="Set ${c} limit">${inr(s)}${l ? ' / ' + inr(l) : ' · set limit'}</button></div>`;
  }).join('');
  $('rows').innerHTML = data.transactions.map(x => `<tr><td>${x.date.slice(8)}/${x.date.slice(5, 7)}</td><td>${esc(x.description)}</td><td>${x.type === 'in' ? 'Income' : `<select data-id="${x.id}" aria-label="Category">${Object.keys(CATS).map(c => `<option${c === x.category ? ' selected' : ''}>${c}</option>`).join('')}</select>`}</td><td class="amt ${x.type}">${x.type === 'in' ? '+' : ''}${inr(x.amount)}</td><td><button class="x" data-del="${x.id}" aria-label="Delete">×</button></td></tr>`).join('');
  $('empty').hidden = data.transactions.length > 0;
}

async function add() {
  const text = $('quick').value.trim(); if (!text) return;
  try {
    const t = await api('/transactions/quick', {method: 'POST', body: JSON.stringify({text})});
    $('quick').value = '';
    cur = new Date(t.date + 'T00:00:00');
    await refresh();
    $('parsed').textContent = `Added ${t.description}, ${inr(t.amount)}, ${t.type === 'in' ? 'income' : t.category}. Change the category in the list if it’s wrong.`;
  } catch (e) { $('parsed').innerHTML = `<span class="err">${esc(e.message)}</span>`; }
}

$('addBtn').onclick = add;
$('quick').onkeydown = e => { if (e.key === 'Enter') add(); };
$('prev').onclick = () => { cur = new Date(cur.getFullYear(), cur.getMonth() - 1, 1); refresh(); };
$('next').onclick = () => { cur = new Date(cur.getFullYear(), cur.getMonth() + 1, 1); refresh(); };
$('aiBtn').onclick = async () => {
  $('aiText').textContent = 'Thinking…';
  try {
    const r = await api('/ai/advice?month=' + mkey(cur));
    $('aiText').textContent = r.advice + (r.source === 'local' ? '\n\n(Add ANTHROPIC_API_KEY to .env for personalised AI advice.)' : '');
  } catch (e) { $('aiText').textContent = e.message; }
};
$('demo').onclick = async () => { await api('/demo', {method: 'POST'}); cur = new Date(); refresh(); };
$('reset').onclick = async () => { if (confirm('Delete all transactions and budgets?')) { await api('/data', {method: 'DELETE'}); refresh(); } };
document.addEventListener('click', async e => {
  const del = e.target.dataset.del;
  if (del) { await api('/transactions/' + del, {method: 'DELETE'}); refresh(); }
  const c = e.target.dataset.cat;
  if (c) {
    const v = prompt(`Monthly limit for ${c} in ₹ (0 to remove)`, data.budgets[c] || '');
    if (v !== null) { await api('/budgets/' + c, {method: 'PUT', body: JSON.stringify({monthly_limit: Math.max(0, parseFloat(v) || 0)})}); refresh(); }
  }
});
document.addEventListener('change', async e => {
  const id = e.target.dataset.id;
  if (id) { await api('/transactions/' + id, {method: 'PATCH', body: JSON.stringify({category: e.target.value})}); refresh(); }
});
refresh();
