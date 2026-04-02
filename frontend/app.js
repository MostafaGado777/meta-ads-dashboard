const accountSelect = document.getElementById('accountSelect');
const fromDate = document.getElementById('fromDate');
const toDate = document.getElementById('toDate');
const refreshBtn = document.getElementById('refreshBtn');
const syncBtn = document.getElementById('syncBtn');
const syncInfo = document.getElementById('syncInfo');
let trendChart;

function fmt(n){ return `${Number(n || 0).toLocaleString(undefined,{maximumFractionDigits:2})} EGP`; }

async function fetchJSON(url, opts) {
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function loadAccounts(){
  const rows = await fetchJSON('/api/accounts');
  accountSelect.innerHTML = rows.map(r => `<option value="${r.account_id}">${r.account_name} (${r.account_id})</option>`).join('');
}

function selectedAccounts(){
  return Array.from(accountSelect.selectedOptions).map(o => o.value);
}

function queryParams(){
  const p = new URLSearchParams();
  if (fromDate.value) p.set('date_from', fromDate.value);
  if (toDate.value) p.set('date_to', toDate.value);
  const acc = selectedAccounts();
  if (acc.length) p.set('account_ids', acc.join(','));
  return p.toString();
}

function renderKPIs(k){
  const el = document.getElementById('kpis');
  el.innerHTML = [
    ['Spend', fmt(k.spend_egp)],
    ['Revenue', fmt(k.revenue_egp)],
    ['ROAS', Number(k.roas).toFixed(2)],
    ['CPA', fmt(k.cpa_egp)],
    ['CTR', `${Number(k.ctr).toFixed(2)}%`],
    ['CPC', fmt(k.cpc_egp)]
  ].map(([t,v])=>`<div class="kpi"><div>${t}</div><div class="v">${v}</div></div>`).join('');
}

function renderTrend(trend){
  const ctx = document.getElementById('trendChart');
  if (trendChart) trendChart.destroy();
  trendChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: trend.map(t=>t.date_start),
      datasets: [
        {label:'Spend (EGP)', data:trend.map(t=>t.spend_egp), borderColor:'#2563eb'},
        {label:'ROAS', data:trend.map(t=>t.roas), borderColor:'#16a34a'}
      ]
    }
  });
}

function renderFunnel(f){
  document.getElementById('funnel').innerHTML = `
    <div>Impressions: ${f.impressions.toLocaleString()}</div>
    <div>Clicks: ${f.clicks.toLocaleString()}</div>
    <div>LPV: ${f.landing_page_views.toLocaleString()}</div>
    <div>Add To Cart: ${f.adds_to_cart.toLocaleString()}</div>
    <div>Checkout Initiated: ${f.checkouts_initiated.toLocaleString()}</div>
    <div>Purchases: ${f.purchases.toLocaleString()}</div>
  `;
}

function renderTable(id, rows){
  document.getElementById(id).innerHTML = `
    <tr><th>Creative</th><th>Class</th><th>Spend</th><th>ROAS</th><th>CTR</th><th>Diag</th></tr>
    ${rows.map(r=>`<tr><td>${r.creative_name}</td><td>${r.classification}</td><td>${fmt(r.spend_egp)}</td><td>${Number(r.roas).toFixed(2)}</td><td>${Number(r.ctr).toFixed(2)}%</td><td>${r.diagnosis}</td></tr>`).join('')}
  `;
}

async function refresh(){
  const q = queryParams();
  const data = await fetchJSON(`/api/dashboard?${q}`);
  renderKPIs(data.kpis);
  renderTrend(data.trend);
  renderFunnel(data.funnel);
  renderTable('winners', data.winners);
  renderTable('losers', data.losers);
  document.getElementById('alerts').innerHTML = data.alerts.map(a=>`<li>${a}</li>`).join('');
  syncInfo.textContent = `Last successful sync: ${data.last_successful_sync || 'N/A'} | Currency: ${data.currency}`;

  const analysis = await fetchJSON(`/api/analysis?${q}`);
  document.getElementById('analysis').textContent =
`A) Executive Snapshot\n${analysis.executive_snapshot}\n\nB) Top Insights\n- ${analysis.top_insights.join('\n- ')}\n\nC) Creative Winners\n- ${analysis.creative_winners.join('\n- ')}\n\nD) Creative Losers\n- ${analysis.creative_losers.join('\n- ')}\n\nE) Next Actions\n- ${analysis.next_actions.join('\n- ')}\n\nF) Budget Reallocation Suggestions\n- ${analysis.budget_reallocation.join('\n- ')}`;
}

async function runSync(){
  syncInfo.textContent = 'Running sync...';
  const body = {
    account_ids: selectedAccounts().length ? selectedAccounts() : null,
    date_from: fromDate.value || null,
    date_to: toDate.value || null,
  };
  await fetchJSON('/api/sync', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});
  await refresh();
}

refreshBtn.onclick = refresh;
syncBtn.onclick = runSync;

(async function init(){
  const y = new Date();
  y.setDate(y.getDate()-1);
  const y2 = y.toISOString().slice(0,10);
  fromDate.value = y2;
  toDate.value = y2;
  await loadAccounts();
  await refresh();
})();
