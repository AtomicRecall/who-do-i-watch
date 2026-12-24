"""Who do I watch? A website that finds the pros who play your position.

`python app.py` keeps its own data fresh. The public website imports `app` and only shows snapshot/.
"""
import os
import time

from flask import Flask, jsonify, render_template, request

import search
import sources

app = Flask(__name__, static_folder="public", static_url_path="")  # Vercel serves public/ itself
app.json.sort_keys = False
library = sources.Snapshot()


def cards():
    library.refresh_soon()
    positions, _ = library.get("positions")
    teams, _ = library.get("teams")
    matches = sources.upcoming(*library.get("matches"), time.time())
    return search.join(positions["players"], teams, matches) if positions else None


@app.get("/")
def home():
    return render_template("index.html", source=sources.POSITIONS_PAGE)


@app.get("/api/positions")
def positions():
    """The position picker, plus how fresh the data is."""
    found = cards()
    saved, _ = library.get("positions")
    maps = search.layout(found) if found else {}
    ranked = any(c["rank"] for c in (found or []))
    region_ranks = {r: min((c["rank"] for c in (found or []) if c["region"] == r and c["rank"]), default=None)
                    for r in search.regions(found or [])}
    return jsonify(
        ready=found is not None, published=saved["published"] if saved else None, players=len(found or []),
        hltv_at=library.get("teams")[1], matches=sources.upcoming(*library.get("matches"), time.time()) is not None,
        problems=list(library.errors.values()), regions=search.regions(found or []), countries=search.countries(found or []),
        ranked=ranked, region_ranks=region_ranks,
        maps=[{"key": m, "name": search.MAPS.get(m, m.title()), "words": [w for w, key in search.MAP_WORDS.items() if key == m],
               **{s: [{"name": p, "what": search.describe(m, s, p)[0]} for p in maps[m][s]] for s in ("ct", "t")}} for m in maps])


@app.get("/api/search")
def find():
    found = cards()
    if found is None:
        return jsonify(ready=False, groups=[], answer=None, asked=None)
    top = request.args.get("top", 30, type=int)
    region = request.args.get("region")
    region = region if region in search.regions(found) else None
    country = request.args.get("country")
    known = {search.fold(c["name"]): c["name"] for cs in search.countries(found).values() for c in cs}
    country = known.get(search.fold(country)) if country else None
    return jsonify(ready=True, **search.search(request.args.get("q", "")[:100], found, top if top in (5, 10, 20, 30) else 30,
                                               region, country))


if __name__ == "__main__":
    library = sources.Library()
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5001)), threaded=True)
