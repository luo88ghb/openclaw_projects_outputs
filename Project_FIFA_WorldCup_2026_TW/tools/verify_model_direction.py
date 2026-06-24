import json
import urllib.request

BASE = "http://127.0.0.1:8765"

def api(path):
    url = f"{BASE}{path}"
    with urllib.request.urlopen(url) as r:
        return json.loads(r.read().decode("utf-8"))

teams_data = api("/api/teams")
teams = {t["name_zh"]: t for t in teams_data.get("teams", [])}
elo_data = api("/api/elo_ratings")
for name, rating in elo_data.items():
    if name in teams:
        teams[name]["elo_rating"] = rating
matches_data = api("/api/matches")
matches = matches_data.get("matches", matches_data)

def is_finished(m):
    return m.get("status") == "finished" or (m.get("home_score") is not None and m.get("away_score") is not None)

def normalize(name):
    return name.strip().lower()

def get_team(name):
    if name in teams:
        return teams[name]
    for k, v in teams.items():
        if normalize(k) == normalize(name):
            return v
    return {}

def compute_group_predictions(model):
    groups = {}
    for m in matches:
        g = m.get("group")
        if not g:
            continue
        groups.setdefault(g, []).append(m)

    result = []
    for g in sorted(groups):
        standings = {}
        for m in groups[g]:
            for t in (m["home_team"], m["away_team"]):
                if t not in standings:
                    info = get_team(t)
                    standings[t] = {
                        "team": t,
                        "flag": info.get("flag", ""),
                        "fifa_ranking": info.get("fifa_ranking", 999),
                        "elo_rating": info.get("elo_rating", 1500),
                        "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0.0,
                    }
            if is_finished(m):
                hs = int(m.get("home_score", 0))
                as_ = int(m.get("away_score", 0))
                standings[m["home_team"]]["p"] += 1
                standings[m["away_team"]]["p"] += 1
                standings[m["home_team"]]["gf"] += hs
                standings[m["home_team"]]["ga"] += as_
                standings[m["away_team"]]["gf"] += as_
                standings[m["away_team"]]["ga"] += hs
                if hs > as_:
                    standings[m["home_team"]]["w"] += 1
                    standings[m["home_team"]]["pts"] += 3
                    standings[m["away_team"]]["l"] += 1
                elif hs == as_:
                    standings[m["home_team"]]["d"] += 1
                    standings[m["away_team"]]["d"] += 1
                    standings[m["home_team"]]["pts"] += 1
                    standings[m["away_team"]]["pts"] += 1
                else:
                    standings[m["away_team"]]["w"] += 1
                    standings[m["away_team"]]["pts"] += 3
                    standings[m["home_team"]]["l"] += 1

        for m in groups[g]:
            if is_finished(m):
                continue
            home = get_team(m["home_team"])
            away = get_team(m["away_team"])
            if model == "l2":
                home_strength = max(0, ((home.get("elo_rating") or home.get("fifa_ranking") or 999) - 1200) / 12)
                away_strength = max(0, ((away.get("elo_rating") or away.get("fifa_ranking") or 999) - 1200) / 12)
            else:
                home_strength = max(0, 100 - (home.get("fifa_ranking") or 999))
                away_strength = max(0, 100 - (away.get("fifa_ranking") or 999))
            total = home_strength + away_strength
            home_win = home_strength / total if total else 0.5
            away_win = away_strength / total if total else 0.5
            draw = 0.25
            nh = home_win * (1 - draw)
            na = away_win * (1 - draw)
            standings[m["home_team"]]["pts"] += nh * 3 + draw * 1
            standings[m["away_team"]]["pts"] += na * 3 + draw * 1
            standings[m["home_team"]]["p"] += 1
            standings[m["away_team"]]["p"] += 1

        rows = sorted(standings.values(), key=lambda x: (-x["pts"], -(x["gf"] - x["ga"])))
        result.append({"group": g, "rows": rows})
    return result

def get_model_rank(team, model):
    if model == "l2":
        return team.get("elo_rating") or team.get("fifa_ranking") or 999
    return team.get("fifa_ranking") or 999

def generate_top4(model):
    groups = compute_group_predictions(model)
    rank_field = "elo_rating" if model == "l2" else "fifa_ranking"
    top2 = []
    thirds = []
    for g in groups:
        for idx, r in enumerate(g["rows"]):
            info = get_team(r["team"])
            entry = {
                "team": r["team"],
                "flag": r["flag"],
                "fifa_ranking": info.get("fifa_ranking", 999),
                "elo_rating": info.get("elo_rating", 1500),
                "modelRank": get_model_rank(info, model),
                "pts": r["pts"],
                "source": "group_top2" if idx < 2 else "best_third",
            }
            if idx < 2:
                top2.append(entry)
            elif idx == 2:
                thirds.append(entry)
    thirds.sort(key=lambda x: (-x["pts"],))
    qualified = top2 + thirds[:8]
    if model == "l2":
        qualified.sort(key=lambda x: -x["modelRank"])
    else:
        qualified.sort(key=lambda x: x["modelRank"])
    return qualified[:4]

for model in ("l1", "l2"):
    groups = compute_group_predictions(model)
    print(f"\n{model} all groups top3:")
    for g in groups:
        print(f"  Group {g['group']}:")
        for r in g["rows"][:3]:
            print(f"    {r['team']:20s} pts={r['pts']:6.2f} FIFA={r['fifa_ranking']:4d} Elo={r['elo_rating']:4d}")
    top4 = generate_top4(model)
    print(f"\n{model} top4:")
    for t in top4:
        print(f"  {t['team']:20s} FIFA={t['fifa_ranking']:4d} Elo={t['elo_rating']:4d}")
