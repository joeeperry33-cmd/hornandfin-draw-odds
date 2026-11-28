#!/usr/bin/env python3
"""Michigan bear + elk hunter success from the DNR harvest survey reports.

michigan.gov blocks automated downloads, so the PDFs are downloaded by hand from
https://www.michigan.gov/dnr/managing-resources/wildlife/wildlife-publications
Run: python3 scripts/harvest/mi_build.py <bear_report.pdf> <elk_report.pdf>
Bear: Table 3 by bear management unit (all hunt periods combined). Elk: Table 2 by hunt number.
"""
import re, sys, json, subprocess, os, datetime
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
txt = lambda p: subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True).stdout
num = lambda s: int(s.replace(',', ''))
draw = json.load(open(f'{REPO}/data/mi.json'))['hunts']
bear, elk = txt(sys.argv[1]), txt(sys.argv[2])
by = int(re.search(r'during the (\d{4})\s+Michigan bear', bear.replace('\n', ' ')).group(1))
ey = int(re.search(r'during the (\d{4}) Michigan elk', elk).group(1))
i = bear.index('Table 3. Estimated number of hunters'); bmu = {}
for l in bear[i:i + 6000].splitlines():
    m = re.match(r'^\s{2,}([A-Z][A-Za-z. ]+?)\s{2,}([\d,]+)\s+[\d,]+\s+([\d,]+)\s+[\d,]+\s+(\d+)\s', l)
    if m: bmu[m.group(1).replace('Drummond Is.', 'Drummond Island')] = (num(m.group(2)), num(m.group(3)), float(m.group(4)))
out = {}
for h in draw:
    if h['sp'] != 'bear': continue
    name = re.match(r'^(.+?)(?: \d\w\w Period)? BMU', h['name']).group(1)
    if name in bmu:
        hh, k, s = bmu[name]; out[h['id']] = {'s': s, 'h': hh, 'k': k, 'y': by, 'unit': 1}
i = elk.index('Table 2. Estimated number of hunters'); hunts = {}
for l in elk[i:i + 4000].splitlines():
    m = re.match(r'^\s+(\d{4}) – [A-Z, ]+?\s+([\d,]+)\s+\d+\s+([\d,]+)\s+\d+\s+(\d+)%', l)
    if m: hunts[m.group(1)] = (num(m.group(2)), num(m.group(3)))
for hid, codes in (('ANY-ELK', ('1101', '1201', '1202')), ('ANTLERLESS', ('2101', '2201', '2202'))):
    hh = sum(hunts[c][0] for c in codes if c in hunts); k = sum(hunts[c][1] for c in codes if c in hunts)
    if hh: out[hid] = {'s': round(100 * k / hh, 1), 'h': hh, 'k': k, 'y': ey}
assert len(out) >= 20, out
url = 'https://www.michigan.gov/dnr/managing-resources/wildlife/wildlife-publications'
json.dump({'state': 'MI', 'year': max(by, ey), 'survey': f'Michigan DNR {by} bear harvest survey (by bear management unit, all periods) and {ey} elk harvest survey (by hunt)',
           'sources': [{'label': f'Michigan DNR {by} bear and {ey} elk harvest survey reports', 'url': url}], 'hunts': out,
           'checked': datetime.date.today().isoformat()}, open(f'{REPO}/data/harvest/mi.json', 'w'), separators=(',', ':'))
print(f'MI: {len(out)}/{len(draw)} hunts (bear {by}, elk {ey})', out.get('ANY-ELK'), out.get('ANTLERLESS'), out.get('0019'))
