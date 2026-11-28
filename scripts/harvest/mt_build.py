"""Montana hunter success by hunting district from FWP Harvest Estimates (myfwp.mt.gov/fwpPub/harvestReports).

Input: one text file per species with "district:hunters:harvest,..." (the district SUM rows, both residencies),
read from the Harvest Estimates report (Species, year, District ALL, View Report).
Deer is left out: the report gives no hunter counts for deer districts.
Usage: python3 scripts/harvest/mt_build.py <year> <dir with elk.txt antelope.txt moose.txt sheep.txt goat.txt>
"""
import json, os, sys, collections
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
year, d = int(sys.argv[1]), sys.argv[2]
est = {}
for sp in ['elk', 'antelope', 'moose', 'sheep', 'goat']:
    p = os.path.join(d, sp + '.txt')
    if not os.path.exists(p):
        continue
    for t in open(p).read().strip().split(','):
        dist, h, k = t.split(':')
        est[(sp, dist)] = (int(h), int(k))
draw = json.load(open(os.path.join(REPO, 'data', 'mt.json')))['hunts']
per = collections.Counter((h['sp'], h['id'].split('-')[0]) for h in draw)
hunts, miss = {}, []
for h in draw:
    dist = h['id'].split('-')[0]
    e = est.get((h['sp'], dist)) or est.get((h['sp'], dist.lstrip('0')))
    if not e:
        if h['sp'] in ('elk', 'antelope', 'moose', 'sheep', 'goat'):
            miss.append(h['sp'] + ' ' + h['id'])
        continue
    hn, k = e
    if hn <= 0:
        continue
    x = {'s': round(100 * k / hn, 1), 'h': hn, 'k': k}
    if h['sp'] in ('elk', 'antelope') or per[(h['sp'], dist)] > 1:
        x['unit'] = 1
    if hn < 10:
        x['few'] = 1
    hunts[h['sp'] + ':' + h['id']] = x
out = {
    'state': 'MT', 'year': year,
    'survey': f'{year} harvest estimates by hunting district (Montana Fish, Wildlife and Parks)',
    'sources': [{'label': 'FWP harvest estimates', 'url': 'https://myfwp.mt.gov/fwpPub/harvestReports'}],
    'hunts': hunts,
    'about': 's = percent success, h = hunters, k = animals harvested, for the whole hunting district (all licenses and permits combined for elk and antelope). Deer not included: FWP does not publish deer hunter numbers by district.',
    'checked': '2026-11-28',
}
json.dump(out, open(os.path.join(REPO, 'data', 'harvest', 'mt.json'), 'w'), indent=0)
print(len(hunts), 'MT hunts with success; missing', len(miss), miss[:20])
