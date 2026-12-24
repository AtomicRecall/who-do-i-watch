# PLAN: Bounded searchable region finder filtered by Teams rank

## Goal
Put the Region filter and its country drill-down inside a small-to-medium bounded box with bordered CSS-styled option boxes, add a search box inside the Region finder to search directly for a region or country instead of drilling, and hide regions/countries that have no players in the selected Teams (`top`) filter.

## Files
- `search.py` (edit: include each country's minimum team `rank` in `countries()`)
- `app.py` (edit: include `ranked` and `region_ranks` in `/api/positions`)
- `templates/index.html` (edit: wrap Teams and Region filters in `.filter-box` containers and add `#region-search` and `.region-list` inside the Region finder)
- `public/style.css` (edit: style `.filter-box`, small-to-medium `.region-filter`, `#region-search`, scrollable `.region-list`, and bordered option boxes with hover/active/pressed CSS effects)
- `public/app.js` (edit: filter visible regions and countries by `#top` rank, support `#region-search` filtering regions and countries without drilling, and clear invalid selections when `#top` changes)
- `tests/test_all.py` (edit: test country `rank`, `/api/positions` `ranked` and `region_ranks`, and `#region-search` in HTML)

## Steps
1. In `search.py`, update `countries(cards)` (lines 167–178) so each country entry initializes `"rank": None` and updates `entry["rank"]` to the smallest non-null `card.get("rank")` among players in that country.
2. In `app.py`, update `positions()` (lines 31–42) to compute `ranked = any(c["rank"] for c in (found or []))` and `region_ranks = {r: min((c["rank"] for c in (found or []) if c["region"] == r and c["rank"]), default=None) for r in search.regions(found or [])}`, and pass `ranked=ranked, region_ranks=region_ranks` to `jsonify(...)`.
3. In `templates/index.html`, update `#filters` (lines 17–18) so:
   - the Teams `<label>` is wrapped in `<div class="filter-box">...</div>`;
   - the Region filter is `<div class="filter-box region-filter">` containing `<div class="region-head"><span class="filter-label">Region</span><input id="region-search" type="search" placeholder="Search region or country" aria-label="Search region or country" autocomplete="off"></div>` and `<div class="region-list">` wrapping `#regions` and `#countries`. Do not use `id="region"`.
4. In `public/style.css`:
   - Style `.filters` with `align-items:flex-start; gap:12px;` and add `.filter-box` (`background:var(--panel); border:2px solid var(--line); border-radius:8px; padding:10px 12px; transition:border-color .15s, background .15s;`) with `:hover` / `:focus-within` highlighting `border-color:var(--soft)`.
   - Replace `.region-filter` full-width flex rule with a small-to-medium box (`display:flex; flex-direction:column; gap:10px; width:min(100%, 400px); flex:0 1 400px;`), add `.region-head`, `#region-search` (with border, background `var(--page)`, hover/focus border transition), `.region-list` (`max-height:190px; overflow-y:auto; display:flex; flex-direction:column; gap:8px; padding-right:2px;`), and `.filter-empty`.
   - Remove `flex:1 0 100%;` from `.countries` and add `padding-top:8px; border-top:1px solid var(--line);`.
   - Update `.chips button` so every option has its own surrounding box (`background:var(--page); border:1px solid var(--line); border-radius:6px; padding:5px 10px; min-height:34px; font-size:14px; transition:background .15s, border-color .15s, transform .12s;`) with `.chips button:hover` (`background:var(--photo); border-color:var(--soft); transform:translateY(-1px);`) and `[aria-pressed=true]` pressed styling.
5. In `public/app.js`:
   - Add `const fold = text => (text || "").normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();` and reuse it in `typedMap` and filter matching.
   - Add `availableCountries(r)` returning `(picker.countries[r] || []).filter(c => !picker.ranked || (c.rank && c.rank <= Number($("top").value)))` and `availableRegions()` returning `picker.regions.filter(r => !picker.ranked || (picker.region_ranks?.[r] && picker.region_ranks[r] <= Number($("top").value)) || availableCountries(r).length > 0)`.
   - Update `drawFilters()`:
     - Read `const term = fold($("region-search")?.value || "");`
     - When `!term`, render `"All regions"` and `availableRegions()` buttons in `#regions`, and when `region` is in `availableRegions()`, show `"All ${region}"` and `availableCountries(region)` in `#countries`.
     - When `term` is non-empty, render matching regions from `availableRegions()` in `#regions` and matching countries across all `availableRegions()` in `#countries` (showing `<span class="filter-empty">No matching region or country</span>` in `#regions` if both are empty, and keeping `#countries.hidden` when no countries match). Clicking a matched country calls `setFilter(c.region, country === c.name ? "" : c.name)`.
   - Update `openAddress()` to validate `region` and `country` against `availableRegions()` and `availableCountries(region)`.
   - Add `$("region-search").addEventListener("input", drawFilters);` and update `$("top").addEventListener("change", ...)` to clear `region`/`country` if no longer in `availableRegions()`/`availableCountries(region)`, call `drawFilters()`, update URL, and run the search.
6. In `tests/test_all.py`:
   - In `test_first_start_has_no_data_yet`, also assert `self.assertIn('id="region-search"', html)`.
   - In `test_country_filter` or `test_search_works_without_hltv`, verify `search.countries(cards)` sets `"rank"` (lowest team rank in that country) and `/api/positions` returns `"ranked"` and `"region_ranks"`.

## Constraints
- Keep `id="regions"` and `id="countries"`, and do not add `id="region"`.
- Never insert `<p class="note">` into `#results`.
- No new dependencies; keep existing search/API behavior intact.

## Acceptance check
`.venv\Scripts\python -m unittest discover -s tests -v`
