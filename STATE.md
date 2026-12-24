# State

## Built
- Search by position nickname, role, player, team, and "top N" teams, with a Teams filter.
- Player cards with photo (initial shown if it cannot load), team logo and rank.
- Local app that refreshes its own data; public Vercel site served from `snapshot/`; `publish.py` updates it.
- Tests in `tests/test_all.py`.

## In progress (uncommitted on main)
- Region filter by player's country (`search.py`, `app.py`, `templates/index.html`, README), with other-region players kept in each group's `others`.
- `PORT` env var for the local app.
- Related changes in `public/app.js`, `public/style.css` and `tests/test_all.py` (contents not reviewed; README suggests clicking a player shows their whole team: unverified).
- Whether the tests pass with these changes: unverified.

## Done log
Sticky footer, remove loading note, filters icon: footer stays at bottom (`body` flex column + `main flex:1`), initial `Loading player positions…` note removed, "Filters" button text replaced with inline SVG icon with `aria-label`/`title`. All 22 tests pass.
Removed every runtime `<p class="note">` insertion from `#results` in `public/app.js`. All 22 tests pass.
(local model: append finished tasks)
