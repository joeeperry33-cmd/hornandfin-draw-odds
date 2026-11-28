"""South Dakota: parse SD GFP harvest projection PDFs ($HF_WORK/raw/sd_*.txt, pdftotext -layout)
into $HF_WORK/sd_harvest_raw.json keyed by draw-file id.
Each PDF has one or more tables titled "<year> <Season> Harvest Projections"; rows start with a
unit/type code like 01A-01 or H2A-21. Hunters = the count just before the response-rate %, success =
the last % before the harvest numbers, harvest = the number before the +/- confidence interval."""
import re, os, json, glob

def num(t):
    t = t.replace(',', '')
    return int(t) if t.isdigit() else None

def parse(txt):
    sec, out = None, {}
    for line in txt.splitlines():
        m = re.match(r'^\s*(20\d\d)\s+(.+?)\s+Harvest Projections', line)
        if m: sec = m.group(2).strip(); continue
        m = re.search(r'(?:^|\s)([A-Z0-9]{2,4}-[A-Z0-9]{2,3})\s+((?:Resident\s+|Nonresident\s+)?(?:Unltd|Unlimited|[\d,]+)\s.*)$', line)
        if not m or not sec: continue
        tok = m.group(2).split()
        pi = [i for i, t in enumerate(tok) if re.fullmatch(r'[\d.]+%', t)]
        if len(pi) < 2: continue
        last = pi[0]
        while last + 1 < len(tok) and re.fullmatch(r'[\d.]+%', tok[last + 1]): last += 1
        s = float(tok[last][:-1])
        ci = [i for i, t in enumerate(tok) if t.startswith('+/-')]
        if ci: k = num(tok[ci[0] - 1])
        else:  # no confidence interval column: total harvest is the last whole number before the score columns
            ints = []
            for t in tok[last + 1:]:
                if num(t) is None: break
                ints.append(num(t))
            k = ints[-1] if ints else None
        if k is None: continue
        # hunters: the count before the response rate, or resident + nonresident sold when there is no total column
        c1 = num(tok[pi[0] - 1]); c2 = num(tok[pi[0] - 4]) if pi[0] >= 4 else None
        cands = [c for c in (c1, (c1 or 0) + c2 if c2 is not None and c1 is not None else None) if c]
        if not cands: continue
        h = min(cands, key=lambda c: abs(c - k * 100 / s)) if s > 0 else cands[0]
        if h < k: continue
        out[(sec, m.group(1).replace('-', ''))] = {'s': s, 'h': h, 'k': k}
    return out

# draw-file name prefix + species -> words that must appear in the report table title
SEC = [
    (r'^West River Special Buck', None, 'West River Special Buck'),
    (r'^East River Special Buck', None, 'East River Special Buck'),
    (r'^West River', None, 'West River Deer'),
    (r'^East River', None, 'East River Deer'),
    (r'^Black Hills Archery', 'elk', 'Archery Elk'),
    (r'^Black Hills', 'elk', 'Black Hills Firearm Elk'),
    (r'^Black Hills', 'deer', 'Black Hills Deer'),
    (r'^Prairie', 'elk', 'Prairie Firearm Elk'),
    (r'^Prairie', 'antelope', 'Firearm Antelope'),
    (r'^Custer Early Archery', 'elk', 'Custer State Park Archery Elk'),
    (r'^Custer (State Park|Antlerless)', 'elk', 'Custer State Park Firearm Elk'),
    (r'^Custer State Park', 'deer', 'Custer State Park Deer'),
    (r'^Custer State Park', 'antelope', 'CSP Antelope'),
    (r'^Nonresident Archery', None, 'Nonresident Archery Deer'),
    (r'^Muzzleloader', None, 'Muzzleloader Deer'),
    (r'^Special', 'antelope', 'Special Antelope'),
    (r'^Refuge', None, 'Refuge Deer'),
]

if __name__ == '__main__':
    work = os.environ['HF_WORK']; R = {}
    for p in glob.glob(os.path.join(work, 'raw', 'sd_*.txt')): R.update(parse(open(p).read()))
    draw = json.load(open(os.path.join(os.environ['HF_REPO'], 'data', 'sd.json')))
    H = {}
    for h in draw['hunts']:
        code = h['id'].split()[0].replace('-', '')
        want = next((w for rx, sp, w in SEC if re.search(rx, h['name']) and sp in (None, h['sp'])), None)
        if not want: continue
        hits = [v for (sec, c), v in R.items() if c == code and want.lower() in sec.lower()]
        if want == 'Refuge Deer':   # several refuges share codes; pick the one named in the hunt
            hits = [v for (sec, c), v in R.items() if c == code and sec.split()[0].lower() in h['name'].lower()] or hits
        if len(hits) == 1: H[h['id']] = hits[0]
    json.dump(H, open(os.path.join(work, 'sd_harvest_raw.json'), 'w'))
    print(len(H), 'of', len(draw['hunts']), 'hunts matched,', len(R), 'report rows')
