"""Read a New Mexico DOW "Stocking Report By Date" PDF (uploaded by JP) into data/stocking/nm.json.

Usage: python3 scripts/stocking/nm_pdf.py <report.pdf> [more.pdf ...]
Rows already in nm.json are kept (newest 400 days), so each weekly report adds to the list.
The Tag Alerts worker reads data/stocking/nm.json like any other state stocking source.
"""
import datetime, json, os, re, subprocess, sys

ROW = re.compile(r'^\s*(?P<water>\S.*?)\s{2,}(?P<hatchery>[A-Z][A-Z .\'-]*HATCHERY)\s+(?P<len>[\d.]+)\s+(?P<lbs>[\d,.]+)\s+(?P<n>[\d,]+)\s+(?P<date>\d{1,2}/\d{1,2}/\d{4})\s+\w+\s*$')
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'stocking', 'nm.json')


def tc(s):
    s = re.sub(r'\s+', ' ', s).strip()
    s = s.title()
    return re.sub(r'\(Aka ([^)]*)$', r'(aka \1)', s)


def read(pdf):
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
    species, rows = None, []
    for line in txt.splitlines():
        m = ROW.match(line)
        if m:
            mo, d, y = m['date'].split('/')
            rows.append({'water': tc(m['water']), 'species': species, 'quantity': int(m['n'].replace(',', '')),
                         'stocked_on': f'{y}-{int(mo):02d}-{int(d):02d}'})
            continue
        t = line.strip()
        if t and not re.search(r'\d|Water Name|TOTAL|Stocking Report', t) and len(t) < 60:
            species = t
    return rows


def main():
    old = []
    if os.path.exists(OUT):
        old = json.load(open(OUT))['rows']
    new = [r for p in sys.argv[1:] for r in read(p)]
    if not new:
        sys.exit('no rows found; the report layout may have changed')
    key = lambda r: (r['water'], r['species'], r['stocked_on'])
    merged = {key(r): r for r in old}
    merged.update({key(r): r for r in new})
    cut = (datetime.date.today() - datetime.timedelta(days=400)).isoformat()
    rows = sorted((r for r in merged.values() if r['stocked_on'] >= cut), key=lambda r: (r['stocked_on'], r['water']), reverse=True)
    json.dump({'state': 'NM', 'source': 'New Mexico Department of Wildlife weekly stocking report',
               'url': 'https://wildlife.dgf.nm.gov/fishing/weekly-report/', 'updated': datetime.date.today().isoformat(), 'rows': rows},
              open(OUT, 'w'), indent=1)
    print(f'{len(new)} rows read, {len(rows)} in nm.json')


if __name__ == '__main__':
    main()
