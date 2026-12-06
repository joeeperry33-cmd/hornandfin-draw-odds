#!/usr/bin/env node
// Build data/pages/<st>.json and data/pages/csv/<st>-<species>.csv: plain odds tables per
// state and species, used by the server-rendered odds pages on hornandfin.com
// (/hunting-guides/draw-odds/<state>/<species>/) and offered as CSV downloads.
// Odds math is copied at build time from tool/hfo.js, like scripts/national/build.js,
// so these pages always agree with the draw odds tool.
// Usage: node scripts/pages/build.js
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const REPO = process.env.HF_REPO || '.';
const MAXP = 40, CSV_LEVELS = [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20];

const src = fs.readFileSync(path.join(REPO, 'tool/hfo.js'), 'utf8');
function between(a, b) { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw new Error('hfo.js layout changed: ' + a); return src.slice(i, j); }
const head = ['var SPN=', 'var RESPOOLS=', 'var S='].map(k => { const i = src.indexOf(k); return src.slice(i, src.indexOf('\n', i)); }).join('\n');
const math = between('// ---------- odds math ----------', '// ---------- render ----------');
const weapon = between('function weaponOf(', '\n');
const ctx = {}; vm.createContext(ctx);
vm.runInContext(head + '\n' + math + '\n' + weapon + '\nthis.api={S:S,SPN:SPN,poolsFor:poolsFor,rowsFor:rowsFor,oddsAt:oddsAt,fullAt:fullAt,lowestDrew:lowestDrew,gains:gains,weaponOf:weaponOf};', ctx);
const A = ctx.api;

const NAMES = { ak: 'Alaska', al: 'Alabama', ar: 'Arkansas', az: 'Arizona', ca: 'California', co: 'Colorado', ct: 'Connecticut', de: 'Delaware', fl: 'Florida', ga: 'Georgia', hi: 'Hawaii', ia: 'Iowa', id: 'Idaho', il: 'Illinois', in: 'Indiana', ks: 'Kansas', ky: 'Kentucky', la: 'Louisiana', ma: 'Massachusetts', md: 'Maryland', me: 'Maine', mi: 'Michigan', mn: 'Minnesota', mo: 'Missouri', ms: 'Mississippi', mt: 'Montana', nc: 'North Carolina', nd: 'North Dakota', ne: 'Nebraska', nh: 'New Hampshire', nj: 'New Jersey', nm: 'New Mexico', nv: 'Nevada', ny: 'New York', oh: 'Ohio', ok: 'Oklahoma', or: 'Oregon', pa: 'Pennsylvania', ri: 'Rhode Island', sc: 'South Carolina', sd: 'South Dakota', tn: 'Tennessee', tx: 'Texas', ut: 'Utah', va: 'Virginia', vt: 'Vermont', wa: 'Washington', wi: 'Wisconsin', wv: 'West Virginia', wy: 'Wyoming' };
const SLUG = { antelope: 'pronghorn', sheep: 'bighorn-sheep', goat: 'mountain-goat', bear: 'black-bear', brown_bear: 'brown-bear', crane: 'sandhill-crane', swan: 'tundra-swan', sage_grouse: 'sage-grouse', sharptail: 'sharp-tailed-grouse', sturgeon: 'lake-sturgeon' };
const slugSp = sp => SLUG[sp] || sp.replace(/_/g, '-');
const slugSt = st => NAMES[st].toLowerCase().replace(/ /g, '-');
const r1 = v => v == null ? null : Math.round(v * 1000) / 10;

const outDir = path.join(REPO, 'data/pages'), csvDir = path.join(outDir, 'csv');
fs.mkdirSync(csvDir, { recursive: true });
const written = new Set();
function put(file, txt) { written.add(file); if (!fs.existsSync(file) || fs.readFileSync(file, 'utf8') !== txt) { fs.writeFileSync(file, txt); console.log('wrote', path.relative(REPO, file), (txt.length / 1024).toFixed(0) + ' KB'); } }
function csvCell(v) { if (v == null) return ''; v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }

const skip = new Set(['rules.json', 'lotteries.json']);
const index = { built: null, states: {} };
for (const fn of fs.readdirSync(path.join(REPO, 'data')).sort()) {
  if (!/^[a-z]{2}\.json$/.test(fn) || skip.has(fn)) continue;
  const st = fn.slice(0, 2); if (!NAMES[st]) continue;
  const data = JSON.parse(fs.readFileSync(path.join(REPO, 'data', fn), 'utf8'));
  let harv = null; const hp = path.join(REPO, 'data/harvest', fn);
  if (fs.existsSync(hp)) harv = JSON.parse(fs.readFileSync(hp, 'utf8'));
  const pointsSys = !/^random$/.test(data.system || '');
  const out = { st, name: NAMES[st], slug: slugSt(st), year: data.year, draw: data.draw || '', system: data.system || '', points: pointsSys ? 1 : 0, sources: (data.sources || []).map(s => ({ label: s.label, url: s.url })), species: {} };
  for (const h of data.hunts || []) {
    const row = { id: h.id, n: h.name || '', w: A.weaponOf(h.name) };
    let any = false;
    for (const res of ['res', 'nr']) {
      A.S.res = res;
      const ks = A.poolsFor(h, data); if (!ks.length) continue;
      const k = ks[0], rows = A.rowsFor(h, k, data) || [];
      const apps = rows.reduce((s, r) => s + (r[1] || 0), 0);
      if (!apps) continue;
      const maxRow = rows.reduce((m, r) => r[0] != null && r[0] > m ? r[0] : m, 0);
      const top = Math.min(MAXP, maxRow + 1);
      const all = []; for (let p = 0; p <= top; p++) all.push(r1(A.oddsAt(h, k, data, p)));
      if (all.every(v => v == null)) continue;
      let z = 0; while (z < all.length - 1 && (all[z] === 0 || all[z] == null) && (all[z + 1] === 0 || all[z + 1] == null)) z++;
      let e = all.length; while (e - 1 > z && all[e - 1] === all[e - 2]) e--; // trailing repeats: the last value holds for more points
      const q = h.q || {}; const t = q[res] != null ? q[res] : q.all;
      row[res] = { t: t == null ? null : t, a: apps, f: A.fullAt(rows), l: A.lowestDrew(rows), z, o: all.slice(z, e) };
      any = true;
    }
    if (!any && h.odds) { // odds published by the state, no applicant rows
      const o = h.odds;
      row.pub = o.pts ? { pts: o.pts.map(v => r1(v)) } : { res: r1(o.res), nr: r1(o.nr), res_txt: o.res_txt || null, nr_txt: o.nr_txt || null };
      if (h.apps) row.apps = h.apps; if (h.q && h.q.all != null) row.t = h.q.all;
      any = true;
    }
    if (!any) continue;
    if (h.note) row.note = String(h.note).slice(0, 300);
    const x = harv && harv.hunts && harv.hunts[h.id];
    if (x && x.s != null) { row.s = x.s; row.h = x.h; }
    const sp = h.sp; (out.species[sp] = out.species[sp] || { label: A.SPN[sp] || sp, slug: slugSp(sp), hunts: [] }).hunts.push(row);
  }
  if (!Object.keys(out.species).length) continue;
  put(path.join(outDir, st + '.json'), JSON.stringify(out));
  index.states[st] = { name: out.name, slug: out.slug, year: out.year, species: {} };
  for (const [sp, s] of Object.entries(out.species)) {
    index.states[st].species[sp] = { label: s.label, slug: s.slug, hunts: s.hunts.length };
    const cols = ['state', 'species', 'hunt_code', 'hunt', 'weapon', 'resident_tags', 'resident_applicants', 'resident_points_everyone_drew', 'resident_lowest_points_drew',
      ...CSV_LEVELS.map(p => 'resident_odds_pct_' + p + '_pts'), 'nonresident_tags', 'nonresident_applicants', 'nonresident_points_everyone_drew', 'nonresident_lowest_points_drew',
      ...CSV_LEVELS.map(p => 'nonresident_odds_pct_' + p + '_pts'), 'published_odds', 'hunter_success_pct', 'hunters', 'draw_year'];
    const lines = [cols.join(',')];
    const at = (g, p) => { if (!g) return null; if (p < g.z) return 0; const i = p - g.z; return g.o[Math.min(i, g.o.length - 1)]; };
    for (const h of s.hunts) {
      const g = k => h[k] || {};
      const pub = h.pub ? (h.pub.pts ? 'by level: ' + h.pub.pts.join('/') : [h.pub.res_txt || (h.pub.res != null ? h.pub.res + '%' : ''), h.pub.nr_txt || (h.pub.nr != null ? h.pub.nr + '%' : '')].filter(Boolean).join(' / ')) : '';
      lines.push([out.name, s.label, h.id, h.n, h.w, g('res').t, g('res').a, g('res').f, g('res').l, ...CSV_LEVELS.map(p => at(h.res, p)),
        g('nr').t, g('nr').a, g('nr').f, g('nr').l, ...CSV_LEVELS.map(p => at(h.nr, p)), pub, h.s, h.h, out.year].map(csvCell).join(','));
    }
    put(path.join(csvDir, out.slug + '-' + s.slug + '.csv'), lines.join('\n') + '\n');
  }
}
// remove stale files
for (const dir of [outDir, csvDir]) for (const f of fs.readdirSync(dir)) { const p = path.join(dir, f); if (fs.statSync(p).isFile() && f !== 'index.json' && !written.has(p)) { fs.unlinkSync(p); console.log('removed', f); } }
const itxt = JSON.stringify(index.states);
const ifile = path.join(outDir, 'index.json');
if (!fs.existsSync(ifile) || JSON.stringify(JSON.parse(fs.readFileSync(ifile, 'utf8')).states) !== itxt) {
  index.built = new Date().toISOString().slice(0, 10);
  fs.writeFileSync(ifile, JSON.stringify(index)); console.log('wrote data/pages/index.json');
}
