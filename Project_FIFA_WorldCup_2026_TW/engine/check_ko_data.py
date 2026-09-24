import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

# Print matches 73-104 with all relevant fields
for m in data['matches']:
    mid = m.get('match_id', 0)
    if mid >= 73:
        ht = m.get('home_team', '?')
        at = m.get('away_team', '?')
        hs = m.get('home_score', None)
        as_ = m.get('away_score', None)
        st = m.get('status', '?')
        stage = m.get('stage', '?')
        winner = m.get('winner', None)
        et = m.get('extra_time', None)
        pk = m.get('penalty_shootout', None)
        print(f"#{mid} [{stage}] {ht} vs {at} | HS={hs} AS={as_} ST={st} W={winner} ET={et} PK={pk}")

print("\n=== Prediction details for #89-96 ===")
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 89 <= mid <= 96:
        p = m.get('prediction', {})
        print(f"#{mid} pred: {json.dumps(p, ensure_ascii=False)[:200]}")