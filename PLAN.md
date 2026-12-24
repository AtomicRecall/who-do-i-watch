# PLAN: Live-update player cards while typing

## Goal
Live-update `#results` in `public/app.js` as the user types in `#q` after a brief debounce, without flashing/clearing existing cards on incomplete words, moving the cursor/scroll, or polluting browser history.

## Files
- `public/app.js`  (edit: live debounced search in `#q` `input`, `run()`, `openAddress()`, `ask()`, `load()`, and `popstate`)

## Steps
1. At line 6 of `public/app.js`, add module state `liveTimer = 0`, `inflight = null`, and `lastRendered = ""`.
2. Update `run(q, {live = false} = {})` (lines 98-120):
   - Call `clearTimeout(liveTimer); liveTimer = 0; inflight?.abort(); inflight = null;` at entry and increment `asked`.
   - Set `$("q").value = q` only if `$("q").value !== q` so typing cursor/selection is preserved.
   - Remove the early `$("results").classList.remove("lineup");` before `fetch` (`show(data)` handles it).
   - If `!q.trim()`: clear `$("results")`, remove `"lineup"` from `$("results")`, hide `$("picker")`, set `lastRendered = ""`, set `document.title = "Who do I watch?"`, and if `live` call `history.replaceState(null, "", address(""))`, then return.
   - Create `const controller = new AbortController(); inflight = controller;` and pass `{signal: controller.signal}` to `fetch(...)`.
   - After `if (mine !== asked || !data.ready) return;`:
     - If `live && !data.groups.length`, return early without clearing existing `#results` or changing `document.title`/URL.
     - Compute `const map = picker?.maps.some(m => m.key === data.asked.map) ? data.asked.map : typedMap(q);`, hide `$("picker")` if `!map`, else set `chosenMap = map` and call `drawPicker(data.groups.length === 1 ? data.groups[0] : null)`.
     - Compute `const key = JSON.stringify([Boolean(data.asked.player), data.groups]);`. Only set `lastRendered = key` and call `show(data)` when `!live || key !== lastRendered`.
     - Update `document.title = q.trim() ? `${q.trim()} · Who do I watch?` : "Who do I watch?";` and if `live`, call `history.replaceState(null, "", address(q.trim()))`.
   - In `catch (err)`: return early if `err?.name === "AbortError"`; otherwise if `mine === asked && !live`, clear `$("results")`, remove `"lineup"`, and reset `lastRendered = ""`.
   - In `finally`: `if (inflight === controller) inflight = null;`.
3. Update `openAddress(initial = false)` (lines 169-177), `load()` (line 257), and `popstate` (line 263):
   - In `openAddress(initial = false)`: if `initial && $("q").value.trim() && !parts.get("q")`, call `run($("q").value, {live: true})`; otherwise `run(parts.get("q") || "")`.
   - In `load()`: call `openAddress(true);`.
   - Change line 263 to `window.addEventListener("popstate", () => openAddress());` so the event object is not passed as `initial`.
4. Update `ask(q)` (lines 179-183) to compute `const next = address(q);` and only call `history.pushState(null, "", next)` when `next !== location.pathname + location.search`.
5. Update the `$("q")` `input` listener (lines 207-212):
   - Keep the immediate `typedMap(q)` picker toggle/draw.
   - Call `clearTimeout(liveTimer); liveTimer = 0; inflight?.abort(); inflight = null;`.
   - If `!picker`, return.
   - If `!q.trim()`, call `run("", {live: true})` immediately and return.
   - If `q.trim().length < 2`, return without firing a request or clearing current cards.
   - Otherwise set `liveTimer = setTimeout(() => run($("q").value, {live: true}), 250);`.

## Constraints
- Edit only `public/app.js`. Do not modify `search.py`, `app.py`, `templates/index.html`, `public/style.css`, or `tests/test_all.py`.
- Keep plain ES modules/vanilla JS style consistent with `public/app.js`; no new dependencies or runtime `<p class="note">` messages in `#results`.

## Acceptance check
`.venv\Scripts\python -m unittest discover -s tests -v`
