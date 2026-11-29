"""Build data/tx.json + data/harvest/tx.json from TPWD Drawn Hunts category pages
(scripts/draw/src/tx_drawn_2026.tsv: category, area, 2026-27 dates, permits, last-year applicants, last-year success %)."""
import json, re
CAT = {'GDE': ('deer', 'gun deer either sex'), 'GDA': ('deer', 'gun deer antlerless/spike'), 'GDM': ('deer', 'gun deer management'),
       'MDG': ('deer', 'mule deer gun'), 'ADE': ('deer', 'archery deer'), 'AMD': ('deer', 'archery mule deer'),
       'YDA': ('deer', 'youth gun deer antlerless/spike'), 'YDE': ('deer', 'youth gun deer either sex'), 'YDM': ('deer', 'youth gun deer management'),
       'NGE': ('deer', 'refuge gun deer either sex'), 'NGA': ('deer', 'refuge gun deer antlerless/spike'), 'NAD': ('deer', 'refuge archery deer'),
       'NYD': ('deer', 'refuge youth deer'), 'NMD': ('deer', 'refuge muzzleloader deer'),
       'PLE': ('deer', 'private lands deer either sex'), 'PLA': ('deer', 'private lands deer antlerless/spike'),
       'GAE': ('antelope', 'pronghorn'), 'PLP': ('antelope', 'private lands pronghorn')}
URL = 'https://tpwd.texas.gov/huntwild/hunt/public/public_hunt_drawing/hunt-category-details.phtml?OCat='
hunts, H, seen = [], {}, set()
for i, line in enumerate(open('scripts/draw/src/tx_drawn_2026.tsv')):
    if i == 0: continue
    cat, area, dates, permits, apps, succ = (line.rstrip('\n').split('\t') + [''] * 6)[:6]
    if not apps.strip(): continue
    sp, label = CAT[cat]
    groups = 'groups' in permits; p = int(re.sub(r'\D', '', permits)); a = int(apps)
    base = cat + '-' + ''.join(w[0] for w in area.replace('/', ' ').replace('-', ' ').split() if w[0].isalnum()).upper()
    hid = base; n = 2
    while hid in seen: hid = f'{base}{n}'; n += 1
    seen.add(hid)
    note = f'Last year: {a:,} applicants. 2026-27: {p} {"groups" if groups else "permits"}' + (f', roughly 1 in {a/p:.0f}.' if a > p else '; fewer applicants than permits last year.')
    if groups: note += ' Groups apply together, so the odds per person are a rough guide.'
    hunts.append({'id': hid, 'sp': sp, 'name': f'{area}, {label} ({dates}, 2026-27)', 'q': {'res': None, 'nr': None, 'all': p},
                  'res': None, 'nr': None, 'all': [[None, a, min(p, a)]], 'note': note, 'url': URL + cat})
    if succ.strip(): H[hid] = {'s': float(succ), 'h': None, 'k': None, 'lbl': 'last year, per TPWD'}
d = {'state': 'TX', 'year': 2026, 'draw': 'Texas Drawn Hunts on WMAs, state parks, refuges and leased ranches, 2026-27', 'system': 'random', 'split': False,
     'choice_basis': "Permits are the 2026-27 count; applicants are TPWD's 'last year' figure for each area. Residents and nonresidents draw together. Areas without a published applicant count are left out.",
     'sources': [{'label': 'TPWD Drawn Hunts categories', 'url': 'https://tpwd.texas.gov/huntwild/hunt/public/public_hunt_drawing/hunt-categories.phtml'}] +
                [{'label': f'TPWD Drawn Hunts: {CAT[c][1]} ({c})', 'url': URL + c} for c in CAT],
     'notes': ['Most Texas deer and pronghorn hunting needs no draw (deer tags come with the license; pronghorn permits go to landowners). Drawn Hunts are public-access hunts picked at random.',
               'Desert bighorn: one guided package (category BXX), permits set after November surveys; applicant counts not published.'],
     'hunts': hunts}
json.dump(d, open('data/tx.json', 'w'), indent=1)
json.dump({'state': 'TX', 'year': 2025, 'survey': "TPWD Drawn Hunts 'last year' success rate by area", 'sources': [{'label': 'TPWD Drawn Hunts categories', 'url': 'https://tpwd.texas.gov/huntwild/hunt/public/public_hunt_drawing/hunt-categories.phtml'}],
           'checked': '2026-11-29', 'hunts': H}, open('data/harvest/tx.json', 'w'), indent=0)
from collections import Counter
print(len(hunts), Counter(h['sp'] for h in hunts), len(H), 'with success')
