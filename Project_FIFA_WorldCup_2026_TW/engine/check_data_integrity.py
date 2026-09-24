import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

# Check stages and prediction fields
stages = {}
has_prediction = 0
no_prediction = 0
for m in data['matches']:
    s = m.get('stage', '?')
    stages[s] = stages.get(s, 0) + 1
    if 'prediction' in m:
        has_prediction += 1
    else:
        no_prediction += 1

print("=== Stage distribution ===")
for s, c in sorted(stages.items()):
    print(f"  {s}: {c}")

print(f"\n=== Prediction field ===")
print(f"  Has prediction: {has_prediction}")
print(f"  No prediction: {no_prediction}")

# Check what teams are in matches_104 but NOT in teams.json
teams_path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\teams.json'
f2 = open(teams_path, 'r', encoding='utf-8')
td = json.load(f2)
f2.close()
team_names = set(t['name_zh'] for t in td['teams'])

print(f"\n=== teams.json teams ({len(team_names)}) ===")
for t in sorted(team_names):
    print(f"  {t}")

# Find matches with teams NOT in teams.json
print(f"\n=== Teams in matches but NOT in teams.json ===")
for m in data['matches']:
    ht = m.get('home_team', '')
    at = m.get('away_team', '')
    if ht and ht not in team_names:
        print(f"  M{m.get('match_id','?')}: home_team '{ht}' NOT in teams.json")
    if at and at not in team_names:
        print(f"  M{m.get('match_id','?')}: away_team '{at}' NOT in teams.json")

# Check for placeholder teams in matches
print(f"\n=== Placeholder teams in matches ===")
for m in data['matches']:
    ht = m.get('home_team', '')
    at = m.get('away_team', '')
    if '勝方' in ht or '敗方' in ht or '附加' in ht:
        print(f"  M{m.get('match_id','?')}: home='{ht}'")
    if '勝方' in at or '敗方' in at or '附加' in at:
        print(f"  M{m.get('match_id','?')}: away='{at}'")