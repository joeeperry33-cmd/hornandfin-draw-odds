#!/usr/bin/env python3
"""Download and parse Georgia DNR's current weekly trout stocking PDF.

Usage: python3 scripts/stocking/ga_pdf.py [pdf]
If no PDF is supplied, the official fixed URL is downloaded.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

URL = "https://georgiawildlife.com/sites/default/files/wrd/pdf/trout/Weekly%20Stocking%20Report.pdf"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "stocking", "ga.json")
DATE = re.compile(r"^\s*(\d{1,2}/\d{1,2}/\d{4})\s+(.+?)\s{2,}(.+?)\s*$")


def pdf_text(path):
    return subprocess.run(
        ["pdftotext", "-layout", path, "-"],
        check=True, capture_output=True, text=True
    ).stdout


def parse_text(text):
    rows = []
    for line in text.splitlines():
        m = DATE.match(line)
        if not m:
            continue
        raw_date, county, water = (part.strip() for part in m.groups())
        try:
            stocked = dt.datetime.strptime(raw_date, "%m/%d/%Y").date().isoformat()
        except ValueError:
            continue
        if not county or not water:
            continue
        rows.append({
            "water": re.sub(r"\s+", " ", water),
            "county": re.sub(r"\s+", " ", county),
            "species": "Trout",
            "quantity": None,
            "stocked_on": stocked,
        })
    # Some PDF text extractors place table cells on separate lines. Fail closed rather
    # than silently publishing an empty or malformed feed if the layout changes.
    return rows


def main():
    if len(sys.argv) > 1:
        pdf = sys.argv[1]
        rows = parse_text(pdf_text(pdf))
    else:
        req = urllib.request.Request(URL, headers={"User-Agent": "HornAndFinStockingReader/1.0 (public data; contact via repository)"})
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                payload = response.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                # Georgia removes the weekly PDF between seasons (stocking runs about March to September).
                print("GA: weekly report not posted right now (off season); nothing to update")
                return
            raise
        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            tmp.write(payload)
            tmp.flush()
            rows = parse_text(pdf_text(tmp.name))
    if not rows:
        raise SystemExit("ERROR: no Georgia stocking rows parsed; leaving existing ga.json untouched")
    rows = sorted({(r["water"], r["county"], r["stocked_on"]): r for r in rows}.values(),
                  key=lambda r: (r["stocked_on"], r["county"], r["water"]), reverse=True)
    out = {
        "state": "GA",
        "source": "Georgia Department of Natural Resources weekly trout stocking report",
        "url": URL,
        "updated": dt.date.today().isoformat(),
        "rows": rows,
    }
    target = os.path.normpath(OUT)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(f"GA: parsed {len(rows)} stocking rows into {target}")


if __name__ == "__main__":
    main()
