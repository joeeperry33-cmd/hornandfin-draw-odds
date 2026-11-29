"""Build data/wa.json from eRegulations WA special-permit tables (TSV dump: page, table, heading, cells...).
Each hunt row: hunt choice number, name, ..., Permits, 'APPS/AVG' (prior-year applications / average winner points)."""
import json, re, sys
SP = {'deer': 'deer', 'elk': 'elk', 'moose': 'moose', 'goat': 'goat', 'sheep': 'sheep'}
rows = [l.rstrip('\n').split('\t') for l in open(sys.argv[1], encoding='utf-8')]
hunts, years, seen = [], set(), set()
hdr = {}; cat = {}
for r in rows:
    page, ti, cells = r[0], r[1], [c for c in r[3:]]
    sp = next(v for k, v in SP.items() if k in page)
    key = (page, ti)
    if any(re.search(r'Apps', c, re.I) for c in cells):
        ai = next(i for i, c in enumerate(cells) if re.search(r'Apps', c, re.I))
        pi = next(i for i, c in enumerate(cells) if c.lower().startswith('permits'))
        y = re.search(r'(20\d\d)', cells[ai]); hdr[key] = (cells, ai, pi, y.group(1) if y else None)
        continue
    nonempty = [c for c in cells if c]
    if len(nonempty) == 1 and not re.match(r'^\d{4}$', nonempty[0]) and len(nonempty[0]) < 60 and not re.search(r'owe|report|Use numbers', nonempty[0], re.I):
        cat[key] = nonempty[0]; continue
    if key not in hdr or not cells or not re.match(r'^\d{4}$', cells[0]):
        continue
    H, ai, pi, y = hdr[key]
    if len(cells) <= max(ai, pi):
        continue
    m = re.match(r'^\s*([\d,]+)\s*/\s*([\d.]+)', cells[ai]); p = re.match(r'^\s*(\d+)', cells[pi])
    if not p:
        continue
    hid = cells[0]
    if (sp, hid) in seen:
        continue
    seen.add((sp, hid))
    permits = int(p.group(1)); apps = int(m.group(1).replace(',', '')) if m else None; avg = float(m.group(2)) if m else None
    if y: years.add(y)
    extra = [cells[i] for i in range(2, len(cells)) if i not in (ai, pi) and cells[i] and H[i].lower() not in ('hunt notes', 'hunt note', 'unit/area', 'gmu or boundary')]
    name = f"{cells[1]}" + (f" ({', '.join(extra)})" if extra else '')
    c = cat.get(key, '').replace(' Hunts', '').replace(' Special Permit', '').strip(': ')
    h = {'id': hid, 'sp': sp, 'name': (c + ': ' if c else '') + name, 'q': {'res': None, 'nr': None, 'all': permits},
         'res': None, 'nr': None, 'all': [[None, apps, permits]] if apps else None}
    if avg is not None:
        h['note'] = f"{y or 'last year'}: {apps:,} applications, winners averaged {avg:g} points"
    hunts.append(h)
out = {'state': 'WA', 'year': 2026, 'draw': '2026 Washington special permit drawing (permits); applications and average winner points from the prior drawing',
       'system': 'squared bonus points (weighted random)',
       'choice_basis': 'Applications are all hunt choices (1st-4th) from the prior drawing; permits are the 2026 quota. Odds are rough: permits divided by last year\'s applications.',
       'split': False,
       'sources': [{'label': 'Washington big game special permit tables, 2026-27 regulations (WDFW via eRegulations)', 'url': 'https://www.eregulations.com/washington/hunting/deer-special-permits/'}],
       'notes': ['Washington draws residents and nonresidents together. Points are squared: each point adds more weight.', 'Applicant years shown in each hunt note (' + ', '.join(sorted(years)) + ').'],
       'hunts': hunts}
json.dump(out, open('data/wa.json', 'w'), indent=0)
from collections import Counter
print(len(hunts), Counter(h['sp'] for h in hunts), sorted(years), sum(1 for h in hunts if not h['all']))
