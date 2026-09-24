import json
d = json.load(open('data/matches_104.json', 'r', encoding='utf-8'))
ko = [m for m in d['matches'] if m['match_id'] >= 73 and m.get('home_score') is not None]
for m in ko:
    print(f"#{m['match_id']} {m['home_team']} {m.get('home_score')}-{m.get('away_score')} {m['away_team']} "
          f"extra={m.get('extra_time')} pk={m.get('penalty_home')}-{m.get('penalty_away')} "
          f"winner={m.get('winner')} status={m.get('status')}")