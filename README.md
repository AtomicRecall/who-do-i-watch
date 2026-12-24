# Who do I watch?

Type the position you play, like `mirage a anchor`, and get the pros who play it.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

Open http://127.0.0.1:5001. The first start downloads the data, which takes about a minute.

You can also search for a nickname (`banana inferno t side`), a role (`lurkers`), a player (`donk`), a team (`navi mirage`) or fewer teams (`top 10 nuke ramp`).

The Region filter goes by the player's country. Pick a region to see its countries with flags, then pick a country to narrow the players down. When a search shows several positions, click a player to see their whole team in them.

## Where the data comes from
- Positions, roles and side ratings: [NER0's Positions Database](https://public.tableau.com/app/profile/harry.richards4213/viz/PositionsDatabaseNER0cs/PositionsDatabaseNER0cs)
- Photos, logos, team ranks and matches: [HLTV.org](https://www.hltv.org)

This is a fan project, not affiliated with either.

## Updating the public website
The website only shows the saved data in `snapshot/`. It never downloads anything itself.

```powershell
.venv\Scripts\python publish.py
```

Then commit and push.
