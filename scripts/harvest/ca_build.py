"""California: parse CDFW harvest PDFs (pdftotext -layout) into ca_harvest_raw.json.
Reads $HF_WORK/raw/ca_{deer,elk,pronghorn}.txt and $HF_WORK/raw/ca_years.json, writes $HF_WORK/ca_harvest_raw.json.
Deer table 1: code, NRR%, quota, reported does/bucks/total, estimated does/bucks/total, success%.
Elk / pronghorn: 3-digit code ... applicants quota app/tag issued reported harvest rate%."""
import re, os, json

def num(t): return int(t.replace(',', ''))

def deer(txt, year):
    out = {}
    for line in txt.split('Table 2')[0].splitlines():
        m = re.match(r'^([A-Z]{1,2}\d{0,2}[A-C]?)\s+([\d.]+)%\s+([\d,]+)(\s*\(b\))?\s+((?:[\d,]+\s+){6})([\d.]+)%', line)
        if not m or m.group(4): continue          # (b) = group-of-zones total, not per hunt
        code = m.group(1); quota = num(m.group(3)); n = [num(x) for x in m.group(5).split()]
        if code in out: continue
        out[code] = {'s': round(float(m.group(6)), 1), 'h': quota, 'k': n[5], 'y': year, 'per_lic': True}
    return out

def tags(txt, year):
    out = {}
    for line in txt.splitlines():
        m = re.match(r'^\s*(\d{3})\s.*?\s([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+(\d+)%\s*$', line)
        if not m: continue
        code, issued, rep, k, rate = m.group(1), num(m.group(2)), num(m.group(3)), num(m.group(4)), int(m.group(5))
        if issued == 0 or code in out: continue
        out[code] = {'s': float(rate), 'h': issued, 'k': k, 'y': year, 'per_lic': True}
    return out

if __name__ == '__main__':
    work = os.environ['HF_WORK']; raw = os.path.join(work, 'raw')
    years = json.load(open(os.path.join(raw, 'ca_years.json')))
    H = {}
    for k, fn in (('deer', deer), ('elk', tags), ('pronghorn', tags)):
        p = os.path.join(raw, f'ca_{k}.txt')
        if k in years and os.path.exists(p): H.update(fn(open(p).read(), years[k]))
    json.dump(H, open(os.path.join(work, 'ca_harvest_raw.json'), 'w'))
    print(len(H), 'rows')
