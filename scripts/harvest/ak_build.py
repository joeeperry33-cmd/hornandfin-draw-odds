"""Alaska drawing/registration hunt success from ADF&G Harvest Lookup downloads.

Download per species at https://secure.wildlife.alaska.gov/DWC/HarvestInformation/HarvestLookup/
(Regulatory Year, species, Download Data) and run:  python3 scripts/harvest/ak_build.py <csv...>
Success = hunters who hunted and killed / hunters who hunted (hunt reports with hunted=Y).
"""
import csv, json, os, sys, collections
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
acc = collections.defaultdict(lambda: [0, 0, 0])  # reports, hunted, killed
year = None
for p in sys.argv[1:]:
    for r in csv.DictReader(open(p, newline='', encoding='utf-8-sig')):
        year = year or int(r['year'])
        a = acc[r['hunt'].strip()]
        a[0] += 1
        if r['hunted'] == 'Y':
            a[1] += 1
            if r['killed'] == 'Y':
                a[2] += 1
draw_ids = {h['id'] for h in json.load(open(os.path.join(REPO, 'data', 'ak.json')))['hunts']}
hunts = {}
for hid, (n, h, k) in sorted(acc.items()):
    if h <= 0:
        continue
    e = {'s': round(100 * k / h, 1), 'h': h, 'k': k}
    if h < 10:
        e['few'] = 1
    hunts[hid] = e
out = {
    'state': 'AK', 'year': year,
    'survey': f'{year} regulatory year hunt reports (Alaska Department of Fish and Game)',
    'sources': [{'label': 'ADF&G harvest lookup and data download', 'url': 'https://secure.wildlife.alaska.gov/DWC/HarvestInformation/HarvestLookup/'}],
    'hunts': hunts,
    'about': 's = percent of hunters who hunted and took an animal, h = hunters who hunted, k = animals taken. From hunt reports, not expanded.',
    'checked': '2026-11-28',
}
json.dump(out, open(os.path.join(REPO, 'data', 'harvest', 'ak.json'), 'w'), indent=0)
m = [x for x in draw_ids if x in hunts]
print(len(hunts), 'hunts;', len(m), 'of', len(draw_ids), 'draw hunts matched; missing e.g.', sorted(draw_ids - set(hunts))[:15])
