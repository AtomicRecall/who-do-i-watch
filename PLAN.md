# PLAN: Keep the picked country selected and show it in the search box

## Goal
Clicking a country keeps it selected in the filters. The active country (or region) is shown inside the search box even when the filters are closed, and clicking it clears the filter.

## Files
- public/app.js  (edit: `drawFilters()`, one new click listener)
- templates/index.html  (edit: the `.search` div)
- public/style.css  (edit: add rules after the `#q::placeholder` rule)

## Steps
1. In `public/app.js`, inside `drawFilters()`, the country objects in `picker.countries` have no `region` field, so `c.region` is undefined. Just above `const countryButton`, add:
   `const regionOf = c => picker.regions.find(r => (picker.countries[r] || []).some(x => x.name === c.name));`
   and in `countryButton` change `setFilter(c.region, ...)` to `setFilter(regionOf(c), ...)`.
2. In `templates/index.html`, inside `<div class="search">`, between the `</button>` of `#filters-button` and `<input id="q" ...>`, add:
   `<button type="button" id="active-filter" class="active-filter" hidden></button>`
3. In `public/app.js`, at the very start of `drawFilters()`, add:
   ```js
   const active = $("active-filter"), label = country || region;
   const code = country ? (picker.countries[region] || []).find(c => c.name === country)?.flag : null;
   active.hidden = !label;
   active.replaceChildren(...(label ? [flag(code), el("span", {}, label), el("span", {"aria-hidden": "true"}, "×")].filter(Boolean) : []));
   active.title = label ? `Remove filter: ${label}` : "";
   active.setAttribute("aria-label", active.title);
   ```
4. In `public/app.js`, next to the `$("filters-button")` click listener, add:
   `$("active-filter").addEventListener("click", () => setFilter("", ""));`
5. In `public/style.css`, after the `#q::placeholder` rule, add:
   `.search .active-filter { display:inline-flex; align-items:center; gap:6px; align-self:center; min-height:36px; max-width:45%; margin-left:4px; padding:0 10px; font-size:14px; color:var(--text); white-space:nowrap; cursor:pointer; }`
   `.active-filter span:not([aria-hidden]) { overflow:hidden; text-overflow:ellipsis; }`
6. Append one line to `Brain.md` "Recent changes" describing the fix and the search-box label.

## Constraints
- Do not change `search.py`, `app.py`, `sources.py` or `snapshot/`.
- No new dependencies; keep the existing code style; text goes in through `el`, never as HTML.

## Acceptance check
`.venv\Scripts\python -m unittest discover -s tests -v`
