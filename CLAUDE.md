# Who do I watch?
Local Flask website: type a CS2 position ("mirage a anchor") and get cards for the pros who play it.

- Setup: `python -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt`
- Run: `.venv\Scripts\python app.py` then open http://127.0.0.1:5001
- Check: `.venv\Scripts\python -m unittest discover -s tests -v`

## Files
- `sources.py`: the only code that uses the internet. `Web` enforces the limits, `Library` keeps saved copies in `data/`.
- `search.py`: reads the question and builds the answer. `POSITIONS` holds nicknames and explanations.
- `app.py`: pages and JSON. `public/app.js` draws the cards.

- `publish.py`: refreshes the data and writes `snapshot/`, which is all the public website uses.

## Public website
Vercel runs `app.py` by importing `app`, so it uses `sources.Snapshot`. It must never contact HLTV or Tableau: many visitors would mean many scrapers. To update it: `.venv\Scripts\python publish.py`, commit, push, deploy.

## Rules
- HLTV's condition is not to overload their servers: 30s between requests, ranking once a day, match list at most every 10 minutes and only while the site is in use. On a refusal, pause 15 minutes and double. Never bypass bot protection, never request `/stats`.
- Positions come from NER0's Positions Database on Tableau Public (10s between requests, as robots.txt asks). Always credit it on the page.
- Never invent a position. If the data is missing, say so.
- Players are joined on the HLTV player id. HLTV decides the current team.
- Tests never touch the network.
