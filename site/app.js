/* Physical AI Atlas — app. Data: window.ATLAS_DATA (inlined build) or data/atlas.json (repo build). */
(function () {
'use strict';
const CFG = Object.assign({ repo: 'https://github.com/Jiaqian-Janelle/MARKET', waitlistUrl: '', analytics: null }, window.ATLAS_CONFIG || {});

// ---------- helpers ----------
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { } }
};
function toast(msg) { const t = document.createElement('div'); t.className = 'toast'; t.textContent = msg; document.body.appendChild(t); setTimeout(() => t.remove(), 2600); }

// ---------- privacy-first analytics (opt-in; no-op unless configured AND the visitor consents) ----------
const Analytics = {
  consent: store.get('atlas_consent', null),
  track(name, props) {
    if (!CFG.analytics || this.consent !== 'yes') return;
    const ev = { name, props: props || {}, ts: Date.now(), path: location.hash || '#explore' };
    try {
      if (CFG.analytics.provider === 'plausible' && window.plausible) window.plausible(name, { props: ev.props });
      else if (CFG.analytics.provider === 'umami' && window.umami) window.umami.track(name, ev.props);
      else if (CFG.analytics.provider === 'endpoint' && CFG.analytics.url && navigator.sendBeacon) navigator.sendBeacon(CFG.analytics.url, JSON.stringify(ev));
    } catch (e) { }
  },
  banner() {
    if (!CFG.analytics || this.consent) return;
    const b = document.createElement('div'); b.className = 'consent';
    b.innerHTML = '<div><b>Help shape the Atlas?</b> We would like to count which companies, investors and filters people use, with no names, emails or cross-site tracking. <a href="#about">Details</a></div><div class="cta"><button class="btn primary" data-c="yes">Allow anonymous usage stats</button><button class="btn" data-c="no">No thanks</button></div>';
    b.addEventListener('click', e => { const c = e.target.dataset.c; if (!c) return; this.consent = c; store.set('atlas_consent', c); b.remove(); if (c === 'yes') this.track('consent_granted'); });
    document.body.appendChild(b);
  }
};

let GROUP = {}, GROUP_NAME = {};
const STAGE_ORDER = ['seed', 'early', 'late', 'pipeline', 'public', 'acq', 'big', 'gov', 'undisc', 'dead'];
const STAGE_COL = { seed: '#F8DFA8', early: '#F2B84B', late: '#C9861C', pipeline: '#B7DDF8', public: '#5FB3F0', acq: '#2F6E9E', big: '#7F8B96', gov: '#B9B3A6', undisc: '#3A4752', dead: '#26313A' };
const EDGE_LABEL = { invest: 'investor', lead: 'lead investor', acquired: 'acquired by', spinout: 'spun out of', parent: 'owned by', stake: 'stake held by', partner: 'Partner of', customer: 'Customer:' };

let A, FIELD = null, byId = {}, adj = {}, layerName = {};

function boot(data) {
  A = data;
  FIELD = window.ATLAS_FIELD || FIELD;
  A.layers.forEach(l => { layerName[l.key] = l.name; GROUP[l.key] = l.group; });
  A.groups.forEach(g => GROUP_NAME[g.key] = g.name);
  A.companies.forEach(c => { c.type = 'company'; byId[c.id] = c; });
  A.investors.forEach(i => { i.type = 'investor'; byId[i.id] = i; });
  A.corporates.forEach(k => { k.type = 'corporate'; byId[k.id] = k; });
  A.edges.forEach(e => { (adj[e.s] = adj[e.s] || []).push(e); (adj[e.t] = adj[e.t] || []).push(e); });
  renderHero(); renderNews(); renderTerminal(); renderMarketState(); renderAnalysis(); renderPredict(); renderRobotData(); renderDataOverview(); renderTalent(); renderLearn(); renderMarket(); renderCompanies(); renderInvestors(); renderForecasts(); renderPro(); renderAbout();
  route();  // show the right view first, so the graph is only fitted when it is visible
  initGraph();
  window.addEventListener('hashchange', () => { route(); if (location.hash === '#about') window.scrollTo(0, 0); });
  Analytics.banner();
}

// ---------- routing ----------
const VIEWS = ['terminal', 'analysis', 'exchange', 'predict', 'robotdata', 'dataov', 'talent', 'learn', 'explore', 'news', 'market', 'companies', 'investors', 'forecasts', 'pro', 'about'];
function route() {
  let v = (location.hash || '#terminal').slice(1);
  if (!VIEWS.includes(v) || (v === 'robotdata' && !A.robotdata) || (v === 'dataov' && !A.rdoverview)) v = 'terminal';
  VIEWS.forEach(x => { const el = document.getElementById('v-' + x); if (el) el.hidden = x !== v; });
  document.querySelectorAll('nav.tabs a').forEach(a => a.setAttribute('aria-current', a.dataset.v === v ? 'page' : 'false'));
  if (v === 'exchange') { const f = document.getElementById('xc-frame'); if (f && !f.getAttribute('src')) f.setAttribute('src', 'exchange.html'); }
  if (v === 'explore' && G.svg) G.resize();
  if (v === 'terminal' && G.termRedraw) G.termRedraw();
  if (v === 'analysis' && G.anaRedraw) G.anaRedraw();
  if (v === 'talent' && G.talRedraw) G.talRedraw();
  Analytics.track('view', { view: v });
}

// ---------- robot data directory (public subset of the private census) ----------
function renderRobotData() {
  const R = A.robotdata; if (!R) return;
  document.querySelector('nav.tabs a[data-v="robotdata"]').hidden = false;
  const L = R.records || [], CAT = R.categories || {};
  $('#rd-asof').textContent = R.as_of || '';
  const fmtN = n => n == null ? '—' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e4 ? Math.round(n / 1e3) + 'k' : n >= 1e3 ? (n / 1e3).toFixed(1) + 'k' : String(n);
  const hrs = L.reduce((a, r) => a + (r.hours || 0), 0), open = L.filter(r => r.license).length;
  $('#rd-kpis').innerHTML = [[L.length, 'companies and datasets'], [Object.keys(CAT).length, 'categories'], [new Set(L.map(r => r.region)).size, 'regions'], [fmtN(hrs), 'hours published'], [open, 'with a stated licence'], [L.filter(r => r.funding).length, 'with disclosed funding']].map(([v, k]) => `<div class="kpi"><div class="v mono">${esc(v)}</div><div class="k">${esc(k)}</div></div>`).join('');
  const byCat = Object.keys(CAT).map(k => { const rs = L.filter(r => r.category === k); return [k, rs.length, rs.reduce((a, r) => a + (r.hours || 0), 0)]; }).sort((a, b) => b[1] - a[1]);
  const mx = Math.max(...byCat.map(x => x[1]), 1);
  $('#rd-mix').innerHTML = byCat.map(([k, n, h]) => `<div class="mbar"><span class="bl">${esc(CAT[k])}</span><span class="bt"><i style="width:${n / mx * 100}%"></i></span><span class="bv">${n}</span></div><div class="note" style="margin:-4px 0 2px">${h ? fmtN(h) + ' hours published' : 'no hours published'}</div>`).join('');
  $('#rd-cta').innerHTML = R.access ? `<a class="btn primary" href="${esc(R.access)}" target="_blank" rel="noopener">Request access</a> <span class="note">Access is granted case by case.</span>` : '<span class="note">Access is granted case by case. Contact the maintainer through the homepage linked below.</span>';
  $('#rd-cat').innerHTML = '<option value="">All categories</option>' + Object.entries(CAT).map(([k, n]) => `<option value="${esc(k)}">${esc(n)}</option>`).join('');
  $('#rd-reg').innerHTML = '<option value="">All regions</option>' + [...new Set(L.map(r => r.region).filter(Boolean))].sort().map(r => `<option>${esc(r)}</option>`).join('');
  // ---- landscape map, category overview and open datasets (public facts only) ----
  const REG_C = { 'US': '#338ced', 'China': '#e76624', 'Europe and UK': '#00a888', 'Global': '#9887ef', 'Middle East': '#d28e05', 'Japan': '#c2410c', 'Other': '#e24d8b', 'Not stated': '#8E9AA6' };
  const regC = g => REG_C[g] || '#8E9AA6';
  const CAT_D = {
    teleop_factory: 'Operators drive real robots to record demonstrations, sold as data or as a collection service.',
    egocentric_human: 'First-person video of people doing real tasks, recorded with head- or chest-mounted cameras.',
    wearable_mocap: 'Gloves, wristbands and motion-capture rigs that record hand and body motion.',
    sim_synthetic: 'Simulated scenes and generated trajectories used alongside or instead of real data.',
    platform_annotation: 'Software to store, label, curate and manage robot and sensor data.',
    cn_data_factory: 'Large company-run or state-backed collection centres in China.',
    inhouse_lab: 'Robot developers collecting their own data at scale for their own models.',
    open_dataset: 'Real-robot demonstration datasets anyone can download, under the licence each one states.',
    open_umi: 'Data recorded with handheld grippers and UMI-style devices instead of a full robot.',
    open_ego: 'Open first-person and human video datasets used to pre-train robot models.',
    open_motion: 'Open human motion, hand pose and touch datasets.',
    open_sim: 'Open datasets of simulated or generated robot trajectories.',
    open_bench: 'Simulation benchmarks that ship demonstration data.',
    open_assets: 'Open 3D objects and scenes used to build simulations.',
    open_grasp: 'Open grasp datasets.',
    marketplace: 'Exchanges where robot data is listed, bought and sold.',
  };
  const link = r => r.open_url || r.website || ((r.sources || [])[0] || {}).url || '';
  const byHours = (a, b) => (b.hours || 0) - (a.hours || 0) || (b.episodes || 0) - (a.episodes || 0) || a.name.localeCompare(b.name);
  const regs = [...new Set(L.map(r => r.region || 'Not stated'))].sort((a, b) => L.filter(r => r.region === b).length - L.filter(r => r.region === a).length);
  $('#rd-legend').innerHTML = regs.map(g => `<span><i style="background:${regC(g)}"></i>${esc(g)} · ${L.filter(r => (r.region || 'Not stated') === g).length}</span>`).join('');
  $('#rd-map').innerHTML = byCat.map(([k, n, h]) => {
    const rs = L.filter(r => r.category === k).sort(byHours);
    return `<div class="rd-cat"><h3>${esc(CAT[k])}<span>${n}${h ? ' · ' + fmtN(h) + ' h' : ''}</span></h3><p class="d">${esc(CAT_D[k] || '')}</p><div class="rd-chips">${rs.map(r => {
      const u = link(r), lbl = `${esc(r.name)}${r.hours ? ` <small>${fmtN(r.hours)} h</small>` : ''}`;
      const tip = esc(r.name + ' · ' + (r.region || 'Not stated') + (r.one_line ? ' · ' + r.one_line : ''));
      return u ? `<a class="rd-chip" href="${esc(u)}" target="_blank" rel="noopener" title="${tip}"><i style="background:${regC(r.region)}"></i>${r.hours || r.episodes ? '<b>' + lbl + '</b>' : lbl}</a>`
               : `<span class="rd-chip" title="${tip}"><i style="background:${regC(r.region)}"></i>${lbl}</span>`;
    }).join('')}</div></div>`;
  }).join('');
  $('#rd-ov').innerHTML = byCat.map(([k, n, h]) => {
    const rs = L.filter(r => r.category === k), top = rs.filter(r => r.hours || r.episodes).sort(byHours).slice(0, 4);
    const rc = {}; rs.forEach(r => { const g = r.region || 'Not stated'; rc[g] = (rc[g] || 0) + 1; });
    const lic = rs.filter(r => r.license).length, fund = rs.filter(r => r.funding).length;
    return `<div class="rd-ovc"><h3>${esc(CAT[k])}</h3><div class="rd-st"><span><b>${n}</b> listed</span>${h ? `<span><b>${fmtN(h)}</b> hours published</span>` : ''}${lic ? `<span><b>${lic}</b> with a licence</span>` : ''}${fund ? `<span><b>${fund}</b> with funding disclosed</span>` : ''}</div>`
      + (top.length ? `<ol>${top.map(r => `<li>${link(r) ? `<a href="${esc(link(r))}" target="_blank" rel="noopener">${esc(r.name)}</a>` : esc(r.name)} · ${r.hours ? fmtN(r.hours) + ' h' : fmtN(r.episodes) + ' episodes'}</li>`).join('')}</ol>` : `<p class="rd-inc">Includes ${rs.slice().sort((a, b) => a.name.localeCompare(b.name)).slice(0, 8).map(r => link(r) ? `<a href="${esc(link(r))}" target="_blank" rel="noopener">${esc(r.name)}</a>` : esc(r.name)).join(', ')}${rs.length > 8 ? ` and ${rs.length - 8} more` : ''}. No scale figures published.</p>`)
      + `<div class="rg">${Object.entries(rc).sort((a, b) => b[1] - a[1]).map(([g, c]) => `${esc(g)} ${c}`).join(' · ')}</div></div>`;
  }).join('');
  const OPEN = k => k.startsWith('open_');
  $('#rd-open-n').textContent = L.filter(r => OPEN(r.category)).length + ' open datasets';
  $('#rd-open').innerHTML = L.filter(r => OPEN(r.category)).sort(byHours).map(r => {
    const u = r.open_url || link(r); let host = ''; try { host = new URL(u).hostname.replace(/^www\./, ''); } catch (e) { }
    return `<tr><td><span class="cname">${esc(r.name)}</span>${r.one_line ? `<div class="note">${esc(r.one_line)}</div>` : ''}</td><td>${esc(CAT[r.category] || '').replace('Open datasets: ', '')}</td><td class="rd-dl">${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(host || 'Open')} ↗</a>` : '—'}</td><td class="n">${fmtN(r.hours)}</td><td class="n">${fmtN(r.episodes)}</td><td>${esc(r.license || 'See dataset page')}</td><td>${esc(r.region || '')}</td></tr>`;
  }).join('');
  const draw = () => {
    const q = $('#rd-q').value.toLowerCase(), c = $('#rd-cat').value, g = $('#rd-reg').value;
    const rows = L.filter(r => (!c || r.category === c) && (!g || r.region === g) && (!q || (r.name + ' ' + (r.one_line || '')).toLowerCase().includes(q))).sort((a, b) => (b.hours || 0) - (a.hours || 0) || a.name.localeCompare(b.name));
    $('#rd-count').textContent = rows.length + ' shown';
    $('#rd-rows').innerHTML = rows.map(r => `<tr><td><span class="cname">${r.website ? `<a href="${esc(r.website)}" target="_blank" rel="noopener">${esc(r.name)}</a>` : esc(r.name)}</span>${r.one_line ? `<div class="note">${esc(r.one_line)}</div>` : ''}</td><td>${esc(CAT[r.category] || r.category)}</td><td>${esc(r.region || '')}</td><td class="n">${fmtN(r.hours)}</td><td class="n">${fmtN(r.episodes)}</td><td>${esc(r.license || '—')}</td><td>${esc(r.funding || '—')}</td><td class="rd-links">${r.open_url ? `<a href="${esc(r.open_url)}" target="_blank" rel="noopener">Data ↗</a>` : ''}${(r.sources || []).slice(0, 3).map((u, i) => `<a href="${esc(u.url)}" target="_blank" rel="noopener" title="${esc(u.title || '')}">[${i + 1}]</a>`).join(' ')}</td></tr>`).join('');
  };
  ['#rd-q', '#rd-cat', '#rd-reg'].forEach(s => $(s).addEventListener('input', draw)); draw();
  const M = R.models || [], DT = ['Real robot', 'Egocentric human', 'Simulation', 'Handheld / UMI', 'General web data'];
  $('#rd-models-p').hidden = !M.length;
  if (M.length) {
    const cnt = DT.map(t => [t, M.filter(m => m.data_types.includes(t)).length]);
    $('#rd-models-sum').innerHTML = cnt.map(([t, n]) => `<span><b>${n}</b> of ${M.length} use ${esc(t.replace(/^(\w)/, c => c.toLowerCase()).replace('general', 'general'))}</span>`).join('');
    $('#rd-models').innerHTML = M.slice().sort((a, b) => String(b.released).localeCompare(String(a.released)) || a.model.localeCompare(b.model)).map(m => `<tr><td><span class="cname">${esc(m.model)}</span></td><td>${esc(m.org || '')}</td><td>${esc(m.released || '')}</td>${DT.map(t => `<td class="c">${m.data_types.includes(t) ? '●' : ''}</td>`).join('')}</tr>`).join('');
    $('#rd-models-src').innerHTML = `Source: <a href="${esc(M[0].source.url)}" target="_blank" rel="noopener">${esc(M[0].source.title)} ↗</a>`;
  }
}

// ---------- robot data overview (public facts with sources) ----------
function renderDataOverview() {
  const O = A.rdoverview, R = A.robotdata; if (!O || !R) return;
  document.querySelector('nav.tabs a[data-v="dataov"]').hidden = false;
  const L = R.records || [];
  const fmtN = n => n == null ? '—' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e4 ? Math.round(n / 1e3) + 'k' : n >= 1e3 ? (n / 1e3).toFixed(1) + 'k' : String(Math.round(n * 10) / 10);
  const srcA = s => [].concat(s || []).map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener" title="${esc(x.title)}">${esc(x.title.replace(/\s*\(.*?\)\s*$/, ''))} ↗</a>`).join('<br>');
  const byName = {}; L.forEach(r => { byName[r.name.toLowerCase()] = r; });
  const find = n => byName[n.toLowerCase()] || L.find(r => r.name.toLowerCase().startsWith(n.toLowerCase()));
  const rlink = r => r && (r.open_url || r.website || ((r.sources || [])[0] || {}).url);
  const nameLink = n => { const r = find(n), u = rlink(r); return u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a>` : esc(n); };
  $('#dv-asof').textContent = O.as_of; $('#dv-lede').textContent = O.lede;
  // 1 composition
  const lay = O.layers.map(l => { const rs = L.filter(r => l.cats.includes(r.category)); return Object.assign({ n: rs.length, h: rs.reduce((a, r) => a + (r.hours || 0), 0), e: rs.reduce((a, r) => a + (r.episodes || 0), 0) }, l); });
  const mh = Math.max(...lay.map(l => l.h), 1);
  $('#dv-kpis').innerHTML = [[L.length, 'companies and datasets in the directory'], [lay.filter(l => l.key !== 'infra').reduce((a, l) => a + l.n, 0), 'data sources across four layers'], [O.formats.length, 'common file formats'], [O.robots.length, 'robot designs profiled'], [O.mixes.length, 'model training mixes traced']].map(([v, k]) => `<div class="kpi"><div class="v mono">${esc(v)}</div><div class="k">${esc(k)}</div></div>`).join('');
  $('#dv-layers').innerHTML = lay.map(l => `<div class="dv-layer dv-${l.key}"><div class="dv-lh"><h3>${esc(l.name)}</h3><div class="rd-st"><span><b>${l.n}</b> listed</span>${l.h ? `<span><b>${fmtN(l.h)}</b> hours published</span>` : ''}${l.e ? `<span><b>${fmtN(l.e)}</b> episodes published</span>` : ''}</div></div>`
    + (l.key !== 'infra' ? `<div class="bt dv-bar"><i style="width:${Math.max(l.h / mh * 100, l.h ? 1 : 0)}%"></i></div>` : '')
    + `<dl class="dv-gl"><dt>Gives</dt><dd>${esc(l.gives)}</dd><dt>Missing</dt><dd>${esc(l.lacks)}</dd><dt>Examples</dt><dd>${l.eg.split(', ').map(nameLink).join(', ')}</dd></dl></div>`).join('');
  // 2 structure
  $('#dv-tree').innerHTML = O.structure.levels.map(([k, d], i) => `<div class="dv-lv" style="margin-left:${i * 18}px"><b>${esc(k)}</b><span>${esc(d)}</span></div>`).join('');
  $('#dv-streams').innerHTML = O.structure.streams.map(([k, d, e]) => `<tr><td><span class="cname">${esc(k)}</span></td><td>${esc(d)}</td><td class="note">${esc(e)}</td></tr>`).join('');
  $('#dv-struct-src').innerHTML = 'Sources: ' + O.structure.sources.map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)} ↗</a>`).join(' · ');
  // 3 formats
  $('#dv-formats').innerHTML = O.formats.map(f => `<tr><td><span class="cname">${esc(f.name)}</span></td><td style="min-width:260px">${esc(f.layout)}</td><td class="note">${esc(f.video)}</td><td style="min-width:200px">${esc(f.used_by)}</td><td class="note">${srcA(f.src)}</td></tr>`).join('');
  // 4 relations
  $('#dv-derived').innerHTML = O.derived.map(([a, rel, b, s]) => `<tr><td><span class="cname">${nameLink(a)}</span></td><td class="note">${esc(rel)}</td><td>${esc(b)}</td><td class="note">${srcA(s)}</td></tr>`).join('');
  const ds = {}; O.mixes.forEach(m => m.uses.forEach(u => { ds[u] = (ds[u] || 0) + 1; }));
  const rows = Object.entries(ds).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  $('#dv-mix').innerHTML = `<thead><tr><th>Dataset</th><th class="c">Mixes</th>${O.mixes.map(m => `<th class="c dv-mh"><a href="${esc(m.src.url)}" target="_blank" rel="noopener" title="${esc(m.src.title)}">${esc(m.model)}</a></th>`).join('')}</tr></thead><tbody>`
    + rows.map(([d, n]) => `<tr><td>${nameLink(d)}</td><td class="c mono">${n}</td>${O.mixes.map(m => `<td class="c">${m.uses.includes(d) ? '●' : ''}</td>`).join('')}</tr>`).join('') + '</tbody>';
  // 5 measures
  $('#dv-desc').innerHTML = O.descriptors.map(([k, d, e, s]) => `<tr><td><span class="cname">${esc(k)}</span></td><td>${esc(d)}</td><td>${esc(e)}</td><td class="note">${srcA(s)}</td></tr>`).join('');
  $('#dv-bench').innerHTML = O.benchmarks.map(([n, t]) => { const r = find(n), u = rlink(r); return `<tr><td><span class="cname">${esc(n)}</span></td><td>${esc(t || (r && r.one_line) || 'See the benchmark page')}</td><td class="note">${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">Open ↗</a>` : n === 'ABC-Eval' ? srcA(O.benchmark_src) : '—'}</td></tr>`; }).join('');
  // 6 robots and methods
  $('#dv-robots').innerHTML = O.robots.map(r => `<tr><td><span class="cname">${esc(r.robot)}</span></td><td>${esc(r.type)}</td><td>${esc(r.arms)}</td><td>${esc(r.hand)}</td><td>${r.datasets.split(', ').map(x => nameLink(x.replace(/\s*\(sim\)$/, '')) + (/\(sim\)$/.test(x) ? ' <span class="note">sim</span>' : '')).join(', ')}</td><td class="note">${srcA(r.src)}</td></tr>`).join('');
  $('#dv-methods').innerHTML = O.methods.map(([k, d, e, s]) => `<div class="rd-ovc"><h3>${esc(k)}</h3><p class="rd-inc">${esc(d)}</p><div class="rg">${e.split(', ').map(x => nameLink(x.replace(/ on .*$/, '')) + (/ on /.test(x) ? esc(x.slice(x.indexOf(' on '))) : '')).join(', ')} · ${srcA(s)}</div></div>`).join('');
}

// ---------- hero ----------
function renderHero() {
  const m = A.meta;
  const leads = A.edges.filter(e => e.type === 'lead').length;
  const corp = A.edges.filter(e => !['invest', 'lead'].includes(e.type)).length;
  $('#stats').innerHTML = [
    [m.companies, 'companies across ' + A.groups.length + ' segments and ' + new Set(A.companies.map(c => c.region)).size + ' regions'],
    [m.investors, 'investors and funders'],
    [A.edges.length, 'relationships (' + leads + ' lead, ' + corp + ' corporate)'],
    [A.sources.length, 'linked sources'],
    ...(m.events ? [[m.events, 'news items and filings collected']] : []),
  ].map(([v, k]) => `<div class="stat"><div class="v">${v}</div><div class="k">${esc(k)}</div></div>`).join('');
  $('#asof').textContent = m.as_of; document.querySelectorAll('.asof').forEach(x => x.textContent = m.refreshed ? new Date(m.refreshed).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' }) : m.as_of); $('#reviewed').textContent = m.reviewed || m.as_of;
  document.querySelectorAll('[data-repo]').forEach(a => a.href = CFG.repo);
}

// ---------- people: avatar and links ----------
const initials = n => (n || '').replace(/\s*\(.*?\)/, '').split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]).join('').toUpperCase() || '?';
const personHref = l => l ? (l.homepage || l.bio || l.scholar || l.linkedin || l.x || l.github || '') : '';
function avatar(name, links, size) {
  const sz = size || 36, ini = esc(initials(name));
  const ph = links && links.photo;
  return `<span class="av" style="width:${sz}px;height:${sz}px;font-size:${Math.round(sz * .38)}px">${ph ? `<img src="${esc(ph)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">` : ''}<b>${ini}</b></span>`;
}
function personName(name, links, pid) {
  const href = personHref(links);
  return href ? `<a class="pname" href="${esc(href)}" target="_blank" rel="noopener" title="Open their page">${esc(name)} ↗</a>` : `<span class="pname">${esc(name)}</span>`;
}
function linkIcons(l) {
  if (!l) return '';
  const L = [['homepage', 'Website'], ['bio', 'Company bio'], ['scholar', 'Scholar'], ['linkedin', 'LinkedIn'], ['x', 'X'], ['github', 'GitHub']].filter(([k]) => l[k]);
  return L.length ? `<div class="plinks">${L.map(([k, t]) => `<a href="${esc(l[k])}" target="_blank" rel="noopener" class="ext">${t} ↗</a>`).join('')}</div>` : '';
}
// ---------- audit screen helpers ----------
const fmtMoney = (v, cur) => { if (v == null) return '—'; if (!cur || cur === 'USD') return (v < 0 ? '−' : '') + fmtUSD(Math.abs(v)); const a = Math.abs(v); return (v < 0 ? '−' : '') + cur + ' ' + (a >= 1e9 ? (a / 1e9).toFixed(1) + 'B' : (a / 1e6).toFixed(0) + 'M'); };
const fpct = v => v == null ? '—' : (v < 0 ? '−' : '') + Math.abs(v * 100).toFixed(1) + '%';
const AUDIT_ROWS = [
  ['rev_growth', 'Revenue growth', fpct, v => v < -0.2 ? 'flag' : v < 0 ? 'watch' : 'ok', 'l-fin'],
  ['gross_margin', 'Gross margin', fpct, () => 'info', 'l-fin'],
  ['op_margin', 'Operating margin', fpct, v => v < 0 ? 'watch' : 'ok', 'l-fin'],
  ['cash_conversion', 'Cash conversion (CFO / net income)', (v, m) => v == null ? '—' : m.net_income <= 0 ? 'n/m, net loss' : (v < 0 ? '−' : '') + Math.abs(v).toFixed(2) + '×', (v, m) => m.net_income <= 0 ? 'info' : v < 0.5 ? 'flag' : v < 0.8 ? 'watch' : 'ok', 'l-red'],
  ['accruals', 'Accruals ratio', fpct, v => v > 0.1 ? 'flag' : v > 0.05 ? 'watch' : 'ok', 'l-red'],
  ['dso', 'Days sales outstanding', v => v == null ? '—' : Math.round(v) + ' days', (v, m) => m.dso_prev && v / m.dso_prev > 1.2 && v > 45 ? 'flag' : 'ok', 'l-fin'],
  ['z2', "Altman Z'' (book equity)", v => v == null ? '—' : (v < 0 ? '−' : '') + Math.abs(v).toFixed(2), v => v < 1.1 ? 'flag' : v < 2.6 ? 'watch' : 'ok', 'l-red'],
  ['m_score', 'Beneish M-score', v => v == null ? '—' : (v < 0 ? '−' : '') + Math.abs(v).toFixed(2), v => v > -1.78 ? 'flag' : v > -2.22 ? 'watch' : 'ok', 'l-red'],
];
const STATUS_TXT = { ok: 'OK', watch: 'Watch', flag: 'Flag', info: '' };
function auditBlock(a, compact) {
  const m = a.metrics || {};
  const rows = AUDIT_ROWS.filter(([k]) => m[k] != null).map(([k, label, f, st, sec]) => { const s = st(m[k], m); return `<tr><td><a href="#learn" class="howto" data-learn="${sec}" title="How to read this">${esc(label)}</a>${k === 'dso' && m.dso_prev ? ` <span class="note">prior year ${Math.round(m.dso_prev)}</span>` : ''}</td><td class="num"><span class="mono">${esc(f(m[k], m))}</span>${s !== 'info' ? ` <span class="st st-${s}">${STATUS_TXT[s]}</span>` : ''}</td></tr>`; }).join('');
  const q = a.quarter;
  return `<div class="note">Fiscal year ending ${esc(m.fy_end)} · revenue ${esc(fmtMoney(m.revenue, m.currency))} · net income ${esc(fmtMoney(m.net_income, m.currency))} · operating cash flow ${esc(fmtMoney(m.cfo, m.currency))}${q ? ` · latest quarter (${esc(q.end)}) ${esc(fmtMoney(q.revenue, q.currency))}${q.yoy != null ? ', ' + (q.yoy >= 0 ? '+' : '') + fpct(q.yoy) + ' YoY' : ''}` : ''}</div>
    <div class="tbl-wrap"><table class="dense audit"><thead><tr><th>Check · click to learn</th><th class="num">Value</th></tr></thead><tbody>${rows}</tbody></table></div>
    ${(a.flags || []).length ? `<ul class="flaglist">${a.flags.map(([t]) => `<li>${esc(t)}</li>`).join('')}</ul>` : '<p class="note">No red flags on these screens.</p>'}
    <p class="note">Computed from the company's SEC XBRL filings. ${a.filing ? `<a href="${esc(a.filing)}" target="_blank" rel="noopener">Annual report filing ↗</a> · ` : ''}<a href="${esc(a.filings)}" target="_blank" rel="noopener">All filings ↗</a>. Screens rank what to investigate. They are not conclusions.</p>`;
}
document.addEventListener('click', e => { const h = e.target.closest('[data-learn]'); if (!h) return; e.preventDefault(); location.hash = '#learn'; setTimeout(() => { const el = document.getElementById(h.dataset.learn); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 60); });
// ---------- detail panel ----------
function neighbours(id) {
  return (adj[id] || []).map(e => ({ e, other: byId[e.s === id ? e.t : e.s], out: e.s === id }));
}
function chip(n, extra) {
  if (!n) return '';
  return `<button class="tag linkish ${extra || ''}" data-open="${esc(n.id)}">${n.type === 'company' ? `<i class="dot" style="background:var(--g-${GROUP[n.layer]})"></i>` : n.type === 'investor' ? '<i class="sq" style="background:var(--inv)"></i>' : '<i class="sq" style="border:1.5px solid var(--corp)"></i>'}${esc(n.name)}</button>`;
}
function showDetail(id, from) {
  const n = byId[id]; if (!n) return;
  const box = $('#detail');
  let h = '';
  const watch = store.get('atlas_watch', []);
  const watched = watch.includes(id);
  if (n.type === 'company') {
    const nb = neighbours(id);
    const funders = nb.filter(x => ['invest', 'lead'].includes(x.e.type) && !x.out);
    const corp = nb.filter(x => !['invest', 'lead'].includes(x.e.type));
    const invested = nb.filter(x => ['invest', 'lead'].includes(x.e.type) && x.out);
    const p = n.profile || {};
    h += `<div class="eyebrow">${esc(GROUP_NAME[n.group] || '')} · ${esc(layerName[n.layer] || n.layer)} · ${esc(REGION_NAME[n.region] || '')} · ${esc(TIER_NAME[n.tier] || '')}</div>
      <h3>${esc(n.name)}</h3>
      ${(n.tags || []).length ? `<div class="taglist">${n.tags.map(t => `<span class="tag">${t === 'crypto' ? 'Crypto-native' : 'Crypto-backed'}</span>`).join('')}</div>` : ''}
      <p>${esc(n.desc)}</p>${FIELD && FIELD.companies && FIELD.companies[n.id] ? `<p class="note">Market state · ${esc(FIELD.companies[n.id].context_read)}</p>` : ''}
      ${n.website ? `<div class="cta"><a class="btn" href="https://${esc(n.website)}" target="_blank" rel="noopener">${esc(n.website)} ↗</a>${n.ticker ? `<a class="btn" href="https://www.tradingview.com/symbols/${esc(n.ticker.tv.replace(':', '-'))}/" target="_blank" rel="noopener">${esc(n.ticker.tv)} ↗</a>` : ''}</div>` : ''}
      ${n.core_tech ? `<div class="block"><h4>Core technology</h4><p>${esc(n.core_tech)}</p></div>` : ''}
      ${(n.profile || {}).products ? `<div class="block"><h4>Main products</h4><p>${esc(n.profile.products)}</p></div>` : ''}
      ${n.financials ? `<div class="block"><h4>Financials${n.financials.period ? ' · ' + esc(n.financials.period) : ''}</h4><dl class="kv">${[['Revenue', n.financials.revenue], ['Growth', n.financials.growth], ['Profit', n.financials.profit], ['Also', n.financials.other]].filter(x => x[1]).map(([k, v]) => `<dt>${k}</dt><dd class="mono">${esc(v)}</dd>`).join('')}</dl><p class="note">As reported in the linked sources${n.tier === 'listed' ? ' (company filings or results releases)' : ''}.</p></div>` : ''}
      <dl class="kv">
        <dt>HQ</dt><dd>${esc(n.hq)}</dd>
        <dt>Stage</dt><dd>${esc(n.stage_label)}${n.status_label && n.status_label !== n.stage_label ? ` · <span class="muted">${esc(n.status_label)}</span>` : ''}</dd>
        <dt>Latest</dt><dd>${esc(n.round)}</dd>
        <dt>Valuation</dt><dd>${esc(n.valuation || '—')}</dd>
        ${n.std ? `<dt>Standard class</dt><dd>${esc(n.std)}</dd>` : ''}
        <dt>Source check</dt><dd><span class="vchip v-${esc(n.verify)}">${esc(n.verify)}</span> ${esc((A.verify_labels || {})[n.verify] || '')}${n.audit_note ? `<div class="note">${esc(n.audit_note)}</div>` : ''}</dd>
        ${n.website ? `<dt>Website</dt><dd><a href="https://${esc(n.website)}" target="_blank" rel="noopener">${esc(n.website)}</a></dd>` : ''}
      </dl>`;
    if (n.ticker) h += `<div class="block"><h4>Share price${n.ticker.parent ? ' · ' + esc(n.ticker.parent) : ''}</h4>${LIVE ? '<div class="tvq" data-tv="' + esc(n.ticker.tv) + '"></div>' : ''}<div class="note"><span class="mono">${esc(n.ticker.tv)}</span> · <a href="https://www.tradingview.com/symbols/${esc(n.ticker.tv.replace(':', '-'))}/" target="_blank" rel="noopener">Open chart ↗</a></div></div>`;
    if ((n.news || []).length) h += `<div class="block"><h4>Recent coverage (${n.news.length})</h4><div class="feed mini">${n.news.map(r => feedItem(r, id)).join('')}</div><p class="note">Collected automatically and not individually reviewed.</p></div>`;
    if ((n.founders || []).length) h += `<div class="block"><h4>${n.tier === 'listed' ? 'Leadership' : 'Founders'}${n.founded ? ' · founded ' + esc(n.founded) : ''}</h4>${n.founders.map(f => `<div class="fd prow">${avatar(f.name, f.links)}<div><b>${personName(f.name, f.links)}</b>${f.role ? ` <span class="note">${esc(f.role)}</span>` : ''} <a href="#talent" data-person="${esc(f.pid || '')}" class="netlink" title="Show in the talent network">network</a><div class="taglist">${(f.background || []).map(b => `<span class="tag">${esc(BG_NAME[b] || b)}</span>`).join('')}</div>${(f.prior || []).length ? `<div class="note">Before: ${esc(f.prior.join(', '))}</div>` : ''}${(f.education || []).length ? `<div class="note">${esc(f.education.join(', '))}</div>` : ''}${f.note ? `<div class="note">${esc(f.note)}</div>` : ''}</div></div>`).join('')}</div>`;
    if (n.audit) h += `<div class="block"><h4>Audit screen · ${esc(n.audit.ticker)}</h4>${auditBlock(n.audit)}</div>`;
    if ((n.key_people || []).length) h += `<div class="block"><h4>Key technical people</h4>${n.key_people.map(f => `<div class="fd prow">${avatar(f.name, f.links)}<div><b>${personName(f.name, f.links)}</b>${f.role ? ` <span class="note">${esc(f.role)}</span>` : ''} <a href="#talent" data-person="${esc(f.pid || '')}" class="netlink" title="Show in the talent network">network</a>${(f.orgs || []).length ? `<div class="note">Before: ${esc(f.orgs.join(', '))}</div>` : ''}${(f.schools || []).length || f.degree ? `<div class="note">${esc([f.degree, (f.schools || []).join(', ')].filter(Boolean).join(' · '))}</div>` : ''}${f.note ? `<div class="note">${esc(f.note)}</div>` : ''}</div></div>`).join('')}</div>`;
    if (funders.length) h += `<div class="block"><h4>Funded by (${funders.length})</h4><div class="taglist">${funders.sort((a, b) => (b.e.type === 'lead') - (a.e.type === 'lead')).map(x => chip(x.other, x.e.type === 'lead' ? 'lead' : '')).join('')}</div><p class="note">Highlighted = led a round.</p></div>`;
    if (corp.length) h += `<div class="block"><h4>Corporate and commercial links</h4>${corp.map(x => `<div>${esc(x.out ? (x.e.type === 'acquired' ? 'Acquired' : x.e.type === 'spinout' ? 'Spun out' : x.e.type === 'parent' ? 'Owns' : x.e.type === 'partner' ? 'Partner of' : x.e.type === 'customer' ? 'Buys from' : 'Holds a stake in') : EDGE_LABEL[x.e.type])} ${chip(x.other)} <span class="note">${esc(x.e.note || '')}</span></div>`).join('')}</div>`;
    if (invested.length) h += `<div class="block"><h4>Invests in (${invested.length})</h4><div class="taglist">${invested.map(x => chip(x.other, x.e.type === 'lead' ? 'lead' : '')).join('')}</div></div>`;
    const deep = [['Business model', p.model], ['Traction', p.traction], ['Market position', p.share], ['Pricing', p.price], ['Moat', p.moat], ['Weak points', p.weak], ['Hard problems', p.tech]].filter(x => x[1]);
    if (deep.length) h += `<div class="block"><h4>Profile</h4><dl class="kv">${deep.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('')}</dl></div>`;
    if (n.sources && n.sources.length) h += `<div class="block"><h4>Sources</h4><ol class="srcs">${n.sources.map(s => `<li><a href="${esc(s[1])}" target="_blank" rel="noopener">${esc(s[0])}</a></li>`).join('')}</ol></div>`;
    h += `<div class="pro"><div><b>Pro deep dive · coming</b></div><div class="note" style="color:inherit">Verified cap table and round history, customer and revenue evidence, technical teardown, and alerts when anything changes.</div><div class="cta"><button class="btn" data-want="${esc(id)}">I want this deep dive</button></div></div>`;
  } else {
    const nb = neighbours(id);
    const port = nb.filter(x => x.out);
    const isInv = n.type === 'investor';
    const portIds = new Set(port.map(x => x.other.id));
    const co = {};
    port.forEach(x => neighbours(x.other.id).forEach(y => { if (y.other.id !== id && ['invest', 'lead'].includes(y.e.type) && !y.out) co[y.other.id] = (co[y.other.id] || 0) + 1; }));
    const coTop = Object.entries(co).sort((a, b) => b[1] - a[1]).slice(0, 10);
    const byLayer = {};
    port.forEach(x => { const l = x.other.layer || 'other'; byLayer[l] = (byLayer[l] || 0) + 1; });
    const stages = {};
    port.forEach(x => { const s = x.other.stage_label || '—'; stages[s] = (stages[s] || 0) + 1; });
    h += `<div class="eyebrow">${isInv ? esc(n.kind === 'angel' ? 'Angel investor' : n.kind === 'public' ? 'Public / state funder' : 'Investor') : 'Corporate'}</div>
      <h3>${esc(n.name)}</h3>
      ${n.note ? `<p>${esc(n.note)}${n.note_src ? ` <a href="${esc(n.note_src)}" target="_blank" rel="noopener">Source</a>` : ''}</p>` : ''}
      <dl class="kv"><dt>${isInv ? 'Deals' : 'Links'}</dt><dd class="mono">${port.length}${isInv ? ` · ${port.filter(x => x.e.type === 'lead').length} led` : ''}</dd>
      <dt>Layers</dt><dd>${Object.entries(byLayer).sort((a, b) => b[1] - a[1]).map(([l, c]) => `${esc(layerName[l] || l)} (${c})`).join(', ')}</dd>
      ${isInv ? `<dt>Stages</dt><dd>${Object.entries(stages).map(([s, c]) => `${esc(s)} (${c})`).join(', ')}</dd>` : ''}</dl>
      ${isInv && n.profile ? `<div class="block"><h4>Investor profile</h4><div class="taglist">${n.profile.labels.map(l => `<span class="tag lead">${esc(l)}</span>`).join('')}</div>
        <dl class="kv"><dt>Leads</dt><dd class="mono">${n.profile.leads} of ${n.profile.n} deals (${Math.round(n.profile.lead_rate * 100)}%)</dd>
        <dt>Tier mix</dt><dd>${Object.entries(n.profile.tiers).sort((a, b) => b[1] - a[1]).map(([t, c]) => `${esc(TIER_NAME[t])} ${c}`).join(' · ')}</dd>
        <dt>Stack mix</dt><dd>${Object.entries(n.profile.groups).sort((a, b) => b[1] - a[1]).map(([g, c]) => `<i class="dot" style="background:var(--g-${g})"></i> ${esc(GROUP_NAME[g])} ${c}`).join(' · ')}</dd>
        <dt>Regions</dt><dd>${Object.entries(n.profile.regions).map(([r, c]) => `${esc(REGION_NAME[r])} ${c}`).join(' · ')}</dd>
        ${n.profile.median_val ? `<dt>Median value</dt><dd class="mono">${fmtUSD(n.profile.median_val)} <span class="note">latest valuation of portfolio companies</span></dd>` : ''}</dl></div>` : ''}
      <div class="block"><h4>${isInv ? 'Portfolio in the Atlas' : 'Related companies'}</h4><div class="taglist">${port.map(x => chip(x.other, x.e.type === 'lead' ? 'lead' : '')).join('')}</div></div>`;
    if (coTop.length) h += `<div class="block"><h4>Most frequent co-investors</h4><div class="taglist">${coTop.map(([cid, c]) => chip(byId[cid]) + `<span class="note mono">×${c}</span>`).join(' ')}</div></div>`;
    if (isInv) h += `<div class="pro"><div><b>Pro investor intel · coming</b></div><div class="note" style="color:inherit">Full fund history, check sizes, partner coverage of robotics, and which of their companies are raising next.</div><div class="cta"><button class="btn" data-want="${esc(id)}">I want this investor profile</button></div></div>`;
  }
  h = `<div class="cta" style="justify-content:space-between"><button class="btn" data-watch="${esc(id)}">${watched ? '★ Watching' : '☆ Watch'}</button>${from === 'graph' ? '' : `<button class="btn" data-focus="${esc(id)}">Show in network</button>`}</div>` + h;
  box.innerHTML = h; box.scrollTop = 0;
  box.querySelectorAll('[data-tv]').forEach(el => tvWidget(el, 'mini-symbol-overview', { symbol: el.dataset.tv, width: '100%', height: 170, locale: 'en', dateRange: '12M', colorTheme: 'dark', isTransparent: true, autosize: false }));
  Analytics.track(n.type === 'company' ? 'view_company' : n.type === 'investor' ? 'view_investor' : 'view_corporate', { id, layer: n.layer || '' });
}
document.addEventListener('click', e => {
  if (e.target.closest('a.ext, a.pname')) return;
  const o = e.target.closest('[data-open]');
  if (o) { const id = o.dataset.open; if (location.hash !== '#explore') { location.hash = '#explore'; } setTimeout(() => { G.focus(id); showDetail(id, 'graph'); }, 30); return; }
  const f = e.target.closest('[data-focus]');
  if (f) { location.hash = '#explore'; setTimeout(() => { G.focus(f.dataset.focus); showDetail(f.dataset.focus, 'graph'); }, 30); return; }
  const w = e.target.closest('[data-watch]');
  if (w) { const id = w.dataset.watch; let l = store.get('atlas_watch', []); const on = !l.includes(id); l = on ? [...l, id] : l.filter(x => x !== id); store.set('atlas_watch', l); w.textContent = on ? '★ Watching' : '☆ Watch'; Analytics.track(on ? 'watch_add' : 'watch_remove', { id }); return; }
  const want = e.target.closest('[data-want]');
  if (want) { Analytics.track('pro_interest', { id: want.dataset.want }); const l = store.get('atlas_want', []); if (!l.includes(want.dataset.want)) store.set('atlas_want', [...l, want.dataset.want]); want.textContent = 'Noted — thank you'; want.disabled = true; if (CFG.waitlistUrl) window.open(CFG.waitlistUrl, '_blank', 'noopener'); return; }
});

// ---------- network graph ----------
const G = {};
function initGraph() {
  const box = $('#graph');
  const W = () => box.clientWidth, H = () => box.clientHeight;
  const svg = d3.select(box).append('svg').attr('role', 'img').attr('aria-label', 'Network of companies, investors and corporate owners');
  const root = svg.append('g');
  const gl = root.append('g'), gn = root.append('g'), gt = root.append('g');
  const zoom = d3.zoom().scaleExtent([0.2, 6]).on('zoom', ev => root.attr('transform', ev.transform));
  svg.call(zoom).on('dblclick.zoom', null);
  G.svg = svg;

  const state = { groups: Object.fromEntries(A.groups.map(g => [g.key, true])), region: 'all', funding: true, corporate: true, minDeals: 2, sel: null, lonely: false };
  G.state = state;

  const deg = {}; A.edges.forEach(e => { deg[e.s] = (deg[e.s] || 0) + 1; deg[e.t] = (deg[e.t] || 0) + 1; });
  const allNodes = [...A.companies, ...A.investors, ...A.corporates].map(n => ({ id: n.id, ref: n, deg: deg[n.id] || 0 }));
  const nodeMap = {}; allNodes.forEach(n => nodeMap[n.id] = n);
  let sim, nodes = [], links = [];

  function visible() {
    const keepCo = new Set(A.companies.filter(c => state.groups[GROUP[c.layer]] && (state.region === 'all' || (state.region === 'us') === c.us)).map(c => c.id));
    const es = A.edges.filter(e => (['invest', 'lead'].includes(e.type) ? state.funding : state.corporate) && (keepCo.has(e.t) || keepCo.has(e.s)));
    const inv = {}; es.forEach(e => { if (byId[e.s] && byId[e.s].type === 'investor' && keepCo.has(e.t)) inv[e.s] = (inv[e.s] || 0) + 1; });
    const keep = new Set(keepCo);
    A.investors.forEach(i => { if ((inv[i.id] || 0) >= state.minDeals) keep.add(i.id); });
    es.forEach(e => { if (byId[e.s] && byId[e.s].type !== 'investor' && keepCo.has(e.t)) keep.add(e.s); });
    const ve = es.filter(e => keep.has(e.s) && keep.has(e.t));
    if (!state.lonely) { const touched = new Set(); ve.forEach(e => { touched.add(e.s); touched.add(e.t); }); [...keep].forEach(id => { if (!touched.has(id) && id !== state.sel) keep.delete(id); }); }
    G.hidden = keepCo.size - [...keep].filter(id => keepCo.has(id)).length;
    return { ids: keep, edges: ve };
  }
  const color = n => n.ref.type === 'company' ? `var(--g-${GROUP[n.ref.layer]})` : n.ref.type === 'investor' ? 'var(--inv)' : 'var(--surface)';
  const radius = n => n.ref.type === 'company' ? 5.5 + Math.sqrt(n.deg) * 2.1 : n.ref.type === 'investor' ? 3.5 + Math.sqrt(n.ref.deals || 1) * 2.6 : 8;
  // each segment gets its own region on a ring, investors float between the segments they fund
  const GK = A.groups.map(g => g.key), RING = 560;
  const anchor = {}; GK.forEach((g, i) => { const a = -Math.PI / 2 + i * 2 * Math.PI / GK.length; anchor[g] = [Math.cos(a) * RING, Math.sin(a) * RING * 0.72]; });
  const ax = n => n.ref.type === 'company' ? anchor[GROUP[n.ref.layer]][0] : 0, ay = n => n.ref.type === 'company' ? anchor[GROUP[n.ref.layer]][1] : 0;
  const gz = root.insert('g', ':first-child').attr('class', 'g-zones');

  function draw() {
    const v = visible();
    const old = {}; nodes.forEach(n => old[n.id] = n);
    nodes = [...v.ids].map(id => Object.assign(nodeMap[id], old[id] ? { x: old[id].x, y: old[id].y } : {}));
    links = v.edges.map(e => ({ source: nodeMap[e.s], target: nodeMap[e.t], type: e.type, e }));
    if (sim) sim.stop();
    sim = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links).distance(l => ['invest', 'lead'].includes(l.type) ? 70 : 40).strength(0.12))
      .force('charge', d3.forceManyBody().strength(n => n.ref.type === 'investor' ? -90 : -60).distanceMax(320))
      .force('collide', d3.forceCollide(n => radius(n) + 3))
      .force('x', d3.forceX(ax).strength(n => n.ref.type === 'company' ? 0.24 : 0.015)).force('y', d3.forceY(ay).strength(n => n.ref.type === 'company' ? 0.24 : 0.015))
      .stop();
    nodes.forEach(n => { if (!isFinite(n.x)) { n.x = ax(n) + (Math.random() - .5) * 80; n.y = ay(n) + (Math.random() - .5) * 80; } });
    for (let i = 0; i < 420; i++) sim.tick();
    // segment zone labels at the centre of each visible cluster
    const zc = GK.filter(g => state.groups[g]).map(g => { const m = nodes.filter(n => n.ref.type === 'company' && GROUP[n.ref.layer] === g); if (!m.length) return null; const [cx, cy] = [d3.mean(m, n => n.x), d3.mean(m, n => n.y)], len = Math.hypot(cx, cy) || 1, far = d3.max(m, n => Math.hypot(n.x - cx, n.y - cy)) + 34; return { g, x: cx + cx / len * far, y: cy + cy / len * far + 5, n: m.length }; }).filter(Boolean);
    G.zones = zc;
    const Z = gz.selectAll('text').data(zc, d => d.g); Z.exit().remove();
    Z.enter().append('text').attr('class', 'zone-label').merge(Z).attr('x', d => d.x).attr('y', d => d.y).attr('text-anchor', d => d.x < -150 ? 'end' : d.x > 150 ? 'start' : 'middle').attr('fill', d => `var(--g-${d.g})`).text(d => GROUP_NAME[d.g] + ' · ' + d.n);
    const L = gl.selectAll('line').data(links, l => l.source.id + '>' + l.target.id);
    L.exit().remove();
    L.enter().append('line').merge(L)
      .attr('x1', l => l.source.x).attr('y1', l => l.source.y).attr('x2', l => l.target.x).attr('y2', l => l.target.y)
      .attr('stroke', l => l.type === 'lead' ? 'var(--edge-lead)' : ['invest'].includes(l.type) ? 'var(--edge)' : ['customer', 'partner'].includes(l.type) ? '#4FB6A8' : 'var(--corp)')
      .attr('stroke-width', l => l.type === 'lead' ? 1.8 : ['customer', 'partner'].includes(l.type) ? 1.4 : 1).attr('stroke-dasharray', l => ['invest', 'lead'].includes(l.type) ? null : ['customer', 'partner'].includes(l.type) ? '1.5 3' : '4 3')
      .attr('stroke-opacity', 0.8);
    const N = gn.selectAll('path').data(nodes, n => n.id);
    N.exit().remove();
    const sym = n => n.ref.type === 'company' ? d3.symbol(d3.symbolCircle, Math.PI * radius(n) ** 2)() : d3.symbol(d3.symbolSquare, (radius(n) * 1.75) ** 2)();
    N.enter().append('path').attr('tabindex', -1).style('cursor', 'pointer')
      .on('click', (ev, n) => { ev.stopPropagation(); select(n.id); showDetail(n.id, 'graph'); })
      .on('mouseenter', (ev, n) => hover(n, true)).on('mouseleave', (ev, n) => hover(n, false))
      .merge(N)
      .attr('d', sym).attr('transform', n => `translate(${n.x},${n.y})`)
      .attr('fill', color).attr('stroke', n => n.ref.type === 'corporate' ? 'var(--corp)' : 'var(--surface)').attr('stroke-width', n => n.ref.type === 'corporate' ? 2 : 1.2);
    labels();
    applySel();
    fit();
    const hn = $('#g-hidden'); if (hn) hn.textContent = G.hidden ? G.hidden + ' companies with no recorded links are hidden' : '';
  }
  function labels(extra) {
    const topCo = new Set(nodes.filter(n => n.ref.type === 'company').sort((a, b) => b.deg - a.deg).slice(0, 45).map(n => n.id));
    const topInv = new Set(nodes.filter(n => n.ref.type === 'investor').sort((a, b) => (b.ref.deals || 0) - (a.ref.deals || 0)).slice(0, 14).map(n => n.id));
    const show = nodes.filter(n => topCo.has(n.id) || topInv.has(n.id) || n.ref.type === 'corporate' || (extra && extra.has(n.id)));
    const T = gt.selectAll('text').data(show, n => n.id);
    T.exit().remove();
    T.enter().append('text').attr('class', 'node-label').merge(T).attr('x', n => n.x + radius(n) + 3).attr('y', n => n.y + 3.5).text(n => n.ref.name.length > 26 ? n.ref.name.slice(0, 25) + '…' : n.ref.name);
  }
  function hover(n, on) {
    if (state.sel) return;
    if (on) labels(new Set([n.id])); else labels();
  }
  function select(id) { state.sel = id; applySel(); }
  function applySel() {
    const id = state.sel;
    if (state.crypto && !id) {
      const hot = new Set(A.companies.filter(c => (c.tags || []).length).map(c => c.id));
      (A.investors).forEach(i => { if (i.note && /crypto|stablecoin|DAO/i.test(i.note)) hot.add(i.id); });
      links.forEach(l => { if (hot.has(l.target.id) && byId[l.source.id] && byId[l.source.id].type === 'investor' && /crypto|stablecoin/i.test(byId[l.source.id].note || '')) hot.add(l.source.id); });
      gn.selectAll('path').attr('opacity', n => hot.has(n.id) ? 1 : 0.1);
      gl.selectAll('line').attr('opacity', l => hot.has(l.source.id) && hot.has(l.target.id) ? 1 : 0.05);
      labels(hot); return;
    }
    if (!id || !nodeMap[id] || !nodes.includes(nodeMap[id])) {
      gn.selectAll('path').attr('opacity', 1); gl.selectAll('line').attr('opacity', 1); labels(); return;
    }
    const nb = new Set([id]); links.forEach(l => { if (l.source.id === id) nb.add(l.target.id); if (l.target.id === id) nb.add(l.source.id); });
    gn.selectAll('path').attr('opacity', n => nb.has(n.id) ? 1 : 0.12);
    gl.selectAll('line').attr('opacity', l => (l.source.id === id || l.target.id === id) ? 1 : 0.05);
    labels(nb);
  }
  function fit(target) {
    const pts = target ? target : nodes;
    if (!pts.length || !(W() > 0) || !(H() > 0) || pts.some(n => !isFinite(n.x))) return;  // hidden view: nothing to fit
    const zs = target ? [] : (G.zones || []);
    const zw = z => (GROUP_NAME[z.g].length + 6) * 8.6, xs = [...pts.map(n => n.x), ...zs.map(z => z.x < -150 ? z.x - zw(z) : z.x > 150 ? z.x : z.x - zw(z) / 2), ...zs.map(z => z.x < -150 ? z.x : z.x > 150 ? z.x + zw(z) : z.x + zw(z) / 2)], ys = [...pts.map(n => n.y), ...zs.map(z => z.y - 12)];
    const x0 = Math.min(...xs) - 30, x1 = Math.max(...xs) + 30, y0 = Math.min(...ys) - 60, y1 = Math.max(...ys) + 40;
    const k = Math.min(W() / (x1 - x0), H() / (y1 - y0), target ? 1.8 : 1.6);
    const t = d3.zoomIdentity.translate(W() / 2 - k * (x0 + x1) / 2, H() / 2 - k * (y0 + y1) / 2).scale(k);
    svg.transition().duration(450).call(zoom.transform, t);
  }
  svg.on('click', () => { state.sel = null; applySel(); });
  G.resize = () => fit();
  G.focus = id => {
    const n = byId[id]; if (!n) return;
    if (n.type === 'company') { state.groups[GROUP[n.layer]] = true; if (state.region !== 'all' && (state.region === 'us') !== n.us) state.region = 'all'; }
    if (n.type === 'investor' && (n.deals || 0) < state.minDeals) state.minDeals = 1;
    if (n.type === 'company' && (adj[id] || []).some(e => byId[e.s] && byId[e.s].type === 'investor' && (byId[e.s].deals || 0) < state.minDeals)) state.minDeals = 1;
    state.sel = id; syncControls(); draw();
    applySel();
    const nb = nodes.filter(x => x.id === id || links.some(l => (l.source.id === id && l.target === x) || (l.target.id === id && l.source === x)));
    fit(nb);
  };

  // controls
  const ctl = $('#gctl');
  ctl.innerHTML = Object.entries(GROUP_NAME).map(([g, nm]) => `<button class="chipbtn" data-g="${g}" aria-pressed="true"><i class="dot" style="background:var(--g-${g})"></i>${nm}</button>`).join('') +
    `<select id="g-region" aria-label="Region"><option value="all">All regions</option><option value="us">US only</option><option value="non">Outside the US</option></select>
     <select id="g-min" aria-label="Investors shown"><option value="1">All investors</option><option value="2" selected>Investors with 2+ deals</option><option value="3">Investors with 3+ deals</option><option value="99">Hide investors</option></select>
     <button class="chipbtn" data-e="corporate" aria-pressed="true">Ownership, M&amp;A and partners</button>
     <button class="chipbtn" data-l="1" aria-pressed="false">Unconnected companies</button>
     <button class="chipbtn" data-x="1" aria-pressed="false">Crypto lens</button>
     <input type="search" id="g-q" placeholder="Find a company or investor" aria-label="Find a company or investor" list="g-list"><datalist id="g-list"></datalist>`;
  $('#g-list').innerHTML = [...A.companies, ...A.investors, ...A.corporates].map(n => `<option value="${esc(n.name)}">`).join('');
  function syncControls() {
    ctl.querySelectorAll('[data-g]').forEach(b => b.setAttribute('aria-pressed', state.groups[b.dataset.g]));
    $('#g-region').value = state.region; $('#g-min').value = String(state.minDeals);
    ctl.querySelector('[data-e="corporate"]').setAttribute('aria-pressed', state.corporate);
    ctl.querySelector('[data-l]').setAttribute('aria-pressed', state.lonely);
  }
  ctl.addEventListener('click', e => {
    const b = e.target.closest('[data-g]'); if (b) { state.groups[b.dataset.g] = !state.groups[b.dataset.g]; syncControls(); draw(); Analytics.track('filter_group', { group: b.dataset.g, on: state.groups[b.dataset.g] }); }
    const c = e.target.closest('[data-e]'); if (c) { state.corporate = !state.corporate; syncControls(); draw(); }
    const lo = e.target.closest('[data-l]'); if (lo) { state.lonely = !state.lonely; syncControls(); draw(); }
    const cx = e.target.closest('[data-x]'); if (cx) { state.crypto = !state.crypto; cx.setAttribute('aria-pressed', state.crypto); applySel(); Analytics.track('crypto_lens', { on: state.crypto }); }
  });
  $('#g-region').addEventListener('change', e => { state.region = e.target.value; draw(); Analytics.track('filter_region', { region: state.region }); });
  $('#g-min').addEventListener('change', e => { state.minDeals = +e.target.value; draw(); });
  $('#g-q').addEventListener('change', e => {
    const q = e.target.value.trim().toLowerCase(); if (!q) return;
    const n = [...A.companies, ...A.investors, ...A.corporates].find(x => x.name.toLowerCase() === q) || [...A.companies, ...A.investors, ...A.corporates].find(x => x.name.toLowerCase().includes(q));
    if (n) { G.focus(n.id); showDetail(n.id, 'graph'); Analytics.track('search_hit', { id: n.id }); } else toast('No match in the Atlas yet');
  });
  $('#zin').onclick = () => svg.transition().call(zoom.scaleBy, 1.4);
  $('#zout').onclick = () => svg.transition().call(zoom.scaleBy, 1 / 1.4);
  $('#zfit').onclick = () => { state.sel = null; applySel(); fit(); };
  draw();
  // start with the most connected company in focus
  const top = A.companies.slice().sort((a, b) => (deg[b.id] || 0) - (deg[a.id] || 0))[0];
  showDetail(top.id, 'graph');
}

// ---------- market map ----------
// ---------- latest (daily collection) ----------
const LIVE = !window.ATLAS_DATA;  // embeds only on the hosted site, not in the single-file preview
const KIND = { funding: 'Funding', ma: 'M&A', ipo: 'IPO', shutdown: 'Shutdown', stake: 'Stake', filing: 'Filing', news: 'News' };
function tvWidget(el, kind, cfg) {
  if (!LIVE) return;
  const box = document.createElement('div'); box.className = 'tradingview-widget-container';
  const inner = document.createElement('div'); inner.className = 'tradingview-widget-container__widget'; box.appendChild(inner);
  const sc = document.createElement('script'); sc.src = 'https://s3.tradingview.com/external-embedding/embed-widget-' + kind + '.js'; sc.async = true;
  sc.textContent = JSON.stringify(cfg); box.appendChild(sc); el.appendChild(box);
}
function feedItem(r, self) {
  const cos = (r.c || []).filter(x => x !== self && byId[x]);
  return `<div class="fi"><span class="mono fd">${esc(r.d)}</span><span class="kb k-${esc(r.k)}">${esc(KIND[r.k] || r.k)}</span><div class="ft"><a href="${esc(r.u)}" target="_blank" rel="noopener">${esc(r.t || r.u)}</a><div class="note">${esc(r.s)}${cos.length ? ' · ' : ''}${cos.map(x => `<button class="linkish" data-open="${esc(x)}">${esc(byId[x].name)}</button>`).join(', ')}</div></div></div>`;
}
function renderNews() {
  const F = A.feed || [];
  const KDESC = { '': 'Everything collected or recorded: news, filings and verified deals.', funding: 'Funding rounds: seed to late-stage rounds, pre-IPO rounds and strategic investments.', ma: 'M&A: acquisitions, mergers, majority stakes and their completion or termination.', ipo: 'IPO and listings: prospectus filings, approvals, SPAC mergers and first days of trading.', shutdown: 'Shutdowns: liquidations, insolvencies and wind-downs.', stake: 'Stakes: SEC 13D and 13G filings that show a large holder.', filing: 'Filings: SEC reports such as 8-K, 10-Q and 6-K by tracked companies.', news: 'Other news: products, partnerships, deployments and people.' };
  const cnt = {}; F.forEach(r => cnt[r.k] = (cnt[r.k] || 0) + 1);
  $('#n-kind').querySelectorAll('option').forEach(o => { const n = o.value ? (cnt[o.value] || 0) : F.length; o.textContent = o.textContent.replace(/\s*\(\d+\)$/, '') + ` (${n})`; });
  const draw = () => {
    const q = $('#n-q').value.trim().toLowerCase(), k = $('#n-kind').value;
    $('#n-desc').textContent = KDESC[k] || '';
    const rows = F.filter(r => (!k || r.k === k) && (!q || (r.t + ' ' + r.s + ' ' + (r.c || []).map(x => byId[x] ? byId[x].name : '').join(' ')).toLowerCase().includes(q)));
    $('#n-count').textContent = rows.length + ' items';
    $('#n-list').innerHTML = rows.length ? rows.map(r => feedItem(r)).join('') : `<div class="empty"><b>${F.length ? 'Nothing matches these filters' : 'No items yet'}</b><span class="note">${F.length ? 'Clear the search or choose another type.' : 'The daily collection job fills this list after its first run.'}</span></div>`;
  };
  $('#n-q').addEventListener('input', draw); $('#n-kind').addEventListener('change', () => { draw(); Analytics.track('filter_news', { kind: $('#n-kind').value }); });
  draw();
  // ticker strip on the market map: one symbol per listed company / parent
  const seen = new Set(), syms = [];
  A.companies.forEach(c => { if (c.ticker && !seen.has(c.ticker.tv)) { seen.add(c.ticker.tv); syms.push({ proName: c.ticker.tv, title: c.ticker.parent || c.name.replace(/\s*\(.*?\)/, '') }); } });
  if (LIVE && syms.length) tvWidget($('#quotes'), 'ticker-tape', { symbols: syms, showSymbolLogo: false, isTransparent: true, displayMode: 'regular', colorTheme: 'dark', locale: 'en' });
}
// ---------- terminal ----------
const fmtUSD = v => v == null ? '—' : v >= 1e12 ? '$' + (v / 1e12).toFixed(1) + 'T' : v >= 1e9 ? '$' + (v / 1e9).toFixed(v >= 1e10 ? 0 : 1) + 'B' : '$' + Math.round(v / 1e6) + 'M';
const SEQ = ['#1A232C', '#0f4a96', '#1757ac', '#1b64be', '#2370cd', '#338ced', '#519ced', '#84b9f3', '#b6d5f8'];  // one-hue ramp; first step = near zero
const seqInk = i => i >= 7 ? '#0E1216' : '#E9EEF2';
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const ymLabel = ym => ym ? MONTHS[+ym.slice(5) - 1] + ' ' + ym.slice(0, 4) : '—';
const monthsAgo = ym => { if (!ym) return null; const [y, m] = ym.split('-').map(Number); const [Y, M] = A.meta.as_of.split('-').map(Number); return (Y - y) * 12 + (M - m); };
const CVC = /NVIDIA|Amazon|Microsoft|Google|Alphabet|GV\b|Samsung|Intel|Qualcomm|\bLG\b|Sony|Toyota|Hyundai|Bosch|Siemens|ABB|Schaeffler|Foxconn|Hon Hai|\bJD\b|Tencent|Alibaba|Meituan|Baidu|Xiaomi|Lens Technology|NIO|SAIC|Shangqi|Midea|Honda|Panasonic|Salesforce|Meta\b|OpenAI|Tesla|Uber|Lenovo|Dell|AMD|\bArm\b|Cisco|Tether|Mitsubishi|Jabil|Teradyne|Doosan|Naver|SoftBank Corp|Ericsson|Nokia|Caterpillar|Deere|Boeing|Lockheed|Airbus/;
function invType(i) { return i.kind === 'public' ? 'Public & state' : i.kind === 'angel' ? 'Angels' : CVC.test(i.name) ? 'Corporate VC' : 'VC & growth funds'; }
function stageBucket(s) { return ({ seed: 'Seed', early: 'Series A–B', late: 'Growth', pipeline: 'Listed / IPO', public: 'Listed / IPO', acq: 'Acquired', big: 'Big-tech' })[s] || 'Other'; }
function tip(e, html) { const t = $('#t-tip'); if (!html) { t.hidden = true; return; } t.innerHTML = html; t.hidden = false; const r = t.getBoundingClientRect(); let x = e.clientX + 14, y = e.clientY + 14; if (x + r.width > innerWidth - 8) x = e.clientX - r.width - 14; if (y + r.height > innerHeight - 8) y = e.clientY - r.height - 14; t.style.left = x + 'px'; t.style.top = y + 'px'; }

function renderTerminal() {
  const C = A.companies, m = A.meta;
  const feed = A.feed || [];
  const age = d => (new Date(m.as_of) - new Date(d)) / 864e5;
  const s30 = feed.filter(r => age(r.d) <= 30).length;
  const d90 = feed.filter(r => age(r.d) <= 90 && ['funding', 'ma', 'ipo'].includes(r.k)).length;
  const sh90 = feed.filter(r => age(r.d) <= 90 && r.k === 'shutdown').length;
  const privVal = C.reduce((a, c) => a + (c.val_usd || 0), 0);
  $('#t-kpis').innerHTML = [
    [C.length, 'companies tracked'], [A.investors.length, 'investors and funders'], [fmtUSD(privVal), 'latest private valuations, summed'],
    [s30, 'signals, last 30 days'], [d90, 'deal signals, 90 days'], [sh90, 'shutdowns, 90 days'], [(A.candidates || []).length, 'new-company candidates'],
  ].map(([v, k]) => `<div class="kpi"><div class="v mono">${esc(v)}</div><div class="k">${esc(k)}</div></div>`).join('');

  // ---- treemap: group > layer > company ----
  const byLayerVals = {};
  C.forEach(c => { if (c.val_usd) (byLayerVals[c.layer] = byLayerVals[c.layer] || []).push(c.val_usd); });
  const all = C.filter(c => c.val_usd).map(c => c.val_usd).sort((a, b) => a - b), gmed = all[Math.floor(all.length / 2)] || 1e9;
  const med = l => { const v = (byLayerVals[l] || []).slice().sort((a, b) => a - b); return v.length ? v[Math.floor(v.length / 2)] : gmed; };
  const size = c => Math.sqrt(c.val_usd || med(c.layer));
  const tree = { name: 'root', children: A.groups.map(g => ({ name: g.name, key: g.key, children: A.layers.filter(l => l.group === g.key).map(l => ({ name: l.name, key: l.key, children: C.filter(c => c.layer === l.key).map(c => ({ c })) })).filter(l => l.children.length) })).filter(g => g.children.length) };
  const maxScore = Math.max(1, ...C.map(c => c.activity.score));
  let mode = 'activity', tierF = '';
  const shade = c => {
    if (mode === 'activity') { const sc = c.activity.score; if (!sc) return 0; return 1 + Math.min(7, Math.floor(Math.sqrt(sc / maxScore) * 7.999)); }
    const mo = monthsAgo(c.round_ym); if (mo == null) return 0; return Math.max(1, 8 - Math.min(7, Math.floor(mo / 3)));  // 0–2 months = brightest
  };
  const box = $('#t-map');
  function drawMap() {
    const W = Math.max(box.parentElement.clientWidth, 720), H = W < 900 ? 560 : 600;
    box.style.width = W + 'px'; box.style.height = H + 'px';
    const root = d3.hierarchy(tree).sum(d => d.c && (!tierF || d.c.tier === tierF) ? size(d.c) : 0).sort((a, b) => b.value - a.value);
    d3.treemap().size([W, H]).paddingOuter(3).paddingTop(d => d.depth === 1 ? 20 : d.depth === 2 ? 16 : 0).paddingInner(2).round(true)(root);
    let h = '';
    root.descendants().forEach(n => {
      const w = n.x1 - n.x0, hh = n.y1 - n.y0;
      if (!n.value) return;
      if (n.depth === 1) h += `<div class="tm-g" style="left:${n.x0}px;top:${n.y0}px;width:${w}px;height:${hh}px"><span style="--gc:var(--g-${n.data.key})">${esc(n.data.name)}</span></div>`;
      else if (n.depth === 2) h += `<div class="tm-l" style="left:${n.x0}px;top:${n.y0}px;width:${w}px;height:${hh}px"><span>${w > 60 ? esc(n.data.name) : ''}</span></div>`;
      else if (n.depth === 3) {
        const c = n.data.c, i = shade(c), big = w > 64 && hh > 34, sm = w > 34 && hh > 16;
        const nm = c.name.replace(/\s*\(.*?\)/, '');
        const sub = mode === 'activity' ? (c.activity.n90 ? c.activity.n90 + ' signals' : '') : ymLabel(c.round_ym);
        h += `<button class="tm-c" data-open="${esc(c.id)}" data-id="${esc(c.id)}" style="left:${n.x0}px;top:${n.y0}px;width:${w}px;height:${hh}px;background:${SEQ[i]};color:${seqInk(i)}">${sm ? `<b>${esc(nm)}</b>` : ''}${big ? `<small>${esc(c.val_usd ? fmtUSD(c.val_usd) : c.stage === 'public' ? 'Listed' : '')}${sub ? ' · ' + esc(sub) : ''}</small>` : ''}</button>`;
      }
    });
    box.innerHTML = h;
    $('#t-map-key').innerHTML = `<span class="ramp">${SEQ.map(c => `<i style="background:${c}"></i>`).join('')}</span><span>${mode === 'activity' ? 'none → most signals in the last 90 days (news, filings and deals, with recent items weighted more)' : 'no dated round → round in the last 3 months'}</span><span class="note">Tile area: latest private valuation (square-root scaled). Listed and undisclosed companies take their segment's median.</span>`;
  }
  box.addEventListener('mousemove', e => {
    const b = e.target.closest('.tm-c'); if (!b) return tip(e, null);
    const c = byId[b.dataset.id], lead = (adj[c.id] || []).filter(x => x.type === 'lead' && x.t === c.id).map(x => byId[x.s] && byId[x.s].name).filter(Boolean);
    tip(e, `<b>${esc(c.name)}</b><div class="note">${esc(layerName[c.layer])} · ${esc(c.hq)}</div><dl><dt>Valuation</dt><dd>${esc(c.valuation || '—')}</dd><dt>Latest</dt><dd>${esc(c.round)}</dd>${lead.length ? `<dt>Lead</dt><dd>${esc(lead.slice(0, 3).join(', '))}</dd>` : ''}${c.financials && c.financials.revenue ? `<dt>Revenue</dt><dd>${esc(c.financials.revenue)}${c.financials.period ? ' · ' + esc(c.financials.period) : ''}</dd>` : ''}<dt>Signals</dt><dd>${c.activity.n30} in 30d · ${c.activity.n90} in 90d</dd></dl><div class="note">Click to open in the network</div>`);
  });
  box.addEventListener('mouseleave', e => tip(e, null));
  document.querySelectorAll('[data-tier]').forEach(b => b.addEventListener('click', () => { tierF = b.dataset.tier; document.querySelectorAll('[data-tier]').forEach(x => x.setAttribute('aria-pressed', x === b)); drawMap(); Analytics.track('terminal_tier', { tier: tierF }); }));
  document.querySelectorAll('[data-color]').forEach(b => b.addEventListener('click', () => { mode = b.dataset.color; document.querySelectorAll('[data-color]').forEach(x => x.setAttribute('aria-pressed', x === b)); drawMap(); Analytics.track('terminal_color', { mode }); }));
  drawMap(); let rt; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (!$('#v-terminal').hidden) { drawMap(); drawFlow(); } }, 150); });
  G.termRedraw = () => { drawMap(); drawFlow(); };

  // ---- signals timeline ----
  $('#t-signals').innerHTML = feed.slice(0, 12).map(r => { const cos = (r.c || []).filter(x => byId[x]); return `<li class="k-${esc(r.k)}"><div class="tl-meta"><span class="kb k-${esc(r.k)}">${esc(KIND[r.k] || r.k)}</span><span class="mono">${esc(r.d)}</span>${cos.length ? ' · ' + cos.slice(0, 2).map(x => `<button class="linkish" data-open="${esc(x)}">${esc(byId[x].name.replace(/\s*\(.*?\)/, ''))}</button>`).join(', ') : ''}</div><a href="${esc(r.u)}" target="_blank" rel="noopener">${esc(r.t)}</a></li>`; }).join('') || '<li class="note">No signals collected yet.</li>';

  // ---- deal flow ----
  const leadsOf = id => (adj[id] || []).filter(x => x.type === 'lead' && x.t === id).map(x => byId[x.s]).filter(Boolean);
  const deals = C.filter(c => c.round_ym && !['public', 'big', 'gov'].includes(c.stage)).sort((a, b) => b.round_ym.localeCompare(a.round_ym)).slice(0, 14);
  $('#t-deals').innerHTML = deals.map(c => `<tr data-open="${esc(c.id)}" tabindex="0"><td class="mono">${esc(ymLabel(c.round_ym))}</td><td title="${esc(layerName[c.layer])}"><i class="dot" style="background:var(--g-${GROUP[c.layer]})"></i><b>${esc(c.name.replace(/\s*\(.*?\)/, ''))}</b></td><td class="clip">${esc(c.round.split(' · ')[0].split(';')[0])}</td><td class="num mono">${esc(fmtUSD(c.val_usd))}</td><td class="clip">${esc(leadsOf(c.id).slice(0, 2).map(x => x.name).join(', ') || '—')}</td></tr>`).join('');

  // ---- capital flow (sankey) ----
  function drawFlow() {
    const el = $('#t-flow'); if (!d3.sankey) { el.innerHTML = '<p class="note">Flow chart unavailable.</p>'; return; }
    const W = Math.max(320, el.clientWidth), H = 340;
    const nodes = [], idx = {}; const node = (k, label, col) => { if (!(k in idx)) { idx[k] = nodes.length; nodes.push({ k, label, col }); } return idx[k]; };
    const agg = {};
    A.edges.filter(e => e.type === 'invest' || e.type === 'lead').forEach(e => {
      const i = byId[e.s], c = byId[e.t]; if (!i || !c || c.type !== 'company') return;
      const t = invType(i), g = GROUP[c.layer], st = stageBucket(c.stage);
      const a = 'T:' + t, b = 'G:' + g, z = 'S:' + st;
      agg[a + '|' + b] = (agg[a + '|' + b] || 0) + 1; agg[b + '|' + z] = (agg[b + '|' + z] || 0) + 1;
    });
    const links = Object.entries(agg).map(([k, v]) => { const [a, b] = k.split('|'); return { a, b, value: v }; });
    links.forEach(l => { [l.a, l.b].forEach(k => node(k, k.slice(2), k[0] === 'G' ? `var(--g-${k.slice(2)})` : 'var(--muted)')); });
    nodes.forEach(n => { if (n.k[0] === 'G') n.label = GROUP_NAME[n.k.slice(2)] || n.label; });
    const graph = d3.sankey().nodeWidth(10).nodePadding(10).nodeSort(null).extent([[1, 6], [W - 1, H - 6]])({ nodes: nodes.map(n => ({ ...n })), links: links.map(l => ({ source: idx[l.a], target: idx[l.b], value: l.value })) });
    const svg = d3.create('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Sankey of investment links from investor type to segment to company stage');
    svg.append('g').selectAll('path').data(graph.links).join('path').attr('d', d3.sankeyLinkHorizontal()).attr('fill', 'none')
      .attr('stroke', d => d.source.k[0] === 'G' ? `var(--g-${d.source.k.slice(2)})` : d.target.k[0] === 'G' ? `var(--g-${d.target.k.slice(2)})` : 'var(--muted)')
      .attr('stroke-opacity', .32).attr('stroke-width', d => Math.max(1, d.width))
      .on('mousemove', (e, d) => tip(e, `<b>${esc(d.source.label)} → ${esc(d.target.label)}</b><div class="note">${d.value} investment links</div>`)).on('mouseleave', e => tip(e, null))
      .on('mouseenter', function () { d3.select(this).attr('stroke-opacity', .6); }).on('mouseout', function () { d3.select(this).attr('stroke-opacity', .32); });
    const nd = svg.append('g').selectAll('g').data(graph.nodes).join('g');
    nd.append('rect').attr('x', d => d.x0).attr('y', d => d.y0).attr('width', d => d.x1 - d.x0).attr('height', d => Math.max(1, d.y1 - d.y0)).attr('rx', 2).attr('fill', d => d.col);
    nd.append('text').attr('x', d => d.x0 < W / 2 ? d.x1 + 6 : d.x0 - 6).attr('y', d => (d.y0 + d.y1) / 2).attr('dy', '.35em').attr('text-anchor', d => d.x0 < W / 2 ? 'start' : 'end')
      .attr('class', 'sk-l').text(d => `${d.label} · ${d.value}`);
    el.innerHTML = ''; el.appendChild(svg.node());
  }
  drawFlow();

  // ---- segment momentum ----
  const seg = A.layers.map(l => { const cs = C.filter(c => c.layer === l.key); return { l, n: cs.length, sc: cs.reduce((a, c) => a + c.activity.score, 0), deals: cs.reduce((a, c) => a + c.activity.deals90, 0) }; }).filter(x => x.n).sort((a, b) => b.sc - a.sc);
  const mx = Math.max(1, ...seg.map(x => x.sc));
  $('#t-bars').innerHTML = seg.map(x => `<div class="mbar"><span class="bl"><i class="dot" style="background:var(--g-${x.l.group})"></i>${esc(x.l.name)}</span><span class="bt"><i style="width:${(x.sc / mx * 100).toFixed(1)}%"></i></span><span class="bv mono">${x.sc.toFixed(1)}</span></div>`).join('');

  // ---- forecast track record ----
  const F = window.ATLAS_FORECASTS;
  const sealed = F && F.sealed ? F.sealed.length : 0, revealed = F && F.revealed ? F.revealed.length : 0;
  $('#t-fc').innerHTML = `<div class="fc-stats"><div><div class="v mono">${sealed}</div><div class="k">forecasts sealed</div></div><div><div class="v mono">${revealed}</div><div class="k">revealed and scored</div></div><div><div class="v mono">—</div><div class="k">hit rate vs. base rate</div></div></div>
    <p class="note">Each forecast (next round, exit, segment heat, investor match) is hashed and committed to the public repository before the outcome is known, then revealed and scored. Only results are published, and the models stay private.</p>`;
}

const TIER_NAME = { listed: 'Listed and big tech', growth: 'Private growth', early: 'Early stage', other: 'Other' };
const REGION_NAME = { us: 'United States', cn: 'China', eu: 'Europe and UK', jkt: 'Japan, Korea, Taiwan', il: 'Israel', me: 'Middle East', other: 'Other' };
const BG_NAME = { academia: 'Academia', bigtech: 'Big tech', startup: 'Startup operator', repeat_founder: 'Repeat founder', industry: 'Industry', military: 'Military', finance: 'Finance', government: 'Government', other: 'Other' };
// ---------- analysis ----------
const pct = x => (x * 100).toFixed(x < 0.1 ? 1 : 0) + '%';
const short = n => n.replace(/\s*\(.*?\)/, '');
function renderMarketState() {
  if (!FIELD || !FIELD.segments) {
    const t = $('#ms-t'); if (t) t.textContent = 'Market-state layer (data/field.json) not loaded.';
    return;
  }
  const o = FIELD.overall, S = FIELD.segments;
  const segs = Object.entries(S).sort((a, b) => (b[1].temperature || -1) - (a[1].temperature || -1));
  const hot = S[o.hottest_segment], cold = S[o.coldest_segment];
  const momTxt = o.capital_momentum_2q == null ? '—'
    : o.capital_momentum_2q + '× ' + (o.capital_momentum_2q > 1.1 ? 'accelerating' : o.capital_momentum_2q < 0.9 ? 'cooling' : 'flat');
  $('#ms-t').textContent = `Across ${o.companies} companies (${o.priced_private} with a private valuation summing ${fmtUSD(o.private_val_sum_usd)}), `
    + `capital is concentrated (HHI ${o.concentration_hhi.toFixed(2)}) in ${hot.label}, the hottest segment. `
    + `${cold.label} is the coolest. Funding is ${o.capital_momentum_2q != null && o.capital_momentum_2q > 1.1 ? 'accelerating' : 'steady'} (${momTxt}).`;
  const cards = [
    ['Tracked private value', fmtUSD(o.private_val_sum_usd), o.priced_private + ' priced companies'],
    ['Capital concentration', o.concentration_hhi.toFixed(2), 'HHI across segments (1 = one segment)'],
    ['Hottest segment', hot.label, 'temperature ' + hot.temperature],
    ['Funding momentum', (o.capital_momentum_2q != null ? o.capital_momentum_2q + '×' : '—'), 'rounds, last 2Q vs prior 2Q'],
  ];
  $('#ms-cards').innerHTML = cards.map(c => `<div class="mscard"><div class="k">${esc(c[0])}</div><div class="v">${esc(String(c[1]))}</div><div class="n">${esc(c[2])}</div></div>`).join('');
  renderMacro();
  $('#ms-temp').innerHTML = `<div class="bars">${segs.map(([g, s]) => `<div class="mbar"><span class="bl"><i class="dot" style="background:var(--g-${g})"></i>${esc(s.label)}</span><span class="bt"><i style="width:${s.temperature || 0}%;background:var(--g-${g})"></i></span><span class="bv mono">${s.temperature == null ? '—' : s.temperature}</span></div>`).join('')}</div>`;
  const q = Object.entries(FIELD.timeseries.rounds_by_quarter).slice(-12), mx = Math.max(1, ...q.map(x => x[1]));
  $('#ms-fund').innerHTML = `<div class="qbars">${q.map(([k, n]) => `<i style="height:${Math.round(n / mx * 100)}%" title="${esc(k)}: ${n} rounds"></i>`).join('')}</div>`
    + `<div class="qxs">${q.map(([k]) => `<span>${esc(k.replace('-', ' '))}</span>`).join('')}</div>`;
}

function renderMacro() {
  const wrap = $('#ms-macro-wrap'); if (!wrap) return;
  const M = FIELD && FIELD.macro;
  if (!M || !M.regime) { wrap.hidden = true; return; }
  wrap.hidden = false;
  const r = M.regime, s = M.series || {}, O = FIELD.overall || {};
  $('#ms-macro-src').textContent = (M.source || '') + (M.as_of ? ' · ' + M.as_of : '');
  const riskTxt = r.risk_index != null ? ` risk-on index ${r.risk_index}/100.` : '';
  $('#ms-macro-t').innerHTML = `<b>Conditions: ${esc(r.conditions || '—')}.</b> ${esc(O.macro_read || '')}<span class="note">${esc(riskTxt)}</span>`;
  const fmtVal = e => e.kind === 'index' ? Math.round(e.latest).toLocaleString() : (e.unit === '%' ? e.latest.toFixed(2) + '%' : e.latest.toFixed(1));
  const card = k => {
    const e = s[k]; if (!e) return '';
    const pct = e.kind === 'index', chg = pct ? e.d3m_pct : e.d3m;
    let cls = 'flat', arrow = '→';
    if (chg > 0.0001) { arrow = '▲'; cls = (k === 'nasdaq') ? 'ok' : 'warn'; }
    else if (chg < -0.0001) { arrow = '▼'; cls = (k === 'nasdaq') ? 'warn' : 'ok'; }
    const chgTxt = chg == null ? '' : ((chg > 0 ? '+' : '') + (pct ? chg.toFixed(1) + '%' : chg.toFixed(2)) + ' 3m');
    return `<div class="mscard macro"><div class="k">${esc(e.label)}</div><div class="v">${esc(fmtVal(e))}</div><div class="n chg ${cls}">${arrow} ${esc(chgTxt)}</div></div>`;
  };
  $('#ms-macro').innerHTML = ['ust10y', 'fedfunds', 'vix', 'hy_oas', 'nasdaq'].map(card).join('');
}

function renderAnalysis() {
  const C = A.companies;
  // 1. concentration
  const valued = C.filter(c => c.val_usd).sort((a, b) => b.val_usd - a.val_usd);
  const tot = valued.reduce((a, c) => a + c.val_usd, 0) || 1;
  const top5 = valued.slice(0, 5), top5s = top5.reduce((a, c) => a + c.val_usd, 0) / tot;
  const byG = {}; valued.forEach(c => { const g = GROUP[c.layer]; byG[g] = (byG[g] || 0) + c.val_usd; });
  $('#a-conc-t').textContent = `The five most valuable private companies (${top5.map(c => short(c.name)).join(', ')}) hold ${pct(top5s)} of the ${fmtUSD(tot)} in latest private valuations across ${valued.length} companies with a disclosed figure.`;
  $('#a-conc').innerHTML = `<div class="bars">${A.groups.filter(g => byG[g.key]).sort((a, b) => byG[b.key] - byG[a.key]).map(g => `<div class="mbar"><span class="bl"><i class="dot" style="background:var(--g-${g.key})"></i>${esc(g.name)}</span><span class="bt"><i style="width:${(byG[g.key] / tot * 100).toFixed(1)}%;background:var(--g-${g.key})"></i></span><span class="bv mono">${pct(byG[g.key] / tot)}</span></div>`).join('')}</div>
    <div class="note" style="margin-top:10px">Largest: ${valued.slice(0, 8).map(c => `<button class="linkish" data-open="${esc(c.id)}">${esc(short(c.name))}</button> ${fmtUSD(c.val_usd)}`).join(' · ')}</div>`;
  // 1b. tiers
  const TT = { listed: ['Listed and big tech', 'Exchange filings (10-K, 10-Q, 8-K and their Chinese, Japanese and Hong Kong equivalents), live quotes, segment revenue and guidance.', 'Earnings and guidance, capex plans, segment growth, index and fund flows.'],
    growth: ['Private growth (Series C+)', 'Round announcements, valuations, secondary sales, IPO filings and pre-IPO rounds, customer and contract news.', 'Valuation step-ups, time between rounds, crossover investors arriving, listing preparation.'],
    early: ['Early stage (seed to Series B)', 'Founders and their track record, lead investors, SEC Form D, papers, open-source code and hiring.', 'Team pedigree, investor quality, technical output, first customers.'] };
  $('#a-tiers').innerHTML = ['listed', 'growth', 'early'].map(t => { const cs = C.filter(c => c.tier === t); const v = cs.reduce((a, c) => a + (c.val_usd || 0), 0); const sig = cs.reduce((a, c) => a + c.activity.n90, 0);
    return `<div class="tier3"><div class="eyebrow">${esc(TT[t][0])}</div><div class="t3n"><span class="mono">${cs.length}</span> companies${v && t !== 'listed' ? ` · <span class="mono">${fmtUSD(v)}</span> private value` : ''} · <span class="mono">${sig}</span> signals in 90 days</div><dl class="kv"><dt>Data</dt><dd>${esc(TT[t][1])}</dd><dt>Signals</dt><dd>${esc(TT[t][2])}</dd></dl><div class="note">${cs.slice().sort((a, b) => (b.val_usd || 0) - (a.val_usd || 0) || b.activity.score - a.activity.score).slice(0, 6).map(c => `<button class="linkish" data-open="${esc(c.id)}">${esc(short(c.name))}</button>`).join(' · ')}</div></div>`; }).join('');
  // 1c. founders
  const withF = C.filter(c => (c.founders || []).length && (c.tier === 'early' || c.tier === 'growth'));
  const F = withF.flatMap(c => c.founders.map(f => ({ ...f, c })));
  if (F.length) {
    const bg = {}; F.forEach(f => (f.background || []).forEach(b => bg[b] = (bg[b] || 0) + 1));
    const byCo = key => { const o = {}; withF.forEach(c => { const set = new Set(c.founders.flatMap(f => f[key] || [])); set.forEach(k => o[k] = (o[k] || 0) + 1); }); return o; };
    const prior = byCo('orgs'), edu = byCo('schools');
    const withEdu = F.filter(f => (f.schools || []).length || f.degree), phd = F.filter(f => f.degree === 'PhD').length;
    const top = o => Object.entries(o).sort((a, b) => b[1] - a[1]);
    const share = k => (bg[k] || 0) / F.length;
    $('#a-fnd-t').textContent = `${F.length} founders across ${withF.length} startups. ${pct(share('academia'))} come from academia, ${pct(share('bigtech'))} from big tech and ${pct(share('repeat_founder'))} have founded a company before.`;
    $('#a-fnd').innerHTML = `<div class="bars">${top(bg).map(([k, v]) => `<div class="mbar"><span class="bl">${esc(BG_NAME[k] || k)}</span><span class="bt"><i style="width:${(v / F.length * 100).toFixed(1)}%"></i></span><span class="bv mono">${pct(v / F.length)}</span></div>`).join('')}</div>
      <p class="note" style="margin-top:10px">Education is known for ${withEdu.length} of ${F.length} founders${withEdu.length ? `, and ${phd} of them hold a PhD` : ''}. Employer and school counts are numbers of companies with at least one founder from that organisation. Categories: Academia means faculty or a university research lab. Big tech means a large technology company. Startup operator means an earlier role at a startup. Repeat founder means the founder started a company before. Industry means an established industrial, automotive or hardware company. A founder can have several.</p>
      <div class="cols2"><div><h4 class="mini">Most common prior employers</h4><ol class="mini">${top(prior).slice(0, 8).map(([k, v]) => `<li>${esc(k)} <span class="note mono">${v}</span></li>`).join('')}</ol></div><div><h4 class="mini">Most common schools</h4><ol class="mini">${top(edu).slice(0, 8).map(([k, v]) => `<li>${esc(k)} <span class="note mono">${v}</span></li>`).join('')}</ol></div></div>`;
  } else { $('#a-fnd-t').textContent = 'Founder profiles are being compiled from company sites and launch coverage.'; $('#a-fnd').innerHTML = ''; }
  // 1d. investor archetypes
  const ip = A.investors.filter(i => i.profile && i.profile.n >= 2);
  const arch = {}; ip.forEach(i => i.profile.labels.forEach(l => (arch[l] = arch[l] || []).push(i)));
  const ar = Object.entries(arch).sort((a, b) => b[1].length - a[1].length);
  $('#a-arch-t').textContent = ip.length ? `${ip.length} investors with two or more deals. The most common pattern is "${ar[0][0]}" (${ar[0][1].length} investors).` : '';
  $('#a-arch').innerHTML = `<div class="tbl-wrap"><table class="dense"><thead><tr><th>Archetype</th><th class="num">Investors</th><th>Most active</th></tr></thead><tbody>${ar.map(([l, xs]) => `<tr><td><b>${esc(l)}</b></td><td class="num mono">${xs.length}</td><td class="wrap-td ex">${xs.sort((a, b) => b.profile.n - a.profile.n).slice(0, 3).map((i, k, arr) => `<span class="nw"><button class="linkish" data-open="${esc(i.id)}">${esc(i.name)}</button>${k < arr.length - 1 ? ',' : ''}</span>`).join(' ')}</td></tr>`).join('')}</tbody></table></div>`;
  // 2. rotation
  const rot = A.layers.map(l => { const cs = C.filter(c => c.layer === l.key); const n30 = cs.reduce((a, c) => a + c.activity.n30, 0), n90 = cs.reduce((a, c) => a + c.activity.n90, 0); const base = (n90 - n30) / 2; return { l, n30, base, d: n30 - base }; }).filter(x => x.n30 || x.base).sort((a, b) => b.d - a.d);
  const totalSig = rot.reduce((a, x) => a + x.n30 + x.base * 2, 0);
  const up = rot.filter(x => x.d > 0.5), down = rot.filter(x => x.d < -0.5);
  $('#a-rot-t').textContent = totalSig < 60 ? `Early read: collection started on ${A.meta.as_of}, so this compares a small number of signals and will firm up over the coming weeks. ${up.length ? 'Gaining attention: ' + up.slice(0, 3).map(x => x.l.name).join(', ') + '.' : ''}` : `${up.length ? 'Gaining attention: ' + up.slice(0, 3).map(x => x.l.name).join(', ') + '. ' : ''}${down.length ? 'Cooling: ' + down.slice(-3).map(x => x.l.name).join(', ') + '.' : ''}`;
  const mxd = Math.max(1, ...rot.map(x => Math.abs(x.d)));
  $('#a-rot').innerHTML = `<div class="div-bars">${rot.map(x => `<div class="dbar"><span class="bl"><i class="dot" style="background:var(--g-${x.l.group})"></i>${esc(x.l.name)}</span><span class="dt"><i class="${x.d >= 0 ? 'pos' : 'neg'}" style="width:${(Math.abs(x.d) / mxd * 50).toFixed(1)}%"></i></span><span class="bv mono">${x.n30} vs ${x.base.toFixed(1)}</span></div>`).join('')}</div>`;
  // 3. valuation ranges
  function drawVal() {
    const rows = A.layers.map(l => ({ l, cs: C.filter(c => c.layer === l.key && c.val_usd).sort((a, b) => a.val_usd - b.val_usd) })).filter(r => r.cs.length);
    const el = $('#a-val'), W = Math.max(640, el.parentElement.clientWidth), rh = 26, H = rows.length * rh + 34, L = 210, R = 20;
    const x = d3.scaleLog().domain([1e7, 1e11]).range([L, W - R]).clamp(true);
    let h = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Valuation ranges by segment">`;
    [1e7, 1e8, 1e9, 1e10, 1e11].forEach(t => h += `<line x1="${x(t)}" x2="${x(t)}" y1="6" y2="${H - 22}" class="gl"/><text x="${x(t)}" y="${H - 6}" class="ax" text-anchor="middle">${fmtUSD(t)}</text>`);
    rows.forEach((r, i) => {
      const y = 16 + i * rh, med = r.cs[Math.floor(r.cs.length / 2)].val_usd;
      h += `<text x="0" y="${y + 4}" class="sk-l">${esc(r.l.name)}</text>`;
      if (r.cs.length > 1) h += `<line x1="${x(r.cs[0].val_usd)}" x2="${x(r.cs[r.cs.length - 1].val_usd)}" y1="${y}" y2="${y}" stroke="var(--line2)" stroke-width="2"/>`;
      h += `<line x1="${x(med)}" x2="${x(med)}" y1="${y - 7}" y2="${y + 7}" stroke="var(--soft)" stroke-width="2"/>`;
      r.cs.forEach(c => h += `<circle cx="${x(c.val_usd)}" cy="${y}" r="5" fill="var(--g-${GROUP[c.layer]})" stroke="var(--surface)" stroke-width="2" data-id="${esc(c.id)}" data-open="${esc(c.id)}" style="cursor:pointer"/>`);
    });
    el.innerHTML = h + '</svg>';
    const big = rows.map(r => ({ r, med: r.cs[Math.floor(r.cs.length / 2)].val_usd })).sort((a, b) => b.med - a.med);
    $('#a-val-t').textContent = big.length ? `Highest median: ${big[0].r.l.name} at ${fmtUSD(big[0].med)}. Lowest: ${big[big.length - 1].r.l.name} at ${fmtUSD(big[big.length - 1].med)}. The vertical tick marks each segment's median.` : '';
  }
  $('#a-val').addEventListener('mousemove', e => { const d = e.target.closest('circle[data-id]'); if (!d) return tip(e, null); const c = byId[d.dataset.id]; tip(e, `<b>${esc(c.name)}</b><div class="note">${esc(layerName[c.layer])}</div><dl><dt>Valuation</dt><dd>${esc(c.valuation)}</dd><dt>Latest</dt><dd>${esc(c.round)}</dd></dl>`); });
  $('#a-val').addEventListener('mouseleave', e => tip(e, null));
  drawVal(); G.anaRedraw = drawVal;
  // 4. investors in motion
  const invRows = A.investors.map(i => { const port = (adj[i.id] || []).filter(e => e.s === i.id && ['invest', 'lead'].includes(e.type)).map(e => byId[e.t]).filter(c => c && c.type === 'company'); const act = port.filter(c => c.activity.n90); const sc = port.reduce((a, c) => a + c.activity.score, 0); const top = act.sort((a, b) => b.activity.score - a.activity.score)[0]; return { i, n: act.length, sc, top }; }).filter(x => x.n).sort((a, b) => b.sc - a.sc).slice(0, 10);
  $('#a-inv-t').textContent = invRows.length ? `${invRows[0].i.name} has the most activity across its holdings, led by ${short(invRows[0].top.name)}.` : 'No portfolio activity collected yet.';
  $('#a-inv').innerHTML = invRows.map(x => `<tr data-open="${esc(x.i.id)}"><td><b>${esc(x.i.name)}</b></td><td class="num mono">${x.n}</td><td class="num mono">${x.sc.toFixed(1)}</td><td>${esc(short(x.top.name))}</td></tr>`).join('');
  // 5. co-investment pairs
  const pairs = {};
  C.forEach(c => { const inv = [...new Set((adj[c.id] || []).filter(e => e.t === c.id && ['invest', 'lead'].includes(e.type)).map(e => e.s))].sort(); for (let a = 0; a < inv.length; a++) for (let b = a + 1; b < inv.length; b++) { const k = inv[a] + '|' + inv[b]; (pairs[k] = pairs[k] || []).push(c); } });
  const pr = Object.entries(pairs).filter(([, v]) => v.length >= 2).sort((a, b) => b[1].length - a[1].length).slice(0, 10);
  $('#a-pairs-t').textContent = pr.length ? `${byId[pr[0][0].split('|')[0]].name} and ${byId[pr[0][0].split('|')[1]].name} appear together most often, in ${pr[0][1].length} companies.` : '';
  $('#a-pairs').innerHTML = pr.map(([k, v]) => { const [a, b] = k.split('|'); return `<tr><td><button class="linkish" data-open="${esc(a)}">${esc(byId[a].name)}</button> + <button class="linkish" data-open="${esc(b)}">${esc(byId[b].name)}</button></td><td class="num mono">${v.length}</td><td class="wrap-td ex">${esc(v.slice(0, 3).map(c => short(c.name)).join(', '))}</td></tr>`; }).join('');
  // 6. open situations
  const open = C.filter(c => c.status === 't' || c.stage === 'pipeline').map(c => ({ c, st: c.stage === 'pipeline' ? 'Listing in progress' : c.stage === 'acq' ? 'Deal pending' : 'Round in talks' }));
  $('#a-open').innerHTML = open.map(o => `<tr data-open="${esc(o.c.id)}"><td><b>${esc(short(o.c.name))}</b></td><td>${esc(o.st)}</td><td class="wrap-td">${esc(o.c.round)}</td></tr>`).join('');
}

// ---------- predict (local until accounts launch) ----------
function renderPredict() {
  const Q = A.questions || [], KEY = 'atlas_forecasts';
  const today = A.meta.as_of;
  const mine = () => store.get(KEY, {});
  const isClosed = q => (new Date().toISOString().slice(0, 10)) > q.closes;
  const cats = [...new Set(Q.map(q => q.category))];
  $('#p-cat').innerHTML = '<option value="">All categories</option>' + cats.map(c => `<option>${esc(c)}</option>`).join('');
  const fmtD = d => { const [y, m, dd] = d.split('-'); return `${+dd} ${MONTHS[+m - 1]} ${y}`; };
  function stats() {
    const m = mine(), made = Q.filter(q => m[q.id]), res = made.filter(q => q.outcome != null);
    const brier = res.length ? res.reduce((a, q) => a + (m[q.id].p / 100 - q.outcome) ** 2, 0) / res.length : null;
    $('#p-stats').innerHTML = [[`${made.length} / ${Q.length}`, 'questions forecast'], [res.length, 'resolved'], [brier == null ? '—' : brier.toFixed(3), 'your Brier score (lower is better)'], ['0.250', 'always saying 50%'], ['—', 'crowd average (with accounts)'], ['—', 'Atlas model (sealed, revealed at resolution)']]
      .map(([v, k]) => `<div class="kpi"><div class="v mono">${esc(v)}</div><div class="k">${esc(k)}</div></div>`).join('');
  }
  function card(q) {
    const f = mine()[q.id], closed = isClosed(q), res = q.outcome != null;
    const p = f ? f.p : 50;
    const score = res && f ? ((f.p / 100 - q.outcome) ** 2).toFixed(3) : null;
    return `<article class="q panel" data-q="${esc(q.id)}">
      <div class="q-top"><span class="kb">${esc(q.category)}</span><span class="note">${res ? 'Resolved ' + (q.outcome ? 'Yes' : 'No') : closed ? 'Closed for forecasts' : 'Forecasts close ' + fmtD(q.closes)} · resolves by ${fmtD(q.resolves)}</span></div>
      <h3>${esc(q.title)}</h3>
      <p class="muted q-ctx">${esc(q.context)}</p>
      <details><summary>Resolution rule</summary><p class="note">${esc(q.criteria)}</p></details>
      <div class="q-cos">${(q.companies || []).filter(x => byId[x]).map(x => chip(byId[x])).join('')}</div>
      <div class="q-in">
        <label class="sr" for="r-${esc(q.id)}">Probability of Yes</label>
        <input type="range" min="1" max="99" step="1" value="${p}" id="r-${esc(q.id)}" ${closed || res ? 'disabled' : ''} aria-valuetext="${p}% chance of Yes">
        <output class="mono" for="r-${esc(q.id)}">${p}%</output>
        <button class="btn primary" data-save="${esc(q.id)}" ${closed || res ? 'disabled' : ''}>${f ? 'Update' : 'Submit'}</button>
      </div>
      <div class="note q-status">${f ? `Your forecast: <b class="mono">${f.p}%</b> · saved ${new Date(f.t).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}${f.h && f.h.length > 1 ? ` · ${f.h.length - 1} update${f.h.length > 2 ? 's' : ''}` : ''}` : 'No forecast yet.'}${score ? ` · score <b class="mono">${score}</b>` : ''}</div>
    </article>`;
  }
  function draw() {
    const cat = $('#p-cat').value, st = $('#p-state').value, m = mine();
    const rows = Q.filter(q => (!cat || q.category === cat) && (!st || (st === 'todo' ? !m[q.id] : st === 'done' ? !!m[q.id] : q.outcome != null)));
    $('#p-count').textContent = rows.length + ' questions';
    $('#p-list').innerHTML = rows.map(card).join('') || '<div class="empty"><b>No questions match</b></div>';
    stats();
  }
  $('#p-list').addEventListener('input', e => { if (e.target.type === 'range') { const o = e.target.parentElement.querySelector('output'); o.textContent = e.target.value + '%'; e.target.setAttribute('aria-valuetext', e.target.value + '% chance of Yes'); } });
  $('#p-list').addEventListener('click', e => {
    const b = e.target.closest('[data-save]'); if (!b) return;
    const id = b.dataset.save, v = +$('#r-' + CSS.escape(id)).value, m = mine();
    const prev = m[id]; m[id] = { p: v, t: Date.now(), h: [...((prev && prev.h) || []), { p: v, t: Date.now() }] };
    store.set(KEY, m); Analytics.track('forecast_submit', { q: id, p: v, update: !!prev });
    draw(); toast('Forecast saved in this browser');
  });
  ['#p-cat', '#p-state'].forEach(s => $(s).addEventListener('change', draw));
  $('#p-export').addEventListener('click', () => {
    const txt = JSON.stringify({ exported: new Date().toISOString(), forecasts: mine() }, null, 1);
    if (navigator.clipboard) navigator.clipboard.writeText(txt).then(() => toast('Copied your forecasts'), () => toast('Copy was blocked by the browser'));
  });
  draw();
}

// ---------- talent ----------
function renderTalent() {
  const P = A.people || [], byP = {}; P.forEach(p => byP[p.id] = p);
  const cos = p => p.roles.map(r => byId[r.c]).filter(Boolean);
  const reg = p => (cos(p)[0] || {}).region, grp = p => (cos(p)[0] || {}).group;
  const bgAll = [...new Set(P.flatMap(p => p.background))];
  $('#tl-bg').innerHTML = '<option value="">All backgrounds</option>' + bgAll.map(b => `<option value="${esc(b)}">${esc(BG_NAME[b] || b)}</option>`).join('');
  $('#tl-grp').innerHTML = '<option value="">All segments</option>' + A.groups.map(g => `<option value="${g.key}">${esc(g.name)}</option>`).join('');
  const st = P.filter(p => p.roles.some(r => r.kind === 'founder'));
  $('#tl-kpis').innerHTML = [[P.length, 'people'], [st.length, 'startup founders'], [P.filter(p => p.orgs.length).length, 'with prior employers'], [P.filter(p => p.degree === 'PhD').length, 'with a PhD (where known)'], [P.filter(p => p.background.includes('repeat_founder')).length, 'repeat founders'], [P.filter(p => p.roles.some(r => r.kind === 'key')).length, 'key technical staff']]
    .map(([v, k]) => `<div class="kpi"><div class="v mono">${v}</div><div class="k">${esc(k)}</div></div>`).join('');
  // flow
  function drawFlow() {
    const el = $('#tl-flow'); if (!d3.sankey) return;
    const tops = {}; (A.talent_flow || []).forEach(([o, , n]) => tops[o] = (tops[o] || 0) + n);
    const keep = Object.entries(tops).sort((a, b) => b[1] - a[1]).slice(0, 14).map(x => x[0]);
    const rows = (A.talent_flow || []).filter(([o]) => keep.includes(o));
    if (!rows.length) { el.innerHTML = '<p class="note">No flows yet.</p>'; return; }
    $('#tl-flow-t').textContent = `The largest sources of startup founders are ${keep.slice(0, 4).join(', ')}.`;
    const W = Math.max(320, el.clientWidth), H = Math.max(300, keep.length * 24);
    const nodes = [], idx = {}; const node = (k, label, col) => { if (!(k in idx)) { idx[k] = nodes.length; nodes.push({ k, label, col }); } return idx[k]; };
    rows.forEach(([o, g]) => { node('O:' + o, o, 'var(--muted)'); node('G:' + g, GROUP_NAME[g], `var(--g-${g})`); });
    const graph = d3.sankey().nodeWidth(10).nodePadding(8).extent([[1, 6], [W - 1, H - 6]])({ nodes: nodes.map(n => ({ ...n })), links: rows.map(([o, g, n]) => ({ source: idx['O:' + o], target: idx['G:' + g], value: n })) });
    const svg = d3.create('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Talent flow from prior employers to startup segments');
    svg.append('g').selectAll('path').data(graph.links).join('path').attr('d', d3.sankeyLinkHorizontal()).attr('fill', 'none').attr('stroke', d => d.target.col).attr('stroke-opacity', .35).attr('stroke-width', d => Math.max(1, d.width))
      .on('mousemove', (e, d) => tip(e, `<b>${esc(d.source.label)} → ${esc(d.target.label)}</b><div class="note">${d.value} founder link${d.value > 1 ? 's' : ''}</div>`)).on('mouseleave', e => tip(e, null))
      .on('click', (e, d) => { $('#tl-q').value = d.source.label; draw(); });
    const nd = svg.append('g').selectAll('g').data(graph.nodes).join('g');
    nd.append('rect').attr('x', d => d.x0).attr('y', d => d.y0).attr('width', d => d.x1 - d.x0).attr('height', d => Math.max(1, d.y1 - d.y0)).attr('rx', 2).attr('fill', d => d.col);
    nd.append('text').attr('x', d => d.x0 < W / 2 ? d.x1 + 6 : d.x0 - 6).attr('y', d => (d.y0 + d.y1) / 2).attr('dy', '.35em').attr('text-anchor', d => d.x0 < W / 2 ? 'start' : 'end').attr('class', 'sk-l').text(d => `${d.label} · ${d.value}`);
    el.innerHTML = ''; el.appendChild(svg.node());
  }
  G.talRedraw = drawFlow;
  // table
  function rowsHtml(list) {
    return list.map(p => `<tr data-person="${esc(p.id)}"><td><div class="prow">${avatar(p.name, p.links, 30)}<b>${personName(p.name, p.links)}</b></div></td><td>${p.roles.map(r => `${esc(r.role || '')} · ${byId[r.c] ? `<button class="linkish" data-open="${esc(r.c)}">${esc(short(byId[r.c].name))}</button>` : ''}`).join('<br>')}</td><td>${p.background.map(b => `<span class="tag">${esc(BG_NAME[b] || b)}</span>`).join(' ')}</td><td>${esc(p.orgs.slice(0, 3).join(', ') || '—')}</td><td>${esc([p.degree, p.schools.join(', ')].filter(Boolean).join(' · ') || '—')}</td></tr>`).join('');
  }
  function draw() {
    const q = $('#tl-q').value.trim().toLowerCase(), b = $('#tl-bg').value, g = $('#tl-grp').value, r = $('#tl-reg').value;
    const list = P.filter(p => (!b || p.background.includes(b)) && (!g || grp(p) === g) && (!r || reg(p) === r) && (!q || [p.name, ...p.orgs, ...p.schools, ...cos(p).map(c => c.name), ...p.notes].join(' ').toLowerCase().includes(q)));
    $('#tl-count').textContent = list.length + ' people';
    $('#tl-rows').innerHTML = rowsHtml(list.slice(0, 400));
  }
  ['#tl-q', '#tl-bg', '#tl-grp', '#tl-reg'].forEach(x => $(x).addEventListener('input', draw));
  // person card
  function card(pid) {
    const p = byP[pid]; if (!p) return;
    const mine = new Set(p.roles.map(r => r.c));
    const peers = P.filter(x => x.id !== pid && (x.roles.some(r => mine.has(r.c)) || x.orgs.some(o => p.orgs.includes(o)) || x.schools.some(sc => p.schools.includes(sc))));
    const why = x => [x.roles.some(r => mine.has(r.c)) ? 'same company' : '', x.orgs.filter(o => p.orgs.includes(o)).join(', '), x.schools.filter(sc => p.schools.includes(sc)).join(', ')].filter(Boolean).join(' · ');
    $('#tl-card').innerHTML = `<div class="eyebrow">${esc(p.background.map(b => BG_NAME[b] || b).join(' · '))}</div><div class="prow">${avatar(p.name, p.links, 56)}<h3>${personName(p.name, p.links)}</h3></div>${linkIcons(p.links)}
      <dl class="kv"><dt>Now</dt><dd>${p.roles.map(r => `${esc(r.role || '')} · ${byId[r.c] ? chip(byId[r.c]) : ''}`).join('<br>')}</dd>
      ${p.orgs.length ? `<dt>Before</dt><dd>${esc(p.orgs.join(', '))}</dd>` : ''}
      ${p.schools.length || p.degree ? `<dt>Education</dt><dd>${esc([p.degree, p.schools.join(', ')].filter(Boolean).join(' · '))}</dd>` : ''}</dl>
      ${p.notes.length ? `<p class="note">${esc(p.notes.join(' '))}</p>` : ''}
      ${peers.length ? `<div class="block"><h4>Connected people (${peers.length})</h4>${peers.slice(0, 14).map(x => `<div><button class="linkish" data-person="${esc(x.id)}">${esc(x.name)}</button> <span class="note">${esc(why(x))}</span></div>`).join('')}</div>` : ''}`;
    Analytics.track('view_person', { id: pid });
  }
  document.addEventListener('click', e => { const t = e.target.closest('[data-person]'); if (!t || e.target.closest('[data-open]') || e.target.closest('a.pname, a.ext')) return; card(t.dataset.person); if (innerWidth < 1000) $('#tl-card').scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  draw(); drawFlow();
}

// ---------- learn ----------
function renderLearn() {
  document.querySelectorAll('.toc a[data-sec]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); if (location.hash !== '#learn') location.hash = '#learn'; setTimeout(() => document.getElementById(a.dataset.sec).scrollIntoView({ behavior: 'smooth', block: 'start' }), 30); }));
  // live examples from the data
  const AU = A.companies.filter(c => c.audit && c.audit.metrics);
  const uniqT = L => { const m = new Map(); L.forEach(c => { const o = m.get(c.audit.ticker); if (!o || c.name.length < o.name.length) m.set(c.audit.ticker, c); }); return [...m.values()]; };
  const asof = A.meta.audit_as_of ? ' · SEC data as of ' + A.meta.audit_as_of.slice(0, 10) : '';
  const live = (id, title, body) => { const el = document.getElementById(id); if (el) el.innerHTML = `<div class="lv-head"><span class="lv-dot"></span>Live in the Atlas · ${esc(title)}<span class="note">${esc(asof)}</span></div>${body}`; };
  const ipo = (A.feed || []).filter(r => r.k === 'ipo').slice(0, 8);
  live('live-ipo', 'listings and filings', ipo.length ? `<ul class="lv-list">${ipo.map(r => `<li><span class="mono note">${esc(r.d)}</span> <a href="${esc(r.u)}" target="_blank" rel="noopener">${esc(r.t)}</a></li>`).join('')}</ul>` : '<p class="note">No listings recorded yet.</p>');
  if (AU.length) {
    const cc = AU.filter(c => c.audit.metrics.cash_conversion != null && c.audit.metrics.net_income > 0).sort((a, b) => a.audit.metrics.cash_conversion - b.audit.metrics.cash_conversion).slice(0, 6);
    live('live-fin', 'weakest cash conversion', `<table class="dense lv"><thead><tr><th>Company</th><th class="num">Net income</th><th class="num">Operating cash flow</th><th class="num">CFO / NI</th></tr></thead><tbody>${cc.map(c => { const m = c.audit.metrics; return `<tr data-open="${esc(c.id)}"><td>${esc(short(c.name))}</td><td class="num mono">${esc(fmtMoney(m.net_income, m.currency))}</td><td class="num mono">${esc(fmtMoney(m.cfo, m.currency))}</td><td class="num mono">${(m.cash_conversion < 0 ? '−' : '') + Math.abs(m.cash_conversion).toFixed(2)}×</td></tr>`; }).join('')}</tbody></table>`);
    const qq = uniqT(AU).filter(c => c.audit.quarter && c.audit.quarter.yoy != null).sort((a, b) => b.audit.quarter.yoy - a.audit.quarter.yoy);
    const qrow = c => { const q = c.audit.quarter; return `<tr data-open="${esc(c.id)}"><td>${esc(short(c.name))}</td><td class="mono">${esc(q.end)}</td><td class="num mono">${esc(fmtMoney(q.revenue, q.currency))}</td><td class="num mono">${q.yoy >= 0 ? '+' : ''}${fpct(q.yoy)}</td></tr>`; };
    live('live-q', 'latest quarter, fastest and slowest growth', `<table class="dense lv"><thead><tr><th>Company</th><th>Quarter end</th><th class="num">Revenue</th><th class="num">YoY</th></tr></thead><tbody>${[...qq.slice(0, 4), ...qq.slice(-3)].map(qrow).join('')}</tbody></table>`);
    const uniq = uniqT(AU);
    const flAll = uniq.filter(c => (c.audit.flags || []).length).sort((a, b) => b.audit.flags.length - a.audit.flags.length), fl = flAll.slice(0, 10);
    live('live-red', `${flAll.length} of ${uniq.length} screened companies flagged · most flags first`, fl.length ? `<table class="dense lv"><thead><tr><th>Company</th><th>Flags</th></tr></thead><tbody>${fl.map(c => `<tr data-open="${esc(c.id)}"><td>${esc(short(c.name))}</td><td>${c.audit.flags.map(f => esc(f[0])).join('<br>')}</td></tr>`).join('')}</tbody></table>` : '<p class="note">No company is flagged on the current screens.</p>');
    $('#ad-pick').innerHTML = uniqT(AU).sort((a, b) => a.name.localeCompare(b.name)).map(c => `<option value="${esc(c.id)}">${esc(short(c.name))} · ${esc(c.audit.ticker)}</option>`).join('');
    const pick = () => { const c = byId[$('#ad-pick').value]; $('#ad-out').innerHTML = c ? auditBlock(c.audit) : ''; };
    $('#ad-pick').addEventListener('change', pick); pick();
  } else {
    ['live-fin', 'live-q', 'live-red'].forEach(id => live(id, 'audit screen', '<p class="note">The SEC financial data is refreshed by the daily job. The first run fills this box.</p>'));
    $('#ad-pick').hidden = true; $('#ad-out').innerHTML = '<p class="note">The SEC financial data is refreshed by the daily job. The first run fills the audit desk.</p>';
  }
  // highlight the section in view
  if ('IntersectionObserver' in window) { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) document.querySelectorAll('.toc a[data-sec]').forEach(a => a.classList.toggle('on', a.dataset.sec === e.target.id)); }), { rootMargin: '-30% 0px -60% 0px' }); document.querySelectorAll('.gsec').forEach(x => io.observe(x)); }
  // Altman Z
  let zm = 'z';
  const num = id => { const v = $('#' + id).value; return v === '' ? null : +v; };
  function z() {
    const ca = num('z-ca'), cl = num('z-cl'), ta = num('z-ta'), tl = num('z-tl'), re = num('z-re'), ebit = num('z-ebit'), mve = num('z-mve'), bve = num('z-bve'), sales = num('z-sales');
    const need = zm === 'z' ? [ca, cl, ta, tl, re, ebit, mve, sales] : [ca, cl, ta, tl, re, ebit, bve];
    if (need.some(v => v == null) || !ta || !tl) { $('#z-out').innerHTML = '<span class="note">Fill in all fields to see the score.</span>'; return; }
    const x1 = (ca - cl) / ta, x2 = re / ta, x3 = ebit / ta;
    let score, zone, parts;
    if (zm === 'z') { const x4 = mve / tl, x5 = sales / ta; score = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5; zone = score > 2.99 ? 'Safe zone (above 2.99)' : score >= 1.81 ? 'Grey zone (1.81 to 2.99)' : 'Distress zone (below 1.81)'; parts = [['Working capital / assets', x1], ['Retained earnings / assets', x2], ['EBIT / assets', x3], ['Market equity / liabilities', x4], ['Sales / assets', x5]]; }
    else { const x4 = bve / tl; score = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4; zone = score > 2.6 ? 'Safe zone (above 2.6)' : score >= 1.1 ? 'Grey zone (1.1 to 2.6)' : 'Distress zone (below 1.1)'; parts = [['Working capital / assets', x1], ['Retained earnings / assets', x2], ['EBIT / assets', x3], ['Book equity / liabilities', x4]]; }
    $('#z-out').innerHTML = `<div class="zs mono">${score.toFixed(2)}</div><div><b>${esc(zone)}</b></div><dl class="kv">${parts.map(([k, v]) => `<dt>${esc(k)}</dt><dd class="mono">${v.toFixed(3)}</dd>`).join('')}</dl><p class="note">A screen for further work, not a verdict. Young, fast-growing companies often score low because retained earnings are negative.</p>`;
  }
  document.querySelectorAll('.zgrid input').forEach(i => i.addEventListener('input', z));
  document.querySelectorAll('[data-zm]').forEach(b => b.addEventListener('click', () => { zm = b.dataset.zm; document.querySelectorAll('[data-zm]').forEach(x => x.setAttribute('aria-pressed', x === b)); $('#z-mve-l').hidden = zm !== 'z'; $('#z-sales-l').hidden = zm !== 'z'; $('#z-bve-l').hidden = zm === 'z'; z(); }));
  // checklist
  const DD = ['Read the audit report: opinion type, going-concern paragraph, critical or key audit matters', 'Note the auditor, its tenure and any recent change of auditor', 'Write one sentence on how the company makes money', 'Compare revenue growth with receivables growth (DSO trend)', 'Compare net income with operating cash flow over three years', 'Read the revenue-recognition policy and look for multiple-element arrangements', 'Reconcile non-GAAP figures to GAAP line by line', 'Check customer and supplier concentration', 'List related-party transactions and their terms', 'Check share count, options, warrants and dilution', 'For an IPO: use of proceeds, selling shareholders, lock-up expiry, share classes', 'For a Chinese issuer: VIE structure, auditor inspection access, government subsidies in income', 'For a private round: security terms behind the headline valuation', 'For a whitepaper: testable claim, evidence, author incentives, track record', 'Run the Altman Z-score and note the zone'];
  const KEY = 'atlas_dd';
  function drawDD() { const done = store.get(KEY, []); $('#dd-list').innerHTML = DD.map((t, i) => `<li><label><input type="checkbox" data-dd="${i}" ${done.includes(i) ? 'checked' : ''}> ${esc(t)}</label></li>`).join(''); }
  $('#dd-list').addEventListener('change', e => { const i = +e.target.dataset.dd; let d = store.get(KEY, []); d = e.target.checked ? [...new Set([...d, i])] : d.filter(x => x !== i); store.set(KEY, d); });
  $('#dd-reset').addEventListener('click', () => { store.set(KEY, []); drawDD(); });
  drawDD();
}

function renderMarket() {
  const order = A.layers.map(l => l.key);
  const L = Object.fromEntries(A.layers.map(l => [l.key, l]));
  let lastG = null;
  $('#stagekey').innerHTML = STAGE_ORDER.map(s => `<span><i class="sq" style="background:${STAGE_COL[s]}"></i>${esc(A.stages[s] || s)}</span>`).join('');
  $('#stack').innerHTML = order.filter(k => L[k]).map(k => {
    const l = L[k];
    const bar = STAGE_ORDER.filter(s => l.stages[s]).map(s => `<i style="width:${100 * l.stages[s] / l.count}%;background:${STAGE_COL[s]}" title="${esc(A.stages[s])}: ${l.stages[s]}"></i>`).join('');
    const tops = l.top_investors.filter(([id, c]) => c > 1).slice(0, 4).map(([id, c]) => chip(byId[id]) + `<span class="note mono">×${c}</span>`).join(' ');
    const gh = l.group !== lastG ? `<div class="grouphead"><span class="eyebrow">${esc(GROUP_NAME[l.group])}</span></div>` : ''; lastG = l.group;
    return gh + `<div class="layer" style="--c:var(--g-${GROUP[k]})">
      <div><div class="nm">${esc(l.name)}</div><div class="ds">${esc(l.desc)}</div></div>
      <div><div class="bar" aria-label="Stage mix">${bar}</div><div class="layerstats"><span class="mono">${l.count} companies</span><span class="mono">${l.us} US · ${l.count - l.us} outside</span></div></div>
      <div class="taglist">${tops || '<span class="note">No repeat investors yet</span>'}</div></div>`;
  }).join('');
}

// ---------- tables ----------
function renderCompanies() {
  const lf = $('#c-layer'), sf = $('#c-stage');
  lf.innerHTML = '<option value="">All industries</option>' + A.layers.map(l => `<option value="${l.key}">${esc(l.name)}</option>`).join('');
  sf.innerHTML = '<option value="">All stages</option>' + STAGE_ORDER.filter(s => A.stages[s]).map(s => `<option value="${s}">${esc(A.stages[s])}</option>`).join('');
  let sortKey = 'name';
  function rows() {
    const q = $('#c-q').value.trim().toLowerCase(), lv = lf.value, sv = sf.value, rv = $('#c-region').value, tv = $('#c-tier').value;
    let r = A.companies.filter(c => (!lv || c.layer === lv) && (!sv || c.stage === sv) && (!rv || c.region === rv) && (!tv || c.tier === tv) &&
      (!q || (c.name + ' ' + c.desc + ' ' + c.investors_raw + ' ' + c.hq).toLowerCase().includes(q)));
    const deg = id => (adj[id] || []).length;
    r.sort(sortKey === 'links' ? (a, b) => deg(b.id) - deg(a.id) : sortKey === 'layer' ? (a, b) => a.layer.localeCompare(b.layer) : (a, b) => a.name.localeCompare(b.name));
    $('#c-count').textContent = r.length + ' of ' + A.companies.length;
    $('#c-rows').innerHTML = r.map(c => `<tr data-open="${esc(c.id)}"><td class="cname">${esc(c.name)}</td><td>${esc(layerName[c.layer] || c.layer)}</td><td>${esc(TIER_NAME[c.tier] || '')}</td><td>${esc(c.hq)}</td><td>${esc(c.round)}</td><td class="n">${esc(c.valuation || '—')}</td><td>${esc(c.stage_label)}</td><td class="n">${deg(c.id)}</td><td>${c.website ? `<a href="https://${esc(c.website)}" target="_blank" rel="noopener" class="ext">${esc(c.website)} ↗</a>` : '—'}</td><td class="desc">${esc(c.core_tech || c.desc)}</td></tr>`).join('');
  }
  ['#c-q', '#c-layer', '#c-stage', '#c-region', '#c-tier'].forEach(s => $(s).addEventListener('input', rows));
  document.querySelectorAll('#v-companies th button').forEach(b => b.addEventListener('click', () => { sortKey = b.dataset.k; rows(); }));
  rows();
}
function renderInvestors() {
  let kind = '';
  function rows() {
    const q = $('#i-q').value.trim().toLowerCase();
    const r = A.investors.filter(i => (!kind || i.kind === kind) && (!q || i.name.toLowerCase().includes(q))).sort((a, b) => b.deals - a.deals || b.leads - a.leads || a.name.localeCompare(b.name));
    $('#i-count').textContent = r.length + ' of ' + A.investors.length;
    $('#i-rows').innerHTML = r.map(i => {
      const port = (adj[i.id] || []).filter(e => e.s === i.id).map(e => byId[e.t]);
      const layers = {}; port.forEach(c => layers[c.layer] = (layers[c.layer] || 0) + 1);
      return `<tr data-open="${esc(i.id)}"><td class="cname">${esc(i.name)}</td><td>${esc(i.kind === 'angel' ? 'Angel' : i.kind === 'public' ? 'Public / state' : 'Fund or corporate')}</td><td class="n">${i.deals}</td><td class="n">${i.leads}</td><td>${Object.entries(layers).sort((a, b) => b[1] - a[1]).map(([l, c]) => esc(layerName[l] || l) + ' ' + c).join(', ')}</td><td class="desc">${port.slice(0, 6).map(c => esc(c.name)).join(', ')}${port.length > 6 ? '…' : ''}</td></tr>`;
    }).join('');
  }
  $('#i-q').addEventListener('input', rows);
  $('#i-kind').addEventListener('change', e => { kind = e.target.value; rows(); });
  rows();
}
function renderForecasts() {
  const F = window.ATLAS_FORECASTS || null;
  const blocks = [
    ['next_round', 'Next funding round', 'Which companies raise next, when, how much, and the likely lead.', ['company', 'p_raise_12m', 'expected_size_usd', 'likely_leads']],
    ['segment_heat', 'Segment heat', 'Expected funding and company formation by layer over the next four quarters.', ['layer', 'quarter', 'funding_usd', 'new_companies']],
    ['exit', 'M&A and exit odds', 'Probability of acquisition, listing or shutdown within 24 months, with likely acquirers.', ['company', 'p_acquired', 'p_ipo', 'p_shutdown', 'likely_acquirers']],
    ['match', 'Investor–company match', 'Which investors are most likely to back each company, ranked.', ['company', 'investor', 'score', 'reason']],
  ];
  $('#fc-grid').innerHTML = blocks.map(([k, t, d, cols]) => {
    const rows = F && F[k] ? F[k] : null;
    const body = rows ? `<div class="tbl-wrap"><table><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.slice(0, 12).map(r => `<tr>${cols.map(c => `<td>${esc(r[c])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
      : `<div class="empty"><b>Awaiting model output</b><span class="note">Fields: ${cols.map(c => `<code>${esc(c)}</code>`).join(', ')}</span></div>`;
    return `<div class="tier"><div class="eyebrow">Forecast</div><h3>${esc(t)}</h3><p class="muted">${esc(d)}</p>${body}</div>`;
  }).join('');
  $('#fc-meta').textContent = F && F.meta ? `Model ${F.meta.model || ''} · generated ${F.meta.generated || ''}` : 'No forecasts published yet. Each block fills in as soon as forecasts.json is supplied.';
}
function renderPro() {
  $('#pro-cta').addEventListener('click', () => {
    Analytics.track('pro_waitlist_click');
    store.set('atlas_pro_interest', true);
    if (CFG.waitlistUrl) window.open(CFG.waitlistUrl, '_blank', 'noopener');
    else toast('Waitlist opens with the public launch. Star the repo to follow.');
  });
}
function renderAbout() {
  $('#src-n').textContent = A.sources.length.toLocaleString('en-US');
  $('#src-list').innerHTML = A.sources.map(s => `<li><a href="${esc(s[1])}" target="_blank" rel="noopener">${esc(s[0])}</a></li>`).join('');
  $('#an-state').textContent = CFG.analytics ? 'Analytics is configured on this deployment and runs only after you allow it.' : 'Analytics is switched off on this deployment: nothing about your visit is recorded.';
}

// ---------- start ----------
if (window.ATLAS_DATA) boot(window.ATLAS_DATA);
else fetch('data/atlas.json').then(r => r.json()).then(d => fetch('data/field.json').then(r => r.ok ? r.json() : null).catch(() => null).then(fl => { if (fl) window.ATLAS_FIELD = fl; return (CFG.forecastsUrl ? fetch(CFG.forecastsUrl).then(r => r.ok ? r.json() : null) : Promise.resolve(null)).catch(() => null).then(f => { if (f) window.ATLAS_FORECASTS = f; boot(d); }); })).catch(() => { document.body.insertAdjacentHTML('beforeend', '<p class="wrap">Could not load data/atlas.json. Run <code>python3 -m http.server</code> in the repo folder and open http://localhost:8000.</p>'); });
})();
