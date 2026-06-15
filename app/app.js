const $ = (s) => document.querySelector(s);
const nf = new Intl.NumberFormat('fr-FR');
const nf0 = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 });
let chart;

const seuilEl = $('#seuil');
const seuilVal = $('#seuilVal');

async function api(path) {
  const r = await fetch(path);
  const data = await r.json().catch(() => ({ error: 'réponse invalide' }));
  if (!r.ok) throw new Error(data.error || ('HTTP ' + r.status));
  return data;
}

function renderKpis(k) {
  $('#k-tx').textContent = nf.format(k.transactions);
  $('#k-al').textContent = nf.format(k.alertes);
  $('#k-expo').textContent = nf0.format(k.exposition);
  $('#k-taux').textContent = (k.taux_fraude_pct ?? 0).toFixed(3) + ' %';
}

function renderTable(rows) {
  const tb = $('#alerts tbody');
  tb.innerHTML = '';
  if (!rows.length) {
    tb.innerHTML = '<tr><td colspan="7" style="color:var(--ink-faint)">Aucune alerte à ce seuil.</td></tr>';
    return;
  }
  for (const r of rows) {
    const tr = document.createElement('tr');
    const pct = (r.score * 100).toFixed(1);
    const col = r.score >= 0.8 ? 'var(--danger)' : r.score >= 0.5 ? 'var(--warn)' : 'var(--ink-soft)';
    tr.innerHTML = `
      <td class="mono">${r.id}</td>
      <td><span class="tag-type">${r.type}</span></td>
      <td class="num">${nf0.format(r.amount)}</td>
      <td class="mono">${r.name_orig}</td>
      <td class="mono">${r.name_dest}</td>
      <td class="num score" style="color:${col}">${pct}%</td>
      <td>${Number(r.is_fraud) === 1 ? '<span class="badge fraude">fraude</span>' : ''}</td>`;
    tr.onclick = () => showDetail(r.id);
    tb.appendChild(tr);
  }
}

function renderChart(stats) {
  const labels = stats.map((s) => s.type);
  const data = stats.map((s) => Number(s.montant));
  if (chart) chart.destroy();
  chart = new Chart($('#chart'), {
    type: 'bar',
    data: { labels, datasets: [{ data, backgroundColor: '#3B82F6', borderRadius: 6 }] },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#9AA4B2' }, grid: { display: false } },
        y: { ticks: { color: '#9AA4B2' }, grid: { color: '#262E3A' } },
      },
    },
  });
}

async function showDetail(id) {
  try {
    const t = await api('api/transaction.php?id=' + id);
    const pct = ((t.score ?? 0) * 100).toFixed(1);
    const row = (k, v) => `<div class="det-row"><span>${k}</span><span>${v}</span></div>`;
    $('#drawer-body').innerHTML = `
      <div class="gauge"><div style="width:${pct}%"></div></div>
      <p class="mono" style="text-align:center;font-size:1.2rem;margin:4px 0 16px">Score ${pct}%</p>
      ${row('ID', t.id)}
      ${row('Type', t.type)}
      ${row('Montant', nf0.format(t.amount))}
      ${row('Émetteur', t.name_orig)}
      ${row('Solde émetteur (avant → après)', nf0.format(t.oldbalance_orig) + ' → ' + nf0.format(t.newbalance_orig))}
      ${row('Destinataire', t.name_dest)}
      ${row('Solde destinataire (avant → après)', nf0.format(t.oldbalance_dest) + ' → ' + nf0.format(t.newbalance_dest))}
      ${row('Étiquette réelle', Number(t.is_fraud) === 1 ? 'FRAUDE' : 'légitime')}
      <h3 style="margin:18px 0 8px;font-size:.95rem">Signaux explicatifs</h3>
      <span class="signal ${Number(t.compte_vide) ? 'on' : ''}">Compte émetteur vidé : ${Number(t.compte_vide) ? 'oui' : 'non'}</span>
      <span class="signal ${Math.abs(Number(t.err_orig)) > 0.01 ? 'on' : ''}">Incohérence solde : ${nf.format(t.err_orig)}</span>
      <span class="signal">Montant / solde : ${t.ratio_solde}</span>`;
    $('#drawer').classList.add('open');
    $('#overlay').classList.add('show');
  } catch (e) {
    alert('Erreur : ' + e.message);
  }
}

function closeDrawer() {
  $('#drawer').classList.remove('open');
  $('#overlay').classList.remove('show');
}

async function refresh() {
  const s = seuilEl.value;
  seuilVal.textContent = (+s).toFixed(2);
  $('#status').textContent = 'Chargement…';
  try {
    const [k, alerts, stats] = await Promise.all([
      api('api/kpis.php?seuil=' + s),
      api('api/alerts.php?seuil=' + s + '&limit=100'),
      api('api/stats.php?seuil=' + s),
    ]);
    renderKpis(k);
    renderTable(alerts);
    renderChart(stats);
    $('#status').textContent = '';
  } catch (e) {
    $('#status').textContent = 'Erreur : ' + e.message + ' — la base est-elle remplie et les scores calculés (phase 2) ?';
  }
}

seuilEl.addEventListener('input', () => (seuilVal.textContent = (+seuilEl.value).toFixed(2)));
seuilEl.addEventListener('change', refresh);
$('#refresh').addEventListener('click', refresh);
$('#closeDrawer').addEventListener('click', closeDrawer);
$('#overlay').addEventListener('click', closeDrawer);
refresh();
