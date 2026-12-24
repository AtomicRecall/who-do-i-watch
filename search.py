"""Understands a typed position ("mirage a anchor") and finds the players who play it."""
import difflib
import re
import unicodedata

MAPS = {"mirage": "Mirage", "dust2": "Dust2", "inferno": "Inferno", "nuke": "Nuke", "ancient": "Ancient",
        "anubis": "Anubis", "cache": "Cache", "overpass": "Overpass", "train": "Train", "vertigo": "Vertigo"}
MAP_WORDS = {"dust 2": "dust2", "dust ii": "dust2", "dust": "dust2", "d2": "dust2", "inf": "inferno", "infer": "inferno",
             "anc": "ancient", "ovp": "overpass", "mrg": "mirage", **{m: m for m in MAPS}}
SIDE_WORDS = {"ct side": "ct", "ct sided": "ct", "counter terrorists": "ct", "counter terrorist": "ct", "defense": "ct",
              "defence": "ct", "defending": "ct", "ct": "ct", "t side": "t", "t sided": "t", "terrorists": "t",
              "terrorist": "t", "attack": "t", "attacking": "t", "t": "t"}
TEAM_WORDS = {"navi": "natus vincere", "nip": "ninjas in pyjamas", "mongolz": "the mongolz", "vita": "vitality",
              "100t": "100 thieves", "ef": "eternal fire", "bb": "betboom", "pari": "parivision", "gl": "gamerlegion"}
FILLER = set("""who whos do does i me should to watch watching play plays playing played player players pro pros best top good
the an of on in for at is are as and current currently tier 1 tier1 cs2 cs position positions role roles spot side site
what which find show learn from that""".split())
ROLE_WORDS = {"anchor": ("ct", "Anchor"), "rotator": ("ct", "Rotator"), "rotate": ("ct", "Rotator"),
              "lurker": ("t", "Lurker"), "lurk": ("t", "Lurker"), "spacetaker": ("t", "Spacetaker"),
              "space taker": ("t", "Spacetaker"), "entry": ("t", "Spacetaker"), "entry fragger": ("t", "Spacetaker")}
ROLE_WORDS |= {f"{word}s": role for word, role in ROLE_WORDS.items()}

# Position names come from the database. This table adds what people call them and a line of explanation:
# {map: {side: {position: (explanation, [other names])}}}
AWP = ("Has the AWP and holds or opens the longest angles.", ["awp", "awper", "sniper", "op"])
POSITIONS = {
    "mirage": {
        "ct": {"A Anchor": ("Stays on the A site and holds it against ramp and palace.", ["a", "a site", "a anchor", "stairs", "ticket", "triple"]),
               "B Anchor": ("Stays on the B site and holds it against apartments.", ["b", "b site", "b anchor", "van", "bench"]),
               "A Connector": ("Plays connector and jungle, between mid and the A site.", ["a connector", "connector", "con", "conn", "jungle", "mid"]),
               "B Short": ("Plays short, between mid and the B site.", ["b short", "short", "catwalk", "cat", "mid"])},
        "t": {"A Extremity": ("Works the far A edge of the map, around palace and ramp.", ["a", "a extremity", "a lurk", "a lurker", "palace", "ramp", "a ramp"]),
              "B Extremity": ("Works the far B edge of the map, around apartments.", ["b", "b extremity", "b lurk", "b lurker", "apps", "apartments", "b apps", "b apartments"]),
              "Mid Brawl": ("Fights for mid control.", ["mid brawl", "mid", "middle", "top mid"]),
              "Roamer": ("Has no fixed spot and moves to where the round needs help.", ["roamer", "roam"])}},
    "dust2": {
        "ct": {"Long": ("Holds long A.", ["long", "a long", "a", "a site", "a anchor"]),
               "CT": ("Plays from CT spawn and helps the A site.", ["ct spawn", "a", "a site", "a anchor"]),
               "Middle": ("Watches mid and helps both sites.", ["middle", "mid"]),
               "B Anchor": ("Stays on the B site and holds it against tunnels.", ["b", "b site", "b anchor"])},
        "t": {"Long": ("Takes long A control.", ["long", "a long", "a"]),
              "Lower B": ("Plays lower tunnels, between mid and B.", ["lower b", "lower", "lower tunnels", "lower tuns", "b"]),
              "Upper B": ("Plays upper tunnels, on the way to the B site.", ["upper b", "upper", "upper tunnels", "upper tuns", "tunnels", "b tunnels", "b"]),
              "Middle": ("Takes mid control.", ["middle", "mid", "top mid"])}},
    "inferno": {
        "ct": {"Pit": ("Holds the A site from the pit side.", ["pit", "a", "a site", "a anchor"]),
               "A Rifle": ("The second rifle on the A side.", ["a rifle", "a rifler", "a", "a site", "a support"]),
               "B Support": ("Backs up the banana player and helps hold the B site.", ["b support", "b", "b site", "b anchor"]),
               "B Aggressor": ("Fights for banana early in the round.", ["b aggressor", "banana", "nana", "b", "b site"])},
        "t": {"Apps": ("Plays through apartments towards A.", ["apps", "apartments", "a apps", "a"]),
              "Banana": ("Takes banana control.", ["banana", "nana", "b"]),
              "Middle": ("Plays mid, towards the A site.", ["middle", "mid", "second mid"]),
              "Roamer": ("Has no fixed spot and moves to where the round needs help.", ["roamer", "roam"])}},
    "nuke": {
        "ct": {"Floor": ("Plays on the floor of the A site.", ["floor", "a floor", "a", "a site", "a anchor"]),
               "Door": ("Covers the doors into the A site.", ["door", "doors", "a door", "a", "a site"]),
               "Ramp": ("Holds ramp, the way down to the B site.", ["ramp", "b", "b site", "b anchor"]),
               "Outside": ("Holds the yard.", ["outside", "yard"])},
        "t": {"Lobby": ("Works from lobby, putting pressure on the A site.", ["lobby", "hut", "squeaky", "a"]),
              "Outside": ("Takes control of the yard.", ["outside", "yard", "secret"]),
              "Silo": ("Plays around silo and the roof.", ["silo", "roof"]),
              "Support": ("Backs up the first player in with utility and trades.", ["support"])}},
    "ancient": {
        "ct": {"A Anchor": ("Stays on the A site and holds it.", ["a", "a site", "a anchor"]),
               "B Anchor": ("Stays on the B site and holds it.", ["b", "b site", "b anchor"]),
               "B Cave": ("Plays cave, between mid and the B site.", ["b cave", "cave", "b"]),
               "Middle": ("Fights for mid.", ["middle", "mid"])},
        "t": {"A Extremity": ("Works the far A edge of the map.", ["a", "a extremity", "a lurk", "a lurker", "a main"]),
              "B Extremity": ("Works the far B edge of the map.", ["b", "b extremity", "b lurk", "b lurker", "b ramp", "b main"]),
              "B Cave": ("Plays cave, between mid and the B site.", ["b cave", "cave", "b"]),
              "Mid": ("Takes mid control.", ["mid", "middle", "top mid"])}},
    "anubis": {
        "ct": {"A Anchor": ("Stays on the A site and holds it.", ["a", "a site", "a anchor"]),
               "B Anchor": ("Stays on the B site and holds it.", ["b", "b site", "b anchor"]),
               "B Connector": ("Plays connector, between mid and the B site.", ["b connector", "connector", "con", "conn"]),
               "Middle": ("Fights for mid.", ["middle", "mid"])},
        "t": {"A Extremity": ("Works the far A edge of the map.", ["a", "a extremity", "a lurk", "a lurker", "a main"]),
              "B Extremity": ("Works the far B edge of the map.", ["b", "b extremity", "b lurk", "b lurker", "b main"]),
              "Canals": ("Plays canals.", ["canals", "canal", "water"]),
              "Middle": ("Takes mid control.", ["middle", "mid", "top mid"])}},
    "cache": {
        "ct": {"A Anchor": ("Stays on the A site and holds it.", ["a", "a site", "a anchor"]),
               "B Anchor": ("Stays on the B site and holds it.", ["b", "b site", "b anchor"]),
               "Highway": ("Plays highway, between mid and the A site.", ["highway", "mid"]),
               "Vent": ("Plays vent, between mid and the B site.", ["vent", "vents", "mid"])},
        "t": {"A Extremity": ("Works the far A edge of the map.", ["a", "a extremity", "a lurk", "a lurker", "a main"]),
              "B Extremity": ("Works the far B edge of the map.", ["b", "b extremity", "b lurk", "b lurker", "b main"]),
              "Middle": ("Takes mid control.", ["middle", "mid"]),
              "Roamer": ("Has no fixed spot and moves to where the round needs help.", ["roamer", "roam"])}},
}
SIDE_NAMES = {"ct": "CT", "t": "T"}

# A player's region follows from their country, not from where their team is based.
REGIONS = {
    "Europe": """albania, andorra, austria, belgium, bosnia and herzegovina, bulgaria, croatia, cyprus, czech republic, czechia, denmark, estonia,
        finland, france, germany, greece, hungary, iceland, ireland, israel, italy, kosovo, latvia, lithuania, luxembourg, malta, moldova,
        montenegro, netherlands, north macedonia, norway, poland, portugal, romania, serbia, slovakia, slovenia, spain, sweden, switzerland,
        turkey, turkiye, ukraine, united kingdom""",
    "CIS": "armenia, azerbaijan, belarus, georgia, kazakhstan, kyrgyzstan, russia, tajikistan, turkmenistan, uzbekistan",
    "North America": "canada, costa rica, cuba, dominican republic, el salvador, guatemala, honduras, mexico, nicaragua, panama, puerto rico, united states",
    "South America": "argentina, bolivia, brazil, chile, colombia, ecuador, paraguay, peru, uruguay, venezuela",
    "Asia": """bangladesh, cambodia, china, hong kong, india, indonesia, iran, iraq, japan, jordan, kuwait, laos, lebanon, macau, malaysia, mongolia,
        myanmar, nepal, pakistan, philippines, qatar, saudi arabia, singapore, south korea, sri lanka, syria, taiwan, thailand,
        united arab emirates, vietnam""",
    "Oceania": "australia, fiji, new zealand",
    "Africa": "algeria, egypt, kenya, morocco, namibia, nigeria, reunion, south africa, tunisia, zimbabwe",
}
REGION_OF = {country.strip(): region for region, countries in REGIONS.items() for country in countries.split(",")}


def fold(text):
    """Lower case, plain letters, single spaces: 'Türkiye!' -> 'turkiye'."""
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def describe(map_key, side, position):
    if position == "AWPer":
        return AWP
    return POSITIONS.get(map_key, {}).get(side, {}).get(position, ("", [fold(position)]))


def plural(position):
    """How a sentence names the people in a position."""
    if position == "AWPer":
        return "AWPers"
    if m := re.fullmatch(r"([AB]) Anchor", position):
        return f"{m[1]}-site anchors"
    return f"{position} players"


# --- the database, joined with HLTV ---

def join(positions, teams, matches):
    """One list of player cards. HLTV decides who plays where today; the database decides the positions."""
    on_hltv, by_team, next_match = {}, {}, {}
    for team in teams or []:
        by_team[fold(team["name"])] = team
        for p in team["players"]:
            on_hltv.setdefault(p["id"], (p, team))
    for match in matches or []:
        for i, name in enumerate(match["teams"]):
            next_match.setdefault(fold(name), {"opponent": match["teams"][1 - i], **{k: match[k] for k in ("url", "live", "starts_at", "event")}})
    cards = []
    for p in positions:
        person, team = on_hltv.get(p["id"], (None, None))
        listed = team is not None
        team = team or by_team.get(fold(p["team"])) or {"name": p["team"], "rank": None, "logo": None}
        person = person or {}
        cards.append({
            **p, "team": team["name"], "rank": team["rank"], "logo": team["logo"],
            "in_lineup": listed or not teams,
            "region": REGION_OF.get(fold(p["country"]), "Other"),
            "old_team": p["team"] if fold(p["team"]) != fold(team["name"]) else None,
            "full_name": person.get("full_name"), "photo": person.get("photo"), "flag": person.get("flag"),
            "url": f"https://www.hltv.org/player/{p['id']}/{person.get('slug') or fold(p['name']).replace(' ', '-') or 'player'}",
            "match": next_match.get(fold(team["name"]))})
    return cards


def regions(cards):
    """The regions that have players, in a fixed order."""
    present = {c["region"] for c in cards}
    return [r for r in [*REGIONS, "Other"] if r in present]


def countries(cards):
    """{region: [{"name", "flag", "players", "rank"}]} for regions in [*REGIONS, "Other"] order."""
    found = {}
    for card in cards:
        name = card.get("country")
        if not name:
            continue
        bucket = found.setdefault(card["region"], {})
        entry = bucket.setdefault(name, {"name": name, "flag": None, "players": 0, "rank": None})
        entry["players"] += 1
        entry["flag"] = entry["flag"] or card.get("flag")
        rank = card.get("rank")
        if rank and (entry["rank"] is None or rank < entry["rank"]):
            entry["rank"] = rank
    return {r: sorted(found[r].values(), key=lambda c: fold(c["name"])) for r in [*REGIONS, "Other"] if r in found}


def layout(cards):
    """{map: {side: [positions]}} as found in the data, so a map pool change needs no code change."""
    found = {}
    for card in cards:
        for map_key, sides in card["positions"].items():
            for side, position in sides.items():
                if position:
                    found.setdefault(map_key, {"ct": {}, "t": {}})[side].setdefault(position, 0)
    order = lambda m, s: list(POSITIONS.get(m, {}).get(s, {})) + ["AWPer"]
    rank = lambda m, s, p: order(m, s).index(p) if p in order(m, s) else 99
    keys = sorted(found, key=lambda m: list(MAPS).index(m) if m in MAPS else 99)
    return {m: {s: sorted(found[m][s], key=lambda p: (rank(m, s, p), p)) for s in ("ct", "t")} for m in keys}


# --- reading the question ---

class Words:
    """The part of the question that has not been understood yet."""

    def __init__(self, text):
        text = re.sub(r"\b([ab]) (?:bomb ?)?site\b", r"\1", fold(text))      # "a site anchor" -> "a anchor"
        text = re.sub(r"\b(?:as|is|am|im) a (?!anchor)", "", text)            # "play as a lurker" -> "play lurker"
        self.text = f" {text} "

    def take(self, phrases):
        """Remove the longest matching phrase and return it."""
        for phrase in sorted(phrases, key=len, reverse=True):
            if f" {phrase} " in self.text:
                self.text = self.text.replace(f" {phrase} ", " ", 1)
                return phrase
        return None

    def fix_typos(self, known):
        words = []
        for word in self.text.split():
            close = [] if len(word) < 4 or word in known else difflib.get_close_matches(word, known, 1, 0.8)
            words.append(close[0] if close else word)
        self.text = f" {' '.join(words)} "


def aliases(map_key, side, position):
    names = {fold(position), *describe(map_key, side, position)[1]}
    return names | {f"{n}s" for n in names if len(n) > 2}


def understand(text, cards, maps):
    words = Words(text)
    teams = {fold(c["team"]): c["team"] for c in cards}
    players = {fold(c["name"]): c["id"] for c in cards if fold(c["name"])}
    spots = [(m, s, p) for m in maps for s in ("ct", "t") for p in maps[m][s]]
    names = {spot: aliases(*spot) for spot in spots}
    team_words = {**{t: t for t in teams}, **{k: v for k, v in TEAM_WORDS.items() if v in teams}}
    vocabulary = [*MAP_WORDS, *SIDE_WORDS, *ROLE_WORDS, *team_words, *players, *set().union(*names.values(), FILLER)]
    known = {w for phrase in vocabulary for w in phrase.split()}
    words.fix_typos(known)

    map_word = words.take(MAP_WORDS)
    map_key = MAP_WORDS.get(map_word)
    team = team_words.get(words.take(team_words))
    in_scope = [s for s in spots if map_key in (None, s[0])]
    spot_words = {n for s in in_scope for n in names[s]}
    player = players.get(words.take([p for p in players if p not in spot_words and p not in SIDE_WORDS and p not in FILLER]))

    # "ct spawn" is a place, "ct" alone is a side, so multi-word places are read before sides.
    phrase = words.take([n for n in spot_words if " " in n])
    side = SIDE_WORDS.get(words.take(SIDE_WORDS))
    if side:
        in_scope = [s for s in in_scope if s[1] == side]
    if phrase is None:
        phrase = words.take({n for s in in_scope for n in names[s]})
    exact = [s for s in in_scope if phrase and fold(s[2]) in (phrase, phrase.removesuffix("s"))]
    named = exact or [s for s in in_scope if phrase and phrase in names[s]]
    role = ROLE_WORDS.get(words.take(ROLE_WORDS))
    if role:
        side = side or role[0]
        named = [s for s in named if s[1] == side]
        if role[1] == "Anchor":  # "mirage anchor" means both site anchors, "anchor a" only one
            anchors = [s for s in named or in_scope if map_key and s[2].endswith(" Anchor")]
            named = anchors or named
    elif named and not map_key and all(s[2] == "AWPer" for s in named):
        role, named = (side or "ct", "AWPer"), []  # an AWPer has the AWP on every map
    return {"map": map_key, "side": side, "team": team, "player": player, "role": role, "spots": named or None,
            "unknown": [w for w in words.text.split() if w not in FILLER and w != "a"]}


# --- answering ---

def by_rating(side):
    return lambda c: (-(c["ratings"].get(side) or 0), c["rank"] or 999, c["name"].lower())


def search(text, cards, top=None, region=None, country=None):
    """Groups of players for a question. Every group is one position on one side of one map.

    Players from other regions are kept apart in "others", because the team view shows a whole team.
    """
    maps = layout(cards)
    ranked = any(c["rank"] for c in cards)  # without HLTV's ranking every player counts
    if wanted := re.search(r"\btop (\d{1,2})\b", fold(text)):
        top = max(1, min(30, int(wanted[1])))
        text = fold(text).replace(wanted[0], "", 1)
    asked = understand(text, cards, maps)
    pool = [c for c in cards if asked["team"] in (None, fold(c["team"]))]
    if asked["player"]:
        pool = [c for c in pool if c["id"] == asked["player"]]
    elif top and not asked["team"] and ranked:
        pool = [c for c in pool if c["rank"] and c["rank"] <= top]
    side, map_key, role = asked["side"], asked["map"], asked["role"]
    if asked["player"]:
        region = country = None  # a player asked for by name is always shown
    groups = []

    def group(title, players, side, map_key=None, position=None, what="", query=None):
        players = sorted(players, key=by_rating(side))
        wanted = fold(country) if country else None
        keep = lambda p: region in (None, p["region"]) and (wanted is None or fold(p["country"]) == wanted)
        groups.append({"title": title, "side": side, "map": map_key, "position": position, "what": what, "query": query,
                       "players": [p for p in players if keep(p)],
                       "others": [p for p in players if not keep(p)]})
    spots = asked["spots"]
    if spots is None and role:
        found = [c for c in pool if c["roles"].get(role[0]) == role[1] and (not map_key or (c["positions"].get(map_key) or {}).get(role[0]))]
        where = f" on {MAPS.get(map_key, map_key.title())}" if map_key else ""
        group(f"{role[1]}s{where}", found, role[0], map_key)
    elif spots is None and (asked["player"] or asked["team"]) and (asked["player"] or not map_key):
        if pool:
            group(pool[0]["name" if asked["player"] else "team"], pool, side or "ct", map_key)
    elif spots is None and map_key:
        spots = [(m, s, p) for m in maps for s in ("ct", "t") for p in maps[m][s] if m == map_key and side in (None, s)]
    for m, s, p in spots or []:
        found = [c for c in pool if (c["positions"].get(m) or {}).get(s) == p]
        label = MAPS.get(m, m.title())
        if found:
            group(f"{label} {SIDE_NAMES[s]}: {p}", found, s, m, p, describe(m, s, p)[0], f"{label} {SIDE_NAMES[s]} {p}")
    groups = [g for g in groups if g["players"] or g["others"]]
    asked["no_data"] = MAPS[map_key] if map_key and map_key not in maps else None
    return {"asked": asked, "top": top, "region": region, "country": country, "groups": groups, "answer": sentence(groups, asked, top if ranked else None, region, country)}


def sentence(groups, asked, top, region=None, country=None):
    """The one-line answer, only when the question has one clear subject."""
    if len(groups) != 1 or asked["player"] or not groups[0]["players"]:
        return None
    g = groups[0]
    where = f" on {MAPS.get(g['map'], g['map'].title())}" if g["map"] else ""
    if g["position"]:
        who = plural(g["position"])
    elif asked["role"]:
        who = "AWPers" if asked["role"][1] == "AWPer" else f"{asked['role'][1].lower()}s"
    else:
        return None
    level = "" if asked["team"] or not top else f"top-{top} "
    where_from = country or region
    return {"lead": f"Current {level}{who}{where} on the {SIDE_NAMES[g['side']]} side{f' from {where_from}' if where_from else ''} include",
            "names": [{"name": p["name"], "team": p["team"], "url": p["url"]} for p in g["players"][:4]],
            "more": max(0, len(g["players"]) - 4)}
