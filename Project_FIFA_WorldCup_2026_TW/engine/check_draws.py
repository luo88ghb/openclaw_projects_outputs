import json
d = json.load(open('data/matches_104.json', 'r', encoding='utf-8'))
ko = [m for m in d['matches'] if m['match_id'] >= 73 and m.get('status') == 'finished' and m.get('home_score') == m.get('away_score')]
print('和局淘汰賽:', len(ko))
for m in ko:
    print(f"#{m['match_id']} {m['home_team']} {m['home_score']}-{m['away_score']} {m['away_team']} extra_time={m.get('extra_time')} penalty={m.get('penalty_home')} winner={m.get('winner')}")