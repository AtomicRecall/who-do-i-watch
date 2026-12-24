"""Everything that touches the internet: NER0's positions database, HLTV's ranking and HLTV's match list.

HLTV allowed the scraping on one condition: do not overload their servers. This project needs
only two HLTV pages: the team ranking (once a day) and the match list (at most every 10 minutes,
and only while someone is using the site). Every request goes through Web.request.
"""
import json
import os
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

DATA = Path(__file__).with_name("data")
SNAPSHOT = Path(__file__).with_name("snapshot")  # what the public website shows
USER_AGENT = "WhoDoIWatch/1.0 (personal, non-commercial)"
HLTV = "https://www.hltv.org"
TABLEAU = "https://public.tableau.com"
BOOK = "PositionsDatabaseNER0cs"
POSITIONS_PAGE = f"{TABLEAU}/app/profile/harry.richards4213/viz/{BOOK}/{BOOK}"

GAPS = {HLTV: 30, TABLEAU: 10}  # seconds between requests; Tableau's robots.txt asks for 10
FIRST_PAUSE = 15 * 60           # after a refusal; doubles each time
MAX_PAUSE = 6 * 3600
MAX_AGE = {"teams": 24 * 3600, "positions": 24 * 3600, "matches": 10 * 60}


class SourceError(Exception):
    """A source could not be loaded or no longer looks as expected."""


# --- saved files ---

class Files:
    """Small JSON files in data/. Written to a temporary file first, so a crash cannot corrupt them."""

    def __init__(self, folder=DATA):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def read(self, name, default=None):
        try:
            return json.loads((self.folder / f"{name}.json").read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return default

    def write(self, name, value):
        temp = self.folder / f"{name}.{threading.get_ident()}.tmp"
        temp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, self.folder / f"{name}.json")


# --- polite requests ---

class Web:
    """One request at a time, with a minimum gap per site. The log is on disk, so restarts cannot reset it."""

    def __init__(self, files, session=None, clock=time.time, sleep=time.sleep):
        self.files, self.clock, self.sleep = files, clock, sleep
        self.lock = threading.Lock()
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def request(self, method, site, path, **kwargs):
        with self.lock:
            log = self.files.read("requests", {})
            entry = log.setdefault(site, {})
            now = self.clock()
            if entry.get("hold_until", 0) > now:
                raise SourceError(entry.get("reason", "Paused"))
            wait = entry.get("last", 0) + GAPS[site] - now
            if 0 < wait <= GAPS[site]:
                self.sleep(wait)
            entry["last"] = self.clock()
            self.files.write("requests", log)
            name = site.split("//")[1]
            try:
                resp = self.session.request(method, site + path, timeout=40, **kwargs)
            except requests.RequestException as exc:
                self._hold(log, entry, f"Could not reach {name}")
                raise SourceError(entry["reason"]) from exc
            if resp.status_code != 200:
                self._hold(log, entry, f"{name} answered HTTP {resp.status_code}", resp.headers.get("Retry-After"))
                raise SourceError(entry["reason"])
            entry.pop("strikes", None)
            entry.pop("hold_until", None)
            self.files.write("requests", log)
            return resp

    def _hold(self, log, entry, reason, retry_after=None):
        entry["strikes"] = entry.get("strikes", 0) + 1
        pause = min(MAX_PAUSE, FIRST_PAUSE * 2 ** min(entry["strikes"] - 1, 10))
        if str(retry_after or "").isdigit():
            pause = max(pause, int(retry_after))
        entry.update(hold_until=self.clock() + pause, reason=reason)
        self.files.write("requests", log)


# --- HLTV ---

def _text(node):
    return node.get_text(" ", strip=True) if node else ""


def _cdn(img):
    src = img.get("src", "") if img else ""
    return src if src.startswith("https://img-cdn.hltv.org/") else None


def parse_ranking(html):
    """Every ranked team with its logo and lineup. One page holds all the photos the site needs."""
    teams = []
    for box in BeautifulSoup(html, "html.parser").select(".ranked-team"):
        rank = re.search(r"\d+", _text(box.select_one(".position")))
        name = _text(box.select_one(".name"))
        if not rank or not name:
            continue
        players = []
        for link in box.select(".lineup a[href*='/player/']"):
            found = re.fullmatch(r"/player/(\d+)/([^/?#]+)", link["href"])
            if not found:
                continue
            photo, flag = link.select_one("img.playerPicture"), link.select_one("img.flag")
            code = re.search(r"/([A-Z]{2})\.gif", flag["src"]) if flag else None
            full = re.sub(r"\s*'[^']*'\s*", " ", photo.get("title", "")).strip() if photo else ""
            players.append({"id": int(found[1]), "slug": found[2], "name": _text(link.select_one(".nick")),
                            "full_name": full, "photo": _cdn(photo), "flag": code[1].lower() if code else None})
        teams.append({"rank": int(rank[0]), "name": name, "logo": _cdn(box.select_one(".team-logo img")), "players": players})
    if len(teams) < 20:
        raise SourceError("HLTV's ranking page looks different than expected")
    return teams


def parse_matches(html):
    """Live and upcoming matches where both teams are known."""
    soup = BeautifulSoup(html, "html.parser")
    wrappers = soup.select(".match-wrapper[data-match-id]")
    if not wrappers and not soup.select_one(".matches-list, .matches-v4"):
        raise SourceError("HLTV's match list looks different than expected")
    found = {}
    for el in wrappers:
        link = el.select_one("a[href*='/matches/']")
        names = [_text(t) for t in el.select(".match-teamname")]
        if link is None or len(names) != 2 or not all(names):
            continue
        clock = el.select_one(".match-time[data-unix]")
        event = el.select_one("[data-event-headline]")
        if event is None:
            parent = el.find_parent(class_="matches-event-wrapper")
            event = parent.select_one("[data-event-headline]") if parent else None
        entry = {"url": urljoin(HLTV, link["href"]), "teams": names, "live": el.get("live") == "true",
                 "starts_at": int(clock["data-unix"]) // 1000 if clock else None,
                 "event": event["data-event-headline"] if event else ""}
        old = found.get(el["data-match-id"])  # HLTV lists a match in several sections; merge them
        found[el["data-match-id"]] = {k: old[k] or entry[k] for k in entry} if old else entry
    return sorted(found.values(), key=lambda m: (not m["live"], m["starts_at"] or float("inf")))


# --- NER0's positions database on Tableau Public ---

def _find(tree, key):
    """Every value stored under a key, anywhere in a nested response."""
    if isinstance(tree, dict):
        for k, v in tree.items():
            if k == key:
                yield v
            else:
                yield from _find(v, key)
    elif isinstance(tree, list):
        for v in tree:
            yield from _find(v, key)


def split_bootstrap(text):
    """Tableau's first answer is several JSON documents glued together as <length>;<json>."""
    parts = []
    while text:
        size, _, rest = text.partition(";")
        if not size.isdigit():
            raise SourceError("The positions database answered in an unknown format")
        parts.append(json.loads(rest[:int(size)]))
        text = rest[int(size):]
    return parts


def read_table(response, segments):
    """Turn one sheet into {column: [value per player]}. `segments` collects values across responses."""
    for found in _find(response, "dataSegments"):
        segments.update({k: v for k, v in found.items() if v})
    values = {}
    for key in sorted(segments, key=int):
        for column in segments[key]["dataColumns"]:
            values.setdefault(column["dataType"], []).extend(column["dataValues"])
    for panes in _find(response, "paneColumnsData"):
        table = {}
        for column in panes["vizDataColumns"]:
            if not column.get("fieldCaption"):
                continue
            pane = panes["paneColumnsList"][column["paneIndices"][0]]["vizPaneColumns"][column["columnIndices"][0]]
            index = pane.get("aliasIndices") or pane.get("valueIndices") or []
            own = values.get(column["dataType"], [])
            table[column["fieldCaption"]] = [own[i] if i >= 0 else values["cstring"][-i - 1] for i in index]
        if "Name" in table and "SUM(playerID)" in table:
            return table
    raise SourceError("The positions database looks different than expected")


def _date(text):
    try:
        return datetime.strptime(text, "%d/%m/%Y").date().isoformat()
    except (TypeError, ValueError):
        return None


def build_players(tables):
    """Join the CT and T sheets on the HLTV player id."""
    players = {}
    for side, table in tables.items():
        letter = side.upper()
        maps = [c for c in table if re.fullmatch(rf"{letter} (?!Role|Last12)\w+", c)]
        size = len(table["Name"])
        needed = ["Team", "SUM(Age)", "ATTR(Country)", "ATTR(lastUpdate)", f"ATTR({letter} Role)", f"SUM({letter} Last12 Rating)"]
        if not maps or any(len(table.get(c, [])) != size for c in needed + maps):
            raise SourceError(f"The positions database's {letter} sheet looks different than expected")
        for i, pid in enumerate(table["SUM(playerID)"]):
            clean = lambda column: None if table[column][i] == "%null%" else table[column][i]
            p = players.setdefault(int(pid), {
                "id": int(pid), "name": clean("Name"), "team": clean("Team"), "age": clean("SUM(Age)"),
                "country": clean("ATTR(Country)"), "updated": _date(clean("ATTR(lastUpdate)")),
                "roles": {}, "ratings": {}, "positions": {}})
            p["roles"][side] = clean(f"ATTR({letter} Role)")
            p["ratings"][side] = clean(f"SUM({letter} Last12 Rating)")
            for column in maps:
                p["positions"].setdefault(column.split(" ", 1)[1].lower(), {})[side] = clean(column)
    return list(players.values())


def load_positions(web):
    root = f"/vizql/w/{BOOK}/v/{BOOK}"
    start = web.request("POST", TABLEAU, f"{root}/startSession/viewing",
                        params={":embed": "y", ":showVizHome": "no", ":redirect": "auth"})
    config = start.json()
    headers = {"Accept": "text/javascript", "X-Tsi-Active-Tab": config["sheetId"],
               "global-session-header": start.headers.get("global-session-header", "")}
    size = '{"w":1200,"h":800}'
    boot = web.request("POST", TABLEAU, f"{root}/bootstrapSession/sessions/{config['sessionid']}", headers=headers, data={
        "sheet_id": config["sheetId"], "showParams": config["showParams"], "stickySessionKey": json.dumps(config["stickySessionKey"]),
        "worksheetPortSize": size, "dashboardPortSize": size, "clientDimension": size, "isBrowserRendering": "true",
        "browserRenderingThreshold": "100", "clientRenderPixelLimit": "16000000", "renderMapsClientSide": "true",
        "devicePixelRatio": "1", "navType": "Reload", "navSrc": "Boot", "filterTileSize": "200", "locale": "en_US",
        "language": "en", "keychain_version": "1", ":session_feature_flags": "{}"})
    parts = split_bootstrap(boot.content.decode("utf-8"))
    tabs = {t["storyPointCaption"]: t["storyPointId"] for items in _find(parts, "storypointNavItems") for t in items}
    segments, tables = {}, {}
    for found in _find(parts, "dataSegments"):
        segments.update({k: v for k, v in found.items() if v})
    for side, caption in (("ct", "CT Roles"), ("t", "T Roles")):
        if caption not in tabs:
            raise SourceError(f"The positions database has no '{caption}' tab any more")
        form = {"storyboard": parts[0]["sheetName"], "storyPointId": str(tabs[caption]),
                "shouldAutoCapture": "false", "shouldAutoRevert": "true"}
        answer = web.request("POST", TABLEAU, f"{root}/sessions/{config['sessionid']}/commands/tabdoc/set-active-story-point",
                             headers=headers, files={k: (None, v) for k, v in form.items()})
        tables[side] = read_table(json.loads(answer.content.decode("utf-8")), segments)
    players = build_players(tables)
    if len(players) < 50:
        raise SourceError(f"The positions database only returned {len(players)} players")
    return {"published": (config.get("workbookLastPublishedAt") or "")[:10], "players": players}


def upcoming(matches, saved_at, now):
    """Matches that are still true. None means the list is too old to say anything."""
    age = now - (saved_at or 0)
    if matches is None or age > 24 * 3600:
        return None
    if age <= 2 * MAX_AGE["matches"]:
        return matches
    return [m for m in matches if not m["live"] and (m["starts_at"] or 0) > now]


# --- the public website ---

class Snapshot:
    """Read-only copy for the public website. It never contacts HLTV or Tableau, however many people visit."""
    errors = {}

    def __init__(self, folder=SNAPSHOT):
        self.saved = {}
        for name in ("positions", "teams", "matches"):
            path = Path(folder) / f"{name}.json"
            self.saved[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def get(self, name):
        saved = self.saved[name]
        return (saved["data"], saved["at"]) if saved else (None, None)

    def refresh_soon(self):
        pass


def save_snapshot(library, folder=SNAPSHOT):
    """Copy only what the cards need: the players, and the teams they play for."""
    saved = {name: library.get(name) for name in ("positions", "teams", "matches")}
    if not saved["positions"][0] or not saved["teams"][0]:
        raise SystemExit("There is no complete data to publish yet.")
    players = saved["positions"][0]["players"]
    ids, names = {p["id"] for p in players}, {p["team"].lower() for p in players}
    teams = []
    for team in saved["teams"][0]:
        lineup = [p for p in team["players"] if p["id"] in ids]
        if lineup or team["name"].lower() in names:
            teams.append({**team, "players": lineup})
    saved["teams"] = (teams, saved["teams"][1])
    files = Files(folder)
    for name, (data, at) in saved.items():
        if data is not None:
            files.write(name, {"at": at, "data": data})
    return len(players)


# --- keeping the copies fresh ---

class Library:
    """Serves the saved copies right away and refreshes old ones in the background."""

    def __init__(self, files=None, web=None, clock=time.time):
        self.files = files or Files()
        self.web = web or Web(self.files)
        self.clock = clock
        self.busy = threading.Lock()
        self.errors = {}
        self.loaders = {
            "teams": lambda: parse_ranking(self.web.request("GET", HLTV, "/ranking/teams").text),
            "positions": lambda: load_positions(self.web),
            "matches": lambda: parse_matches(self.web.request("GET", HLTV, "/matches").text),
        }

    def get(self, name):
        saved = self.files.read(name)
        return (saved["data"], saved["at"]) if saved else (None, None)

    def stale(self):
        """What needs loading now. After a failure a source rests, so page views cannot hammer it."""
        failed, now = self.files.read("failed", {}), self.clock()
        return [n for n in self.loaders
                if now - (self.get(n)[1] or 0) > MAX_AGE[n] and now - failed.get(n, 0) > FIRST_PAUSE]

    def refresh(self):
        """Load whatever is old. A failure keeps the previous copy."""
        if not self.busy.acquire(blocking=False):
            return
        try:
            for name in self.stale():
                try:
                    self.files.write(name, {"at": self.clock(), "data": self.loaders[name]()})
                    self.errors.pop(name, None)
                except SourceError as exc:
                    self._failed(name, str(exc))
                except (KeyError, IndexError, TypeError, ValueError) as exc:
                    self._failed(name, f"Could not read the {name} data ({type(exc).__name__})")
        finally:
            self.busy.release()

    def _failed(self, name, reason):
        self.errors[name] = reason
        self.files.write("failed", {**self.files.read("failed", {}), name: self.clock()})

    def refresh_soon(self):
        if not self.busy.locked() and self.stale():
            threading.Thread(target=self.refresh, daemon=True).start()
