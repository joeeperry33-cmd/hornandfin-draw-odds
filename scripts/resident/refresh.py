"""Refresh general-season (mostly resident, over-the-counter) hunter success in data/resident/<st>.json.

These are hunts the draw odds tool doesn't cover. Each state lists its report in
data/resident/sources.json (agencies rename their report files every year, so the new
link goes there; the parser then checks the year inside the report).
Run from the repo root:  python3 scripts/resident/refresh.py [ia ...]
Output rows: {sp, label, s (percent success), h (licenses or hunters), k (harvest)}.
"""
import os, re, sys, json, subprocess, urllib.request, urllib.parse, datetime, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
UA = {'User-Agent': 'Mozilla/5.0 (compatible; HornAndFinDataBot/1.0)'}

def pdf_text(url):
    req = urllib.request.Request(url, headers=UA)
    b = urllib.request.urlopen(req, timeout=120).read()
    if not b.startswith(b'%PDF'): raise RuntimeError('not a PDF: ' + url)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'r.pdf'); open(p, 'wb').write(b)
        return subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True, check=True).stdout

def num(t): return int(t.replace(',', ''))

def ia(cfg):
    """Iowa DNR White-tailed Deer Program Report, Table 1.1 (licenses, hunters, harvest, success by season)."""
    t = pdf_text(cfg['url'])
    m = re.search(r'(\d{4})-(\d{4}) HUNTING SEASON RESULTS', t)
    if not m: raise RuntimeError('IA: season year not found')
    year = int(m.group(1))
    i = t.index('Table 1.1. A summary'); body = t[i:i + 12000]
    rows, season = [], None
    names = {'Youth': 'Youth season', 'Disabled': 'Disabled hunter season', 'Early Muzz.': 'Early muzzleloader',
             'Gun 1': 'First shotgun season', 'Gun 2': 'Second shotgun season', 'Late Muzz.': 'Late muzzleloader',
             'Archery': 'Archery', 'Nonresidents': 'Nonresident (all seasons)'}
    for line in body.splitlines():
        mm = re.match(r'^\s*(Disabled Veteran|Youth|Disabled|Early Muzz\.|Gun 1|Gun 2|Late Muzz\.|Special LOT|Archery|Nonresidents|Senior Crossbow|Special Hunts|Depredation|January Antlerless)(?=\s|$)', line)
        if mm: season = mm.group(1)
        r = re.search(r'\b(General|Zone)\s+(Either-sex|General)\s+([\d,]+)\s+([\d,]+)\s+(?:[\d,]+\s+){4}([\d,]+)\s+(\d+)%', line)
        if r and season in names:
            rows.append({'sp': 'deer', 'label': names[season] + ' (any-deer license)', 's': float(r.group(6)),
                         'h': num(r.group(3)), 'k': num(r.group(5))})
    note = 'Success is the share of licenses that reported a harvested deer. Statewide; Iowa does not report success by zone.'
    return year, f'{year}-{year + 1} Iowa White-tailed Deer Program Report (Iowa DNR), Table 1.1', note, rows

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read().decode('utf-8', 'replace')

def id_(cfg):
    """IDFG Hunt Planner general-season harvest statistics (HTML), by unit and take method."""
    base = 'https://idfg.idaho.gov/ifwis/huntplanner/stats/?season=general&game={g}&yr={y}'
    this = datetime.date.today().year
    year = next(y for y in (this, this - 1, this - 2) if get(base.format(g='elk', y=y)).count('<tr') > 50)
    rows = []
    for g, sp in (('elk', 'elk'), ('deer', 'deer')):
        t = get(base.format(g=g, y=year))
        tot, units = {}, []
        for r in re.findall(r'<tr.*?</tr>', t, re.S):
            c = [re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<td.*?</td>', r, re.S)]
            if len(c) < 6 or not c[2].replace(',', '').isdigit() or not c[3].replace(',', '').isdigit(): continue
            meth, unit, k, h = c[0], c[1], num(c[2]), num(c[3])
            if meth == 'All Weapons Combined':
                if h >= 150: units.append((round(100 * k / h, 1), unit, h, k))
                continue
            a = tot.setdefault(meth, [0, 0]); a[0] += h; a[1] += k
        for meth in sorted(tot, key=lambda m: -tot[m][0]):
            h, k = tot[meth]
            if h >= 100: rows.append({'sp': sp, 'label': f'{meth}, statewide', 's': round(100 * k / h, 1), 'h': h, 'k': k})
        for s, unit, h, k in sorted(units, reverse=True)[:12]:
            rows.append({'sp': sp, 'label': f'Unit {unit}, all weapons', 's': s, 'h': h, 'k': k})
    note = ('Statewide rows add up every unit for that weapon. Unit rows are the 12 general-season units with the '
            'highest success (at least 150 hunters), all weapons combined.')
    cfg['url'] = base.format(g='elk', y=year)
    return year, f'{year} general season harvest statistics (Idaho Fish and Game Hunt Planner)', note, rows

def ut(cfg):
    """Utah DWR big game harvest report (all hunts by hunt number): over-the-counter general-season elk and extended archery deer."""
    idx = 'https://wildlife.utah.gov/biggame/reports'
    urls = sorted(set(re.findall(r'href="(/pdf/bg/(\d{4})/[^"]+\.pdf)"', get(idx))), key=lambda x: x[1])
    if not urls: raise RuntimeError('UT: no report link')
    year = int(urls[-1][1]); url = 'https://wildlife.utah.gov' + urls[-1][0]
    t = pdf_text(url); rows = []
    for line in t.splitlines():
        m = re.match(r'^((?:EB|DB)\d{4})\s+(Elk|Deer)\s+(.+?)\s{2,}General Season(?: [A-Za-z\' ]+?)?\s{2,}(.+?)\s{2,}(Male Only|Hunter\'s Choice|Antlerless)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)', line)
        if not m: continue
        code, sp, name, weapon = m.group(1), m.group(2).lower(), m.group(3).strip(), m.group(4).strip()
        if sp == 'deer' and 'Extended' not in name: continue  # unit buck deer hunts are drawn; the draw tool covers them
        if 'Draw-only' in name: continue
        h, k = num(m.group(7)), num(m.group(8))
        if h < 100: continue
        rows.append({'sp': sp, 'label': f'{name}, {weapon} ({code})', 's': float(m.group(9)), 'h': h, 'k': k})
    cfg['url'] = url
    note = 'Over-the-counter general-season hunts. Success is hunters who took an animal. Unit buck deer hunts are drawn, so they are on the draw odds page.'
    return year, f'{year} Utah big game harvest report (Utah DWR)', note, rows

def co(cfg):
    """Colorado over-the-counter (unlimited, 'U' season) hunt codes, taken from data/harvest/co.json (CPW reports by hunt code)."""
    hv = json.load(open(os.path.join(REPO, 'data', 'harvest', 'co.json')))
    SP = {'E': 'elk', 'D': 'deer', 'A': 'antelope', 'B': 'bear'}
    SEX = {'M': 'antlered', 'F': 'antlerless', 'E': 'either sex'}
    WPN = {'R': 'rifle', 'A': 'archery', 'M': 'muzzleloader'}
    ORD = {'1': '1st', '2': '2nd', '3': '3rd', '4': '4th', '5': '5th', '6': '6th'}
    rows = []
    for code, v in hv['hunts'].items():
        m = re.match(r'^([EDAB])-([MFE])-(\d{3})-U(\d)-([RAM])$', code)
        if not m or v['h'] < 100: continue
        sp, sex, unit, n, w = m.groups()
        when = f'{ORD.get(n, n)} rifle season' if w == 'R' and sp == 'E' else WPN[w]
        where = 'statewide OTC units' if unit == '000' else f'Unit {int(unit)}'
        if sp == 'B': sex_t = ''
        else: sex_t = SEX[sex] + ', '
        lab = f'{sex_t}{when}, {where} ({code})'
        rows.append({'sp': SP[sp], 'label': lab[0].upper() + lab[1:], 's': v['s'], 'h': v['h'], 'k': v['k']})
    rows.sort(key=lambda r: (['elk', 'deer', 'antelope', 'bear'].index(r['sp']), 'statewide' not in r['label'], -r['s']))
    rows = [r for i, r in enumerate(rows) if 'statewide' in r['label'] or sum(1 for x in rows[:i] if x['sp'] == r['sp'] and 'statewide' not in x['label']) < 12]
    cfg['url'] = hv['sources'][0]['url'] if hv.get('sources') else cfg['url']
    note = 'Over-the-counter (unlimited) licenses. Unit rows are the best units with at least 100 hunters.'
    return hv['year'], f"{hv['year']} Colorado big game harvest statistics by hunt code (Colorado Parks and Wildlife)", note, rows

def _or_general(t):
    lines = t.splitlines()
    i = next((n for n, l in enumerate(lines) if re.match(r'^ General\s*$', l)), None)
    if i is None: return 0, 0, []
    rows, unit, zh, zk = [], None, 0, 0
    for l in lines[i + 1:]:
        if 'Grand Total' in l: break
        m = re.match(r'^(.*?\S)\s{2,}([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s.*?(\d+)%\s*$', l)
        if not m: continue
        pre, h, k = m.group(1), num(m.group(2)), num(m.group(6))
        if 'Zone Total' in pre: zh += h; zk += k; continue
        parts = re.split(r'\s{2,}', pre.strip())
        if len(parts) >= 2: unit = parts[0]
        rows.append((unit, parts[-1], h, k))
    return zh, zk, rows

def or_(cfg):
    """ODFW harvest summaries: the General season section of the archery and any-legal-weapon deer and elk reports."""
    idx = 'https://myodfw.com/articles/big-game-hunting-harvest-statistics'
    page = get(idx); found = {}
    for u, x in re.findall(r'href="([^"]+\.pdf)"[^>]*>(.*?)</a>', page, re.S):
        x = re.sub('<[^>]+>', '', x).strip()
        m = re.match(r'^(\d{4}) (Archery Buck Deer|Any Legal Weapon Buck Deer|Archery Elk|Any Legal Weapon Elk) Harvest$', x)
        if m: found.setdefault(m.group(2), []).append((int(m.group(1)), urllib.parse.urljoin(idx, u)))
    if len(found) < 4: raise RuntimeError(f'OR: only found {list(found)}')
    year = min(max(v)[0] for v in found.values())
    rows = []
    for sp, kinds in (('deer', ('Any Legal Weapon Buck Deer', 'Archery Buck Deer')), ('elk', ('Any Legal Weapon Elk', 'Archery Elk'))):
        units = []
        for kind in kinds:
            url = dict(found[kind])[year]
            zh, zk, r = _or_general(pdf_text(url))
            w = 'archery' if kind.startswith('Archery') else 'rifle (any legal weapon)'
            if zh: rows.append({'sp': sp, 'label': f'General {w}, all units', 's': round(100 * zk / zh, 1), 'h': zh, 'k': zk})
            units += [(round(100 * k / h, 1), f'{u} unit, {hunt}', h, k) for u, hunt, h, k in r if h >= 150]
        for s_, lab, h, k in sorted(units, reverse=True)[:12]:
            rows.append({'sp': sp, 'label': lab, 's': s_, 'h': h, 'k': k})
    cfg['url'] = idx
    note = 'General-season (over-the-counter) hunts only. Unit rows are the 12 best general hunts with at least 150 hunters.'
    return year, f'{year} ODFW big game harvest summaries, general seasons', note, rows

def _wy_part(t, sp, who, rows):
    gh = re.search(r'General Harvest\s+((?:[\d,]+\s+)+)', t); gs = re.search(r'Active General Success\s+((?:[\d.]+%\s+)+)', t)
    if gh and gs:  # statewide figure from the ten-year summary table (counts each hunter once)
        rows.append({'sp': sp, 'label': f'{who}general license, statewide'.capitalize(), 's': float(gs.group(1).split()[-1].rstrip('%')), 'k': num(gh.group(1).split()[-1])})
    area, seen, units = None, set(), []
    for l in t.splitlines():
        m = re.match(r'^(\d{1,3}) ([A-Z][A-Za-z .\'/-]+?)\s*$', l)
        if m: area = f'Area {m.group(1)} {m.group(2).strip()}'; continue
        m = re.match(r'^\s+(?:\(\d+\)\s+)?GEN\s+(.*)$', l)
        if not (m and area) or area in seen: continue
        n = m.group(1).split()
        i = next((j for j, x in enumerate(n) if re.fullmatch(r'\d+\.\d', x)), None)
        if i is None or i < 3: continue
        h, k = num(n[0]), num(n[i - 2]); seen.add(area)
        if h >= 100: units.append((float(n[i]), area, h, k))
    for s_, a, h, k in sorted(units, reverse=True)[:12]:
        rows.append({'sp': sp, 'label': f'{a}, {who}general license', 's': s_, 'h': h, 'k': k})

def wy(cfg):
    """WGFD harvest reports: statewide general-license success (ten-year summary) and Table 'GEN' rows by hunt area.
    Reads the PDFs scripts/harvest/refresh.py saved earlier in the same job (harvest-work/raw/wy_elk.txt, wy_deer.txt)."""
    raw = os.path.join(os.environ.get('HF_WORK', os.path.join(REPO, 'harvest-work')), 'raw')
    rows = []
    elk = open(os.path.join(raw, 'wy_elk.txt')).read(); deer = open(os.path.join(raw, 'wy_deer.txt')).read()
    y = re.search(r'for the (\d{4}) hunting season', elk)
    if not y: raise RuntimeError('WY: season year not found')
    _wy_part(elk, 'elk', '', rows)
    T = {m.group(1): m.start() for m in re.finditer(r'Table \d+: ([A-Za-z -]+?)\s*\n', deer)}
    def sec(name):
        st = T[name]; nx = [v for v in T.values() if v > st]
        return deer[st:min(nx) if nx else len(deer)]
    try:
        _wy_part(sec('Mule Deer Ten-year Comparison of Statewide Harvest Statistics') + sec('Mule Deer Harvest Statistics by Hunt Area'), 'deer', 'mule deer ', rows)
        _wy_part(sec('White-Tailed Deer Ten-year Comparison of Statewide Harvest Statistics') + sec('White-Tailed Deer Harvest Statistics by Hunt Area'), 'deer', 'white-tailed deer ', rows)
    except KeyError as e:
        raise RuntimeError(f'WY: deer report table missing: {e}')
    note = 'General licenses only (resident general and nonresident region licenses). Area rows are the 12 best hunt areas with at least 100 general hunters.'
    cfg['url'] = 'https://wgfd.wyo.gov/hunting-trapping/harvest-reports-surveys'
    return int(y.group(1)), f'{y.group(1)} Wyoming Game and Fish harvest reports, general licenses', note, rows

SD_SEASONS = [('ARCHERY DEER', 'deer', 'Archery deer (statewide, over the counter)'),
              ('MENTORED YOUTH DEER', 'deer', 'Mentored youth deer (antlerless)'),
              ('APPRENTICE DEER', 'deer', 'Apprentice deer (antlerless)'),
              ('MUZZLELOADER DEER', 'deer', 'Muzzleloader deer (all licenses)'),
              ('ARCHERY ANTELOPE', 'antelope', 'Archery antelope (statewide, over the counter)')]

def sd(cfg):
    """SD GFP harvest projection reports (gfp.sd.gov/hunt-surveys): statewide seasons the draw tool doesn't cover.
    Reads the opening summary paragraph of each report (licenses issued, harvest, success rate)."""
    base = 'https://gfp.sd.gov/images/Harvest_Reports/'
    rows, years = [], []
    for name, sp, lab in SD_SEASONS:
        try: t = pdf_text(base + urllib.parse.quote(name) + '.pdf')
        except Exception as e: print('SD skip', name, e); continue
        head = re.sub(r'\s+', ' ', t[:2500])
        if re.search(r'season was closed', head, re.I): continue
        lic = re.search(r'There were ([\d,]+)', head); yr = re.search(r'\b(20\d\d)\b', head)
        sc = re.search(r'success rate[^%]{0,80}?(\d+)%', head)
        hv = re.search(r'(?:harvest for the [A-Za-z ]+? (?:season )?was|harvested for a total of|total harvest for the [A-Za-z ]+? was) ([\d,]+)', head)
        if not (lic and yr and sc): print('SD skip (layout)', name); continue
        tags = re.search(r'represented a total of ([\d,]+) tags', head)
        r = {'sp': sp, 'label': lab, 's': float(sc.group(1)), 'h': num((tags or lic).group(1))}
        if hv: r['k'] = num(hv.group(1))
        rows.append(r); years.append(int(yr.group(1)))
    if not years: raise RuntimeError('SD: no reports read')
    cfg['url'] = 'https://gfp.sd.gov/hunt-surveys/'
    note = 'Statewide seasons that are not part of the draw. Hunters is the number of licenses issued.'
    return max(years), f'{max(years)} South Dakota Game, Fish and Parks harvest projections', note, rows

STATES = {'ia': ia, 'id': id_, 'ut': ut, 'co': co, 'or': or_, 'wy': wy, 'sd': sd}

def write(st, year, survey, note, rows, src):
    path = os.path.join(REPO, 'data', 'resident', st + '.json')
    old = json.load(open(path)) if os.path.exists(path) else None
    if not rows: print(f'{st}: NOT updated: no rows'); return
    if old and (year < old['year'] or (year == old['year'] and len(rows) < 0.8 * len(old['rows']))):
        print(f'{st}: NOT updated: {year} / {len(rows)} rows vs published {old["year"]} / {len(old["rows"])}'); return
    if old and old['rows'] == rows and old['year'] == year: print(f'{st}: no change'); return
    out = {'state': st.upper(), 'year': year, 'survey': survey, 'note': note, 'sources': src, 'rows': rows,
           'checked': datetime.date.today().isoformat()}
    json.dump(out, open(path, 'w'), separators=(',', ':'))
    print(f'{st}: updated to {year}, {len(rows)} rows')

if __name__ == '__main__':
    cfgs = json.load(open(os.path.join(REPO, 'data', 'resident', 'sources.json')))
    failed = []
    for st in sys.argv[1:] or list(STATES):
        try:
            c = cfgs[st]; year, survey, note, rows = STATES[st](c)
            write(st, year, survey, note, rows, [{'label': c['label'], 'url': c['url']}])
        except Exception as e:
            print(f'{st}: ERROR {e}'); failed.append(st)
    if failed: sys.exit(1)
