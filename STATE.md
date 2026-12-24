# State

## Built
- Search by position nickname, role, player, team, and "top N" teams; Region/Country filters (no Teams filter — every team included by default).
- Player cards with photo (initial shown if it cannot load), team logo and rank.
- Local app that refreshes its own data; public Vercel site served from `snapshot/`; `publish.py` updates it.
- Tests in `tests/test_all.py`.

## In progress (uncommitted on main)
- `PORT` env var for the local app.

## Done log
Sticky footer, remove loading note, filters icon: footer stays at bottom (`body` flex column + `main flex:1`), initial `Loading player positions…` note removed, "Filters" button text replaced with inline SVG icon with `aria-label`/`title`. All 22 tests pass.
Removed every runtime `<p class="note">` insertion from `#results` in `public/app.js` (`show()`, `run()`, `load()`); the empty-search and error branches now call `replaceChildren()` with no note. All 22 tests pass.
Filters button border, region/country drill-down with flags: Filters button has its own border; Region is now chips (region flags) that expand to country chips with flags; `/api/positions` returns `countries`, `/api/search` accepts `country`; tests cover country filtering and the countries list. (templates/index.html, public/app.js, public/style.css, search.py, app.py, tests/test_all.py, README.md)
Bounded region finder with country search box: Region and Teams filters wrapped in `.filter-box`; Region finder adds `#region-search` and scrollable `.region-list`; `countries()` includes each country's minimum team `rank`; `/api/positions` returns `ranked` and `region_ranks`; regions/countries with no players in the selected `top` filter are hidden, and invalid selections clear when `#top` changes. All 23 tests pass. (search.py, app.py, templates/index.html, public/style.css, public/app.js, tests/test_all.py)
Removed the Teams filter and isolated clicked region/country options: `#top` select and its rank gating are gone from UI and backend, every team is included by default, clicking a region/country leaves only that option, and `#region-search` searches inside the clicked list. All 23 tests pass. (templates/index.html, public/style.css, public/app.js, app.py, search.py, tests/test_all.py)
Clicked country stays selected; active country/region shown in the search box (#active-filter) even with filters closed, clicking it clears the filter. All 23 tests pass. (public/app.js, templates/index.html, public/style.css)
Live-update `#results` while typing in `#q` after a 250ms debounce without clearing existing cards on incomplete words, moving the cursor/scroll, or polluting history: `run(q, {live})` aborts inflight requests, guards the cursor with `$("q").value !== q`, keeps prior cards when a live search returns no groups, renders only when the rendered key changes, and uses `replaceState` for live updates; `openAddress(initial)` resumes a typed query on first load; `ask()` only pushes state when the address changes; `#q` `input` debounces and short-circuits for empty/short queries. All 23 tests pass. (public/app.js)
Send-icon submit button inside `.search`: removed the standalone "Find players" button from templates/index.html and added `<button type="submit" id="send-button">` with a 20x20 send SVG right after `#q`; added `cursor:pointer` to `.search button` and removed the `form > button`/`hover` rules and the mobile `form > button { flex:1 1 100%; }` override from public/style.css. All 23 tests pass.
