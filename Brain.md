# Brain (read first; keep short)

"Who do I watch?" is a local Flask website: type a CS2 position ("mirage a anchor") and get cards for the pros who play it. Python 3.12 (Flask, requests, beautifulsoup4) with plain HTML/CSS/JS on the front. Run `.venv\Scripts\python app.py` and open http://127.0.0.1:5001 (the `PORT` env var overrides the port). A public copy runs on Vercel from the saved data in `snapshot/`. Read CLAUDE.md for the full rules.

## File map
- `app.py`: Flask pages and JSON (`/`, `/api/positions`, `/api/search`).
- `search.py`: reads the question and builds the answer; `POSITIONS` (nicknames, explanations), `REGIONS`, `join`, `search`.
- `sources.py`: the only code that uses the internet. `Web` enforces limits, `Library` keeps copies in `data/` (ignored), `Snapshot` serves `snapshot/`.
- `publish.py`: refreshes data and writes `snapshot/`.
- `templates/index.html`, `public/app.js`, `public/style.css`: the page; `app.js` draws the cards.
- `snapshot/`: `positions.json`, `teams.json`, `matches.json` (what the public website shows).
- `tests/test_all.py`: all tests (unittest).

## Commands
- Setup: `python -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt`
- Run: `.venv\Scripts\python app.py`
- Check: `.venv\Scripts\python -m unittest discover -s tests -v`
- Update public data (uses the internet): `.venv\Scripts\python publish.py`, then commit and push.

## Rules
- Only `sources.py` touches the network. The public website (`sources.Snapshot`) must never contact HLTV or Tableau.
- HLTV limits: 30s between requests, ranking once a day, match list at most every 10 minutes and only while the site is in use. On refusal pause 15 minutes and double. Never bypass bot protection, never request `/stats`.
- Positions come from NER0's Positions Database (Tableau Public, 10s between requests). Always credit it on the page.
- Never invent a position; if data is missing, say so.
- Players are joined on the HLTV player id. HLTV decides the current team.
- A player's region follows their country, not the team's base.
- Tests never touch the network.

## Recent changes
Filters button, map-only picker, no answer line: form now wraps input in `.search` with a Filters toggle revealing Teams/Region dropdowns; the answer line is removed; picker shows only when the search box names a map; `app.py` positions adds `words` per map. (templates/index.html, public/app.js, public/style.css, app.py)
Sticky footer, remove loading note, filters icon: footer stays at bottom (`body` flex column + `main flex:1`), initial `Loading player positions…` note removed, "Filters" button text replaced with inline SVG icon with `aria-label`/`title`. All 22 tests pass.
Removed every runtime `<p class="note">` insertion from `#results` in `public/app.js` (`show()`, `run()`, `load()`); the empty-search and error branches now call `replaceChildren()` with no note. All 22 tests pass.
Filters button border, region/country drill-down with flags: Filters button has its own border; Region is now chips (region flags) that expand to country chips with flags; `/api/positions` returns `countries`, `/api/search` accepts `country`; tests cover country filtering and the countries list. (templates/index.html, public/app.js, public/style.css, search.py, app.py, tests/test_all.py, README.md)
Bounded region finder with country search box: Region and Teams filters wrapped in `.filter-box`; Region finder adds `#region-search` and scrollable `.region-list`; `countries()` includes each country's minimum team `rank`; `/api/positions` returns `ranked` and `region_ranks`; regions/countries with no players in the selected `top` filter are hidden, and invalid selections clear when `#top` changes. All 23 tests pass. (search.py, app.py, templates/index.html, public/style.css, public/app.js, tests/test_all.py)
(local model: append one line per completed task here)
Removed the Teams (`#top`) filter so every team is included by default; Region finder now isolates the clicked region/country and `#region-search` only searches inside the clicked list. All 23 tests pass. (templates/index.html, public/style.css, public/app.js, app.py, search.py, tests/test_all.py)
Fixed `drawFilters()` in `public/app.js` to spread `visibleCountries.map(countryButton)` into `countries.replaceChildren(...)` instead of passing an array that rendered as `[object HTMLButtonElement]`.
Clicking a country keeps it selected and the active country/region is shown inside the search box (#active-filter) even with filters closed; clicking it clears the filter. (public/app.js, templates/index.html, public/style.css)
The search-box filter label now shows only flags (country's, or the region's first two); the name is in its tooltip. (public/app.js)
Live-update `#results` while typing in `#q` after a 250ms debounce without clearing existing cards on incomplete words, moving the cursor/scroll, or polluting history: `run(q, {live})` aborts inflight requests, guards the cursor with `$("q").value !== q`, keeps prior cards when a live search returns no groups, renders only when the rendered key changes, and uses `replaceState` for live updates; `openAddress(initial)` resumes a typed query on first load; `ask()` only pushes state when the address changes; `#q` `input` debounces and short-circuit returns for empty/short queries. All 23 tests pass. (public/app.js)
Replaced the standalone "Find players" button with a send-icon submit button inside `.search` (templates/index.html), added `cursor:pointer` to `.search button`, removed `form > button` rules (incl. the mobile `flex:1 1 100%` override) from public/style.css. All 23 tests pass.
