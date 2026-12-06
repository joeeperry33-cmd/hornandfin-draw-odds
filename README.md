# hornandfin-draw-odds

Data behind the [Draw Odds tool](https://hornandfin.com/hunting-guides/draw-odds/) on Horn & Fin.

- `data/<state>.json` — last year's official elk and deer draw results (applicants and tags drawn by point level, residents and nonresidents), normalized from each state wildlife agency's published draw reports. Each file lists its sources.
- `data/rules.json` — how each state's point system works (used for the explainer panel).
- `wp/` — page content used to publish the guides on hornandfin.com.

Numbers are copied from public agency reports; where an agency doesn't publish who drew at each point level, the file says the figures are estimates. Always confirm in the current regulations.

## Harvest success (`data/harvest/<state>.json`)

Hunter success from each state's own post-season harvest survey, keyed by the same hunt ids as `data/<state>.json` so the tool can show "Hunter success" beside draw odds. `s` = percent success, `h` = hunters, `k` = animals taken (see each file's `about`). Parsers live in `scripts/harvest/` (they read the agency PDFs after `pdftotext -layout`).

- Wyoming: 2025 WGFD harvest reports (elk, deer, pronghorn, moose, sheep, goat, bison), matched by hunt area + license type.
- New Mexico: NMDGF hunter harvest reports by hunt code (elk, deer, pronghorn, bighorn sheep); public and private land rows of one hunt code are added together.
- Arizona: AZGFD hunt harvest summaries (elk, deer, pronghorn, bighorn sheep). The PDF links are listed in data/harvest/az_sources.json because azgfd.com blocks automated page checks; the PDFs are read from Arizona's file server. Hunt numbers carry over between years; a match needs the same units too, and a nearby number in the same block is used when a hunt was renumbered.
- Nevada: NDOW "Harvest by Unit Group" reports, matched to draw hunts by species, hunt type, weapon, units and season start; resident and nonresident rows added together.
- Colorado: 2025 CPW harvest reports, which since 2025 are published by hunt code (elk, deer, pronghorn, moose, sheep, goat, bear). Includes over-the-counter codes.
- Utah: 2025 preliminary big game harvest (all hunts by hunt number) plus 2025 bighorn sheep records.
- Idaho: 2025 controlled hunt harvest statistics from the IDFG Hunt Planner (HTML tables).
- Nebraska: Big Game Recommendation Book (2026 book = 2025 season): elk by unit (general + landowner combined), antelope general permits by unit, deer by unit permit (resident and nonresident combined). outdoornebraska.gov blocks automated downloads, so the book is downloaded by hand each spring from the Wildlife Surveys page and run through `scripts/harvest/ne_build.py <book.pdf|txt> <book year>`, which also writes the general-season rows in `data/resident/ne.json`.
- Michigan: DNR bear harvest survey (by bear management unit, all periods combined) and elk harvest survey (by hunt number). michigan.gov blocks automated downloads, so the two PDFs are downloaded by hand from the Wildlife publications page and run through `scripts/harvest/mi_build.py <bear.pdf> <elk.pdf>`.
- New Hampshire, Maryland: one hunt each, entered by hand from the yearly NH Wildlife Harvest Summary and the MD DNR bear season news release.
- Oregon: 2025 ODFW harvest summaries; rows for one hunt across several units are summed. Eastside deer hunts were renumbered for 2026, so few deer hunts match.

### Keeping it current

`scripts/harvest/refresh.py` finds the newest harvest report for Wyoming, Utah, Idaho, Oregon, New Mexico and Nevada, rebuilds the file, checks it (no impossible values, row count close to last time, never an older year) and only then writes it. GitHub Actions runs it weekly from February to June and monthly the rest of the year (`.github/workflows/harvest-refresh.yml`), commits any change and clears the jsDelivr cache. Colorado is included too: its report links are on the CPW species statistics pages, and the PDFs open in a JavaScript viewer, so the job opens each one in headless Chromium (`scripts/harvest/co_fetch.mjs`) to download it. No paid scraper is needed. CO only moves to a new year once all eight reports for that year are out.

## State hub summaries

`data/hub/<st>.json` holds, per species, the limited-draw hunts with the best hunter success last season
(at least 25 hunters) and, where the state publishes the points it took to draw, the best ones that took
2 points or fewer. `scripts/hub/build.py` builds them from `data/<st>.json` and `data/harvest/<st>.json`.
The `hub-build.yml` workflow rebuilds them on every push that changes draw or harvest data, and the
harvest refresh rebuilds them too. `tool/hub.js` renders the lists on the state hub pages:

```html
<div class="hf-hub-best" data-state="co" data-species="elk,deer,antelope,bear"></div>
<script src="https://cdn.jsdelivr.net/gh/joeeperry33-cmd/hornandfin-draw-odds@main/tool/hub.js" defer></script>
```

## National Compare hunts page

`data/national/<species>.json` lists every hunt in every state with the odds of drawing at point levels
0 to 30 (residents and nonresidents), applicants, tags, hunter success and flags (weapon, private land).
`scripts/national/build.js` builds it using the odds math copied at build time from `tool/hfo.js`, so the
compare page and the draw odds tool always agree. `tool/compare.js` renders the page (`<div id="hf-compare">`).
Both summaries are rebuilt by `hub-build.yml` and by the harvest refresh.

## License fees (data/fees)

`data/fees/<st>.json` holds each state's hunting license, required stamps and tag prices for residents and nonresidents, with links to the official fee pages. Each species has a default tag price and optional `rules` (a regex on the hunt name, first match wins) for antlerless, premium or multiseason tags. A `null` price means that group can't buy the tag (for example New Mexico antlerless elk for nonresidents).

The national build adds `c: [resident, nonresident]` (license + stamps + tag, whole dollars, no application or point fees) to each hunt, and the hub build adds it to the hub lists. The Compare hunts page uses it for the "Cheapest" sort and the "License + tag" column. Fees change about once a year: update the JSON and push; hub-build.yml rebuilds everything.

States with fees so far: AZ, CA, CO, ID, MT, NM, NV, OR, UT, WY (checked Nov 28 2026).

### California hunter success (CDFW)
`refresh.py ca` reads the CDFW Deer, Elk and Pronghorn pages for the newest "<year> Deer Harvest Report", "<year> Elk Hunt Statistics" and "<year> Pronghorn Hunt Statistics" PDFs and parses them with `scripts/harvest/ca_build.py`. Hunt codes match the draw file ids. Elk and pronghorn statistics lag deer by a few years, so each row carries its own year (`y`), which the draw odds tool shows. Deer group-zone rows (B, C, D3-5) are skipped because their success is for the whole group. CDFW posts no bighorn sheep hunt statistics.

### South Dakota hunter success (SD GFP)
`refresh.py sd` downloads every deer, antelope and elk PDF linked from https://gfp.sd.gov/hunt-surveys/ (file names stay the same each year) and `sd_build.py` reads each "<year> <Season> Harvest Projections" table. Rows are matched to draw ids by unit/type code (01A-01 -> 01A01) plus the season named in the hunt (West River, Black Hills Archery, Refuge, and so on).

### North Dakota hunter success (NDGF)
`refresh.py nd` finds the newest "<year> Big 3 Harvest Statistics" news release and reads the elk and moose tables. NDGF reports by unit only, so any and antlerless licenses in a unit share one number (`unit: 1`), and the tool says so. ND does not publish deer or pronghorn success by unit.

### Wisconsin bear success (WDNR)
`refresh.py wi` reads the fall "<year> Bear Season ..." news release named in `data/harvest/wi_sources.json` (zone table: harvest, licenses issued, hunter success). The newsroom has no usable search, so put the new release URL and year in that file each fall.

### General-season (resident) hunter success
`scripts/resident/refresh.py` fills `data/resident/<st>.json` with success for general, over-the-counter seasons the draw tool doesn't cover. Each state's report link lives in `data/resident/sources.json`; put the new link there when the agency posts a new year. State hub pages show it in a "General-season hunter success" section (`.hf-hub-res` in `tool/hub.js`). Runs in harvest-refresh.yml.

## Stocking scrapers
- `scripts/stocking/ga_pdf.py`: Georgia DNR weekly trout stocking PDF (fixed URL) -> `data/stocking/ga.json`. Runs Mon/Thu in `.github/workflows/stocking-refresh.yml`; off-season 404 is skipped. Tests: `python3 -m unittest discover -s tests/stocking`.
- `scripts/stocking/nm_pdf.py`: New Mexico weekly PDF that JP uploads -> `data/stocking/nm.json` (NM's reports are Mailchimp newsletters, which block automated readers).
- When ga.json first appears (about March), add a GA entry to STOCKING_SEED in the Tag Alerts worker (src/hf/stocking.ts, format json, items rows) and GA to STOCK_STATES in scripts/hub/make_pages.py.

## Plain odds tables (data/pages)

`data/pages/<st>.json` holds every hunt per species with tags, applicants, the points everyone drew at, the
lowest points that drew, odds at each point level (`z` = first level stored, `o` = odds from there; the last
value holds for more points) and hunter success. `data/pages/csv/<state-name>-<species>.csv` is the same
table as a download, and `data/pages/index.json` lists them all. `scripts/pages/build.js` builds them with
the odds math copied from `tool/hfo.js` (same approach as the national build), and `hub-build.yml` /
the harvest refresh rebuild them. The WordPress plugin "HF Draw Odds Tables" (project files
draw-odds-tables/) renders them as plain pages at `/hunting-guides/draw-odds/<state>/<species>/`, prints a
text answer on the calculator page for links like `?state=co&species=elk&res=nr&points=5`, and adds the
pages to the sitemap and llms.txt. The tool also reads `points=` from the link now.

## 2027 draw deadlines (data/deadlines/2027.json)

Application open/close, points-only and draw results dates for the 2027 season, one row per date, each with the agency page it came from. `status` is `confirmed` when the agency has published the 2027 date and `estimated` when it comes from the 2026 date or the state's standing rule (check before relying on it). Used by the hf-odds-pages plugin (calendar page /hunting-guides/draw-application-deadlines/, "Applying in 2027" box on each odds page, state hub box). Only confirmed dates go into the Leftover Tag Alerts `deadlines` table that sends reminders. When a state publishes its 2027 dates, update the row, set `status` to `confirmed`, bump `updated`, and load it into the reminders table.
