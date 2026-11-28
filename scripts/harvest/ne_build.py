#!/usr/bin/env python3
"""Nebraska hunter success from the yearly Big Game Recommendation Book.

outdoornebraska.gov blocks cloud downloads, so JP downloads the book each spring
(https://outdoornebraska.gov/conservation/wildlife-management/wildlife-surveys/)
and uploads it. Run:  python3 scripts/harvest/ne_build.py <book.txt or .pdf> <book year>
The book for year N reports season N-1 results.
Writes data/harvest/ne.json (draw hunts) and data/resident/ne.json (general deer seasons).
"""
import re, sys, json, subprocess, datetime, os

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
src, book = sys.argv[1], int(sys.argv[2])
yr = book - 1
if src.endswith('.pdf'):
    txt = subprocess.run(['pdftotext', '-layout', src, '-'], capture_output=True, text=True).stdout
else:
    txt = open(src, encoding='utf-8', errors='replace').read()
txt = txt.replace('\r', '')
L = [re.sub(r'\s+', ' ', l).strip() for l in txt.split('\n')]
draw = {h['id']: h for h in json.load(open(f'{REPO}/data/ne.json'))['hunts']}
out, res = {}, []
num = lambda s: int(s.replace(',', ''))

# --- Elk: summary table "RECOMMENDED ELK SEASONS AND HARVEST"
i = next(n for n, l in enumerate(L) if l.startswith('RECOMMENDED ELK SEASONS'))
mode = None
for l in L[i:i + 80]:
    if l.startswith('Bull Permits'): mode = 'Bull'; continue
    if l.startswith('Antlerless Permits'): mode = 'Antlerless'; continue
    if l.startswith('Other'): break
    m = re.match(r'^Unit (\d+) (.+)$', l)
    if not (m and mode): continue
    t = m.group(2).split()
    pct = next((k for k, v in enumerate(t) if v.endswith('%')), None)
    if pct is None or pct < 3: continue
    s = float(t[pct][:-1]); bull, ao = num(t[pct - 2]), num(t[pct - 1]); sold = num(t[pct - 3])
    u = m.group(1)
    ids = [f'Unit {u} Bull'] if mode == 'Bull' else [x for x in (f'Unit {u} Antlerless', f'Unit {u} Early Antlerless', f'Unit {u} Late Antlerless') if x in draw]
    for hid in ids:
        out[hid] = {'s': s, 'h': sold, 'k': bull + ao, 'unit': 1}

# --- Antelope: per-unit pages, "Gen Oct Firearm" / "Gen <X> MZ" rows (general permits only)
unit = None
for l in L:
    m = re.match(r'^([A-Z][A-Z ]+?) MANAGEMENT UNIT$', l)
    if m: unit = m.group(1).title().replace('East Sandhills', 'Eastern Sandhills'); continue
    m = re.match(r'^Gen Oct Firearm (\d+) (\d+) (\d+) (\d+) (\d+)%', l)
    if m and unit and f'Firearm-{unit}' in draw and f'Firearm-{unit}' not in out:
        out[f'Firearm-{unit}'] = {'s': float(m.group(5)), 'h': int(m.group(1)), 'k': int(m.group(4))}
    m = re.match(r'^Gen (NS|Prairie) MZ (\d+) (\d+) (\d+) (\d+) (\d+)%', l)
    if m:
        hid = 'North Sioux Muzzleloader' if m.group(1) == 'NS' else 'Prairie Muzzleloader'
        out.setdefault(hid, {'s': float(m.group(6)), 'h': int(m.group(2)), 'k': int(m.group(5))})
# statewide pronghorn archery (all archery permits, res + nonres)
for n, l in enumerate(L):
    m = re.match(r'^(\d+) Total ES (\d+) (\d+) (\d+)%', l)
    if m and any('Archery' in x for x in L[max(0, n - 6):n]):
        out['NR-Statewide Archery Antelope'] = {'s': float(m.group(4)), 'h': int(m.group(1)), 'k': int(m.group(2)) + int(m.group(3)), 'unit': 1}
        break

# --- Deer: "<yr> DEER SEASON HARVEST" tables
deer = {}
rx = re.compile(r'^(.+?) (UNL|[\d,]+) ([\d,]+) (1[A-Za-z0-9, ]+?) ([\d,]+) ([\d,]+) ([\d,]+) ([\d,]+) ([\d,]+) (\d+)(?: \d+)?$')
for n, l in enumerate(L):
    if l != f'{yr} DEER SEASON HARVEST': continue
    for r in L[n + 1:n + 50]:
        m = rx.match(r)
        if m: deer.setdefault(m.group(1), (num(m.group(3)), num(m.group(5)), float(m.group(10))))
for hid, h in draw.items():
    if h.get('sp') != 'deer' or 'Statewide' in hid: continue
    name = hid.rsplit(' - ', 1)[0]
    if name in deer:
        sold, k, s = deer[name]; out[hid] = {'s': s, 'h': sold, 'k': k, 'unit': 1}
for hid, key in (('Statewide Archery - NR', 'Archery'), ('Statewide Muzzleloader - NR', 'Muzzleloader')):
    if key in deer:
        sold, k, s = deer[key]; out[hid] = {'s': s, 'h': sold, 'k': k, 'unit': 1}

# general-season (resident) deer rows
LAB = [('Nov Firearm', 'November firearm, all unit buck permits'), ('Archery', 'Archery (statewide)'),
       ('Muzzleloader', 'Muzzleloader (statewide)'), ('Statewide Youth', 'Youth any-deer (statewide)'),
       ('Statewide WT Youth', 'Youth whitetail (statewide)'), ('WT Statewide Buck', 'Whitetail statewide buck'),
       ('Landowner Deer', 'Landowner permit'), ('Special LO', 'Special landowner permit')]
tot = next((l for l in L if l.startswith('Total/Average 35') or re.match(r'^Total/Average [\d,]+ [\d,]+ [\d,]+', l)), None)
for key, lab in LAB:
    if key == 'Nov Firearm':
        m = tot and re.match(r'^Total/Average ([\d,]+) ([\d,]+) ([\d,]+) .* (\d+) \d+$', tot)
        if m: res.append({'sp': 'deer', 'label': lab, 's': float(m.group(4)), 'h': num(m.group(2)), 'k': num(m.group(3))})
    elif key in deer:
        sold, k, s = deer[key]; res.append({'sp': 'deer', 'label': lab, 's': s, 'h': sold, 'k': k})

bad = [k for k, v in out.items() if not (0 <= v['s'] <= 100 and v['h'] >= v['k'] >= 0)]
for k in bad: out.pop(k)
assert len(out) >= 50, f'only {len(out)} hunts matched'
url = 'https://outdoornebraska.gov/conservation/wildlife-management/wildlife-surveys/'
today = datetime.date.today().isoformat()
json.dump({'state': 'NE', 'year': yr, 'survey': f'{book} Nebraska Big Game Recommendation Book ({yr} season results), Nebraska Game and Parks',
           'sources': [{'label': f'Nebraska Game and Parks {book} Big Game Recommendation Book', 'url': url}],
           'hunts': out, 'checked': today}, open(f'{REPO}/data/harvest/ne.json', 'w'), separators=(',', ':'))
r = json.load(open(f'{REPO}/data/resident/ne.json'))
r.update({'year': yr, 'survey': f'{book} Nebraska Big Game Recommendation Book ({yr} season results)',
          'note': 'Success is the share of permits that took a deer on the first tag. November firearm combines all unit buck permits.',
          'sources': [{'label': f'Nebraska Game and Parks {book} Big Game Recommendation Book', 'url': url}],
          'rows': res, 'checked': today})
r.pop('manual', None)
json.dump(r, open(f'{REPO}/data/resident/ne.json', 'w'), separators=(',', ':'))
print(f'NE {yr}: {len(out)}/{len(draw)} draw hunts, {len(res)} general rows; dropped {bad}')
print('unmatched:', [h for h in draw if h not in out])
