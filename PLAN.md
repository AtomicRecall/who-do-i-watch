# PLAN: Put a send-icon submit button inside the search bar

## Goal
Replace the standalone "Find players" text button in `templates/index.html` with a send-icon submit button placed inside `.search`, and remove the obsolete `form > button` styles in `public/style.css`.

## Files
- `templates/index.html`  (edit: replace `<button>Find players</button>` with an icon submit button inside `.search`)
- `public/style.css`  (edit: add `cursor:pointer` to `.search button` and remove unused `form > button` rules)

## Steps
1. In `templates/index.html` (lines 13-14):
   - Remove the `<button>Find players</button>` line after `<div class="search">...</div>`.
   - Inside `<div class="search">`, right after `<input id="q" ...>`, add `<button type="submit" id="send-button" aria-label="Find players" title="Find players">` containing an inline 20x20 send SVG matching `#filters-button`'s icon attributes (`aria-hidden="true" focusable="false" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"` with `<path d="M22 2L11 13"></path><path d="M22 2L15 22L11 13L2 9L22 2Z"></path>`).
2. In `public/style.css`:
   - Line 18: add `cursor:pointer;` to `.search button`.
   - Lines 42-43: remove the `form > button` and `form > button:hover` rules.
   - Line 131 (inside `@media (max-width:760px)`): remove `form > button { flex:1 1 100%; }`, leaving `.spots { grid-template-columns:1fr; }`.

## Constraints
- Edit only `templates/index.html` and `public/style.css`. Do not modify `app.py`, `search.py`, `public/app.js`, or `tests/test_all.py`.
- Keep the existing `#filters-button`, `#active-filter`, and `#q` markup and IDs intact.

## Acceptance check
`.venv\Scripts\python -m unittest discover -s tests -v`
