# PLAN: Remove Teams filter and isolate clicked region/country options

## Goal
Remove the Teams (`#top`) filter from the UI and backend so every team (ranked or unranked) is included by default, and update the Region finder so clicking a region or country removes all other options except the clicked one and `#region-search` only searches inside the clicked region/list.

## Files
- templates/index.html  (edit: remove Teams `.filter-box` / `<select id="top">` from `#filters`)
- public/style.css  (edit: remove unused `select` and `form label` styles)
- public/app.js  (edit: remove `#top` filter logic and rank gating; update `setFilter()`, `drawFilters()`, and `openAddress()`)
- app.py  (edit: remove `ranked`/`region_ranks` from `positions()` and `top` parameter from `find()`)
- search.py  (edit: change `search()` default `top=None` and apply rank filter only when `top` is truthy)
- tests/test_all.py  (edit: update `test_the_example_question`, `test_first_start_has_no_data_yet`, and `test_search_works_without_hltv`)

## Steps
1. In `templates/index.html` (line 17), remove the `<div class="filter-box"><label>Teams <select id="top">...</select></label></div>` element inside `<div id="filters" class="filters" hidden>`, leaving only `.filter-box.region-filter`.
2. In `public/style.css`, remove `,select` from `button,input,select` (line 8), remove `form label { ... }` and `select { ... }` (lines 40-41), and remove `form label { flex:1; } select { flex:1; min-width:0; }` in the `@media (max-width:760px)` rule (line 133).
3. In `search.py` (`search`, lines 275-291), change signature to `def search(text, cards, top=None, region=None, country=None):` and change line 289 from `elif not asked["team"] and ranked:` to `elif top and not asked["team"] and ranked:`. Keep `sentence()` and `countries()` working with `top=None`.
4. In `app.py`:
   - In `positions()` (lines 37-45), remove `ranked` and `region_ranks` computation and JSON keys.
   - In `find()` (lines 54-61), remove `top = request.args.get("top", 30, type=int)` and call `search.search(request.args.get("q", "")[:100], found, region=region, country=country)`.
5. In `public/app.js`:
   - Remove `$("top")` from `run()` (line 130: fetch `/api/search?q=...&region=...&country=...`), `address()` (remove `top` param), `openAddress()` (remove `choose("top", ...)` and validate `region` against `picker.regions` and `country` against `picker.countries[region]`), and remove the `$("top").addEventListener("change", ...)` listener (lines 261-267).
   - Remove `availableCountries` and `availableRegions` rank-filtering helpers (lines 194-195).
   - In `setFilter(nextRegion, nextCountry)`, clear `$("region-search").value = ""` before `drawFilters()` and `run()`.
   - Rewrite `drawFilters()` so:
     - Set `$("region-search").placeholder = region ? \`Search in \${region}\` : "Search region or country"`.
     - `regionButton(r)` toggles `setFilter(region === r ? "" : r, "")`. `countryButton(c)` toggles `setFilter(c.region, country === c.name ? "" : c.name)`.
     - When `region` is set: render ONLY `[regionButton(region)]` in `#regions` (removing `"All regions"` and all other regions). In `#countries`, take `list = picker.countries[region] || []`, narrow to `pool = country ? list.filter(c => c.name === country) : list` (so clicking a country removes all other country options except the clicked one), and filter `pool` by `term` (`fold(c.name).includes(term)`). Show `#countries` if `pool.length > 0`; if `visibleCountries.length === 0`, render `<span class="filter-empty">No matching country</span>` inside `#countries`.
     - When `region` is empty and `!term`: render `picker.regions.map(regionButton)` in `#regions` (no `"All regions"` button) and hide/clear `#countries`.
     - When `region` is empty and `term` is non-empty: filter `picker.regions` by `term` into `#regions` and filter `picker.regions.flatMap(r => picker.countries[r] || [])` by `term` into `#countries` (hiding `#countries` if empty, or showing `<span class="filter-empty">No matching region or country</span>` in `#regions` if both are empty).
6. In `tests/test_all.py`:
   - In `test_the_example_question` (line 160), update expected `answer["lead"]` to `"Current A-site anchors on Mirage on the CT side include"`.
   - In `test_first_start_has_no_data_yet` (line 255), also assert `self.assertNotIn('id="top"', html)`.
   - In `test_search_works_without_hltv` (lines 274-287), remove assertions on `positions["ranked"]` and `positions["region_ranks"]`, and add a check with an unranked player (`rank=None` / team not in `TEAMS`) verifying `/api/search` includes players from every team regardless of rank.

## Constraints
- Keep `top N` text query parsing (`"top 3 mirage a anchor"`) working in `search.py` so `test_team_limit` continues to pass.
- Do not touch `sources.py`, `publish.py`, or `snapshot/`.
- No new dependencies.

## Acceptance check
`.venv\Scripts\python -m unittest discover -s tests -v`
