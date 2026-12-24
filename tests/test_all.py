"""Offline tests. Nothing here touches the network."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))
import requests

import search
import sources

RANKED = """<div class="ranked-team"><span class="position">#{rank}</span>
<span class="team-logo"><img src="https://img-cdn.hltv.org/teamlogo/{rank}.svg?s=1"></span><span class="name">{name}</span>
<table class="lineup"><tr><td><a href="/player/{pid}/{slug}"><img class="playerPicture" src="{photo}" title="Some 'Nick' One">
<div class="nick"><img class="flag" src="/img/static/flags/30x20/FR.gif">{nick}</div></a></td></tr></table></div>"""


def ranking(count=25):
    return "".join(RANKED.format(rank=i, name=f"Team{i}", pid=i, slug=f"p{i}", nick=f"P{i}",
                                 photo="https://img-cdn.hltv.org/playerbodyshot/x.png" if i != 2 else "/img/static/player/silhouette.png")
                   for i in range(1, count + 1))


def sheet(letter, rows):
    """A Tableau answer with the same structure as the real one: values in a dictionary, columns as indexes."""
    columns = {"Name": "cstring", "Team": "cstring", f"{letter} Mirage": "cstring", f"{letter} Nuke": "cstring", "SUM(Age)": "integer",
               "SUM(playerID)": "integer", f"SUM({letter} Last12 Rating)": "real", f"ATTR({letter} Role)": "cstring",
               "ATTR(Country)": "cstring", "ATTR(lastUpdate)": "cstring"}
    values, vis, panes = {"cstring": [], "integer": [], "real": []}, [{"fieldCaption": None}], [{}]
    for n, (caption, kind) in enumerate(columns.items()):
        index = []
        for row in rows:
            values[kind].append(row[n])
            index.append(len(values[kind]) - 1)
        vis.append({"fieldCaption": caption, "dataType": kind, "paneIndices": [0], "columnIndices": [n + 1]})
        panes.append({"aliasIndices": index, "valueIndices": []})
    return {"a": {"dataSegments": {"0": {"dataColumns": [{"dataType": k, "dataValues": v} for k, v in values.items()]}}},
            "b": [{"paneColumnsData": {"vizDataColumns": vis, "paneColumnsList": [{"vizPaneColumns": panes}]}}]}


def person(pid, name, team, rank, ct, t, ct_rating, t_rating=1.0, roles=("Anchor", "Lurker")):
    return {"id": pid, "name": name, "team": team, "age": 25, "country": "France", "updated": "2026-11-15",
            "roles": {"ct": roles[0], "t": roles[1]}, "ratings": {"ct": ct_rating, "t": t_rating},
            "positions": {m: {"ct": ct[m], "t": t[m]} for m in ct}}


PEOPLE = [
    person(1, "flameZ", "Vitality", 4, {"mirage": "A Anchor", "dust2": "Long"}, {"mirage": "Mid Brawl", "dust2": "Lower B"}, 1.21),
    person(2, "ZywOo", "Vitality", 4, {"mirage": "AWPer", "dust2": "AWPer"}, {"mirage": "AWPer", "dust2": "AWPer"}, 1.40, roles=("AWPer", "AWPer")),
    person(3, "xelex", "MOUZ", 2, {"mirage": "A Anchor", "dust2": "CT"}, {"mirage": "Mid Brawl", "dust2": "Lower B"}, 1.08),
    person(4, "PR", "MOUZ", 2, {"mirage": "B Anchor", "dust2": "B Anchor"}, {"mirage": "B Extremity", "dust2": None}, 1.08),
    person(5, "donk", "Spirit", 3, {"mirage": "A Connector", "dust2": "Middle"}, {"mirage": "Mid Brawl", "dust2": "Lower B"}, 1.39, 1.36, ("Rotator", "Spacetaker")),
]
TEAMS = [{"rank": r, "name": n, "logo": None, "players": [{"id": p["id"], "slug": p["name"].lower(), "name": p["name"], "full_name": "", "photo": None, "flag": None}
                                                          for p in PEOPLE if p["team"] == n]} for r, n in ((2, "MOUZ"), (3, "Spirit"), (4, "Vitality"))]


class Parsing(unittest.TestCase):
    def test_ranking(self):
        teams = sources.parse_ranking(ranking())
        self.assertEqual((teams[0]["rank"], teams[0]["name"]), (1, "Team1"))
        self.assertEqual(teams[0]["players"][0], {"id": 1, "slug": "p1", "name": "P1", "full_name": "Some One",
                                                  "photo": "https://img-cdn.hltv.org/playerbodyshot/x.png", "flag": "fr"})
        self.assertIsNone(teams[1]["players"][0]["photo"])  # HLTV's placeholder is not a photo
        with self.assertRaises(sources.SourceError):
            sources.parse_ranking("<html></html>")

    def test_matches(self):
        html = """<div class="matches-list"><div class="match-wrapper" data-match-id="7" live="true"><a href="/matches/7/a-vs-b"></a>
        <div class="match-teamname">MOUZ</div><div class="match-teamname">Spirit</div></div>
        <div class="match-wrapper" data-match-id="7" live="false"><a href="/matches/7/a-vs-b"></a><div class="match-time" data-unix="1798102800000"></div>
        <div class="match-teamname">MOUZ</div><div class="match-teamname">Spirit</div></div>
        <div class="match-wrapper" data-match-id="8" live="false"><a href="/matches/8/x"></a><div class="match-teamname">MOUZ</div></div></div>"""
        found = sources.parse_matches(html)
        self.assertEqual(len(found), 1)  # listed twice, and a match without both teams is skipped
        self.assertEqual((found[0]["live"], found[0]["starts_at"]), (True, 1798102800))

    def test_positions_join_both_sides(self):
        ct = sources.read_table(sheet("CT", [["flameZ", "Vitality", "A Anchor", "%null%", 25, 1, 1.21, "Mixed", "Israel", "15/11/2026"]]), {})
        t = sources.read_table(sheet("T", [["flameZ", "Vitality", "Mid Brawl", "Silo", 25, 1, 1.11, "Spacetaker", "Israel", "15/11/2026"]]), {})
        p, = sources.build_players({"ct": ct, "t": t})
        self.assertEqual(p["positions"], {"mirage": {"ct": "A Anchor", "t": "Mid Brawl"}, "nuke": {"ct": None, "t": "Silo"}})
        self.assertEqual((p["ratings"], p["updated"]), ({"ct": 1.21, "t": 1.11}, "2026-11-15"))

    def test_changed_database_is_refused(self):
        with self.assertRaises(sources.SourceError):
            sources.read_table({"nothing": 1}, {})
        with self.assertRaises(sources.SourceError):
            sources.build_players({"ct": {"Name": ["x"], "SUM(playerID)": [1]}})

    def test_bootstrap_split(self):
        parts = [json.dumps({"a": 1}), json.dumps({"b": "é"}, ensure_ascii=False)]
        self.assertEqual(sources.split_bootstrap("".join(f"{len(p)};{p}" for p in parts)), [{"a": 1}, {"b": "é"}])


class Politeness(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.files, self.now, self.slept = sources.Files(self.temp.name), [1000.0], []
        self.session = mock.Mock(headers={})
        self.session.request.return_value = mock.Mock(status_code=200, headers={})

    def web(self):
        def sleep(seconds):
            self.slept.append(seconds)
            self.now[0] += seconds
        return sources.Web(self.files, self.session, lambda: self.now[0], sleep)

    def test_gap_survives_restart(self):
        self.web().request("GET", sources.HLTV, "/matches")
        self.now[0] += 5
        self.web().request("GET", sources.HLTV, "/matches")
        self.assertEqual(self.slept, [25])

    def test_refusal_stops_everything_and_doubles(self):
        self.session.request.return_value = mock.Mock(status_code=403, headers={})
        for pause in (900, 1800):
            with self.assertRaises(sources.SourceError):
                self.web().request("GET", sources.HLTV, "/matches")
            calls = self.session.request.call_count
            self.now[0] += pause - 1
            with self.assertRaises(sources.SourceError):
                self.web().request("GET", sources.HLTV, "/matches")
            self.assertEqual(self.session.request.call_count, calls)  # nothing was sent while paused
            self.now[0] += 2

    def test_network_error_is_a_source_error(self):
        self.session.request.side_effect = requests.ConnectionError()
        with self.assertRaises(sources.SourceError):
            self.web().request("GET", sources.HLTV, "/matches")

    def test_failed_refresh_keeps_old_copy_and_rests(self):
        library = sources.Library(self.files, mock.Mock(), lambda: self.now[0])
        self.files.write("teams", {"at": 1, "data": ["old"]})
        self.now[0] = 10 ** 6
        broken = mock.Mock(side_effect=KeyError("x"))
        library.loaders = {"teams": broken}
        library.refresh()
        library.refresh()
        self.assertEqual((library.get("teams")[0], broken.call_count), (["old"], 1))
        self.assertIn("teams", library.errors)


class Searching(unittest.TestCase):
    def setUp(self):
        self.cards = search.join(PEOPLE, TEAMS, [{"teams": ["Spirit", "Vitality"], "url": "u", "live": False, "starts_at": 5, "event": "E"}])

    def titles(self, text, **kw):
        return {g["title"]: [p["name"] for p in g["players"]] for g in search.search(text, self.cards, **kw)["groups"]}

    def test_the_example_question(self):
        want = {"Mirage CT: A Anchor": ["flameZ", "xelex"]}  # best CT rating first
        for text in ("mirage A anchor", "Who plays A-site anchor on Mirage?", "anchor a mirage", "mirage ct a", "mriage a anchr", "mirage a site ct"):
            self.assertEqual(self.titles(text), want, text)
        answer = search.search("mirage a anchor", self.cards)["answer"]
        self.assertEqual(answer["lead"], "Current A-site anchors on Mirage on the CT side include")

    def test_sides_and_nicknames(self):
        self.assertEqual(self.titles("mirage t apps"), {"Mirage T: B Extremity": ["PR"]})
        self.assertEqual(self.titles("connector"), {"Mirage CT: A Connector": ["donk"]})
        self.assertEqual(self.titles("dust2 ct ct"), {"Dust2 CT: CT": ["xelex"]})
        self.assertEqual(list(self.titles("mirage anchor")), ["Mirage CT: A Anchor", "Mirage CT: B Anchor"])
        self.assertEqual(self.titles("awper"), {"AWPers": ["ZywOo"]})
        self.assertEqual(self.titles("who should i watch as a spacetaker"), {"Spacetakers": ["donk"]})

    def test_players_and_teams(self):
        self.assertEqual(self.titles("donk"), {"donk": ["donk"]})
        self.assertEqual(self.titles("vitality"), {"Vitality": ["ZywOo", "flameZ"]})
        self.assertEqual(self.titles("vitality mirage a anchor"), {"Mirage CT: A Anchor": ["flameZ"]})

    def test_team_limit(self):
        self.assertEqual(self.titles("mirage a anchor", top=3), {"Mirage CT: A Anchor": ["xelex"]})
        self.assertEqual(self.titles("top 3 mirage a anchor"), {"Mirage CT: A Anchor": ["xelex"]})

    def test_region_filter(self):
        people = [{**p, "country": c} for p, c in zip(PEOPLE, ("Israel", "France", "Hungary", "Türkiye", "Russia"))]
        cards = search.join(people, TEAMS, [])
        self.assertEqual([c["region"] for c in cards], ["Europe", "Europe", "Europe", "Europe", "CIS"])
        self.assertEqual(search.regions(cards), ["Europe", "CIS"])
        found = search.search("mirage t mid", cards, region="CIS")
        self.assertEqual([p["name"] for p in found["groups"][0]["players"]], ["donk"])
        self.assertEqual([p["name"] for p in found["groups"][0]["others"]], ["xelex", "flameZ"])  # still there for the team view; a tie goes to the better team
        self.assertIn("side from CIS include", found["answer"]["lead"])
        empty = search.search("mirage a anchor", cards, region="CIS")
        self.assertEqual((empty["groups"][0]["players"], empty["answer"]), ([], None))
        self.assertEqual(search.search("flamez", cards, region="CIS")["groups"][0]["players"][0]["name"], "flameZ")

    def test_country_filter(self):
        people = [{**p, "country": c} for p, c in zip(PEOPLE, ("Israel", "France", "Hungary", "Türkiye", "Russia"))]
        cards = search.join(people, TEAMS, [])
        found = search.search("awper", cards, country="France")
        self.assertEqual([p["name"] for p in found["groups"][0]["players"]], ["ZywOo"])
        self.assertIn("from France include", found["answer"]["lead"])
        self.assertEqual(search.search("awper", cards, region="Europe", country="france")["groups"][0]["players"][0]["name"], "ZywOo")
        self.assertEqual([c["name"] for c in search.countries(cards)["Europe"]], ["France", "Hungary", "Israel", "Türkiye"])
        self.assertEqual([c["name"] for c in search.countries(cards)["CIS"]], ["Russia"])
        europe = {c["name"]: c["rank"] for c in search.countries(cards)["Europe"]}
        self.assertEqual(europe, {"Israel": 4, "France": 4, "Hungary": 2, "Türkiye": 2})
        self.assertEqual(search.countries(cards)["CIS"][0]["rank"], 3)
        self.assertEqual(search.search("flamez", cards, region="CIS", country="Russia")["groups"][0]["players"][0]["name"], "flameZ")

    def test_every_country_in_the_saved_data_has_a_region(self):
        players = sources.Snapshot().get("positions")[0]["players"]
        self.assertEqual({p["country"] for p in players if search.fold(p["country"]) not in search.REGION_OF}, set())

    def test_unknown_words_are_reported(self):
        self.assertEqual(search.search("mirage goose", self.cards)["asked"]["unknown"], ["goose"])
        self.assertEqual(self.titles("asdf qwer"), {})
        self.assertEqual(search.search("overpass a", self.cards)["asked"]["no_data"], "Overpass")

    def test_every_position_button_finds_itself(self):
        for m, sides in search.POSITIONS.items():
            for side, spots in sides.items():
                people = [person(i, f"Guy{i}", "MOUZ", 2, {m: s}, {m: s}, 1.0) for i, s in enumerate([*spots, "AWPer"], 1)]
                for p in people:
                    p["positions"][m]["t" if side == "ct" else "ct"] = None
                cards = search.join(people, [{**TEAMS[0], "players": []}], [])
                for i, spot in enumerate([*spots, "AWPer"], 1):
                    query = f"{search.MAPS[m]} {side.upper()} {spot}"
                    found = search.search(query, cards)["groups"]
                    self.assertEqual([(g["position"], g["side"], len(g["players"])) for g in found], [(spot, side, 1)], query)

    def test_hltv_decides_the_team(self):
        moved = [{"rank": 9, "name": "G2", "logo": None, "players": [{"id": 5, "slug": "donk", "name": "donk", "full_name": "", "photo": None, "flag": None}]}]
        donk = next(c for c in search.join(PEOPLE, moved, []) if c["id"] == 5)
        self.assertEqual((donk["team"], donk["rank"], donk["old_team"]), ("G2", 9, "Spirit"))

    def test_next_match(self):
        self.assertEqual(self.cards[0]["match"]["opponent"], "Spirit")
        self.assertIsNone(self.cards[2]["match"])


class Pages(unittest.TestCase):
    def setUp(self):
        import app
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.library = sources.Library(sources.Files(temp.name), mock.Mock())
        self.library.refresh_soon = lambda: None
        patch = mock.patch.object(app, "library", self.library)
        patch.start()
        self.addCleanup(patch.stop)
        self.client = app.app.test_client()

    def test_first_start_has_no_data_yet(self):
        html = self.client.get("/").text
        self.assertIn("NER0", html)
        self.assertIn('id="regions"', html)
        self.assertIn('id="countries"', html)
        self.assertIn('id="region-search"', html)
        self.assertNotIn('id="region"', html)
        self.assertNotIn('id="top"', html)
        self.assertFalse(self.client.get("/api/positions").json["ready"])
        self.assertFalse(self.client.get("/api/search?q=mirage").json["ready"])

    def test_public_site_is_read_only_and_drops_old_matches(self):
        match = {"teams": ["MOUZ", "Spirit"], "url": "u", "live": False, "starts_at": 5000, "event": ""}
        live = {**match, "live": True}
        self.assertEqual(sources.upcoming([live, match], 4000, 4100), [live, match])
        self.assertEqual(sources.upcoming([live, match], 1000, 4000), [match])
        self.assertEqual(sources.upcoming([match], 1000, 6000), [])
        self.assertIsNone(sources.upcoming([match], 1000, 1000 + 25 * 3600))
        self.library.files.write("positions", {"at": 1, "data": {"published": "2026-12-10", "players": PEOPLE}})
        self.library.files.write("teams", {"at": 1, "data": [*TEAMS, {"rank": 99, "name": "Nobody", "logo": None, "players": []}]})
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(sources.save_snapshot(self.library, folder), len(PEOPLE))
            copy = sources.Snapshot(folder)
        self.assertEqual([t["name"] for t in copy.get("teams")[0]], ["MOUZ", "Spirit", "Vitality"])
        self.assertEqual(copy.get("matches"), (None, None))

    def test_search_works_without_hltv(self):
        unranked = person(9, "s1mple", "NaVi", None, {"mirage": "AWPer"}, {"mirage": "AWPer"}, 1.5)
        self.library.files.write("positions", {"at": 1, "data": {"published": "2026-12-10", "players": [*PEOPLE, unranked]}})
        self.library.files.write("teams", {"at": 1, "data": [*TEAMS, {"rank": None, "name": "NaVi", "logo": None, "players": [{"id": 9, "slug": "s1mple", "name": "s1mple", "full_name": "", "photo": None, "flag": None}]}]})
        positions = self.client.get("/api/positions").json
        self.assertEqual([m["key"] for m in positions["maps"]], ["mirage", "dust2"])
        self.assertEqual([c["name"] for c in positions["countries"]["Europe"]], ["France"])
        self.assertEqual(self.client.get("/api/search?q=donk").json["groups"][0]["players"][0]["name"], "donk")
        self.assertEqual(len(self.client.get("/api/search?q=mirage+a+anchor").json["groups"]), 1)
        by_country = self.client.get("/api/search?q=mirage+a+anchor&region=Europe&country=france").json
        self.assertEqual([p["name"] for p in by_country["groups"][0]["players"]], ["flameZ", "xelex"])
        self.assertIn("from France include", by_country["answer"]["lead"])
        unranked_found = self.client.get("/api/search?q=mirage+awper").json
        names = [p["name"] for g in unranked_found["groups"] for p in g["players"]]
        self.assertIn("s1mple", names)


if __name__ == "__main__":
    unittest.main()
