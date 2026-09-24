import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()
matches = data['matches']

# Count by stage
stages = {}
for m in matches:
    s = m.get('stage', '?')
    stages[s] = stages.get(s, 0) + 1

print('=== stages in matches_104.json ===')
for s, c in stages.items():
    print(f'  "{s}": {c}')

print('\n=== matches 89-104 detail ===')
for m in matches:
    mid = m.get('match_id', 0)
    if mid >= 89:
        print(f'  #{mid}: stage="{m.get("stage")}" | {m.get("home_team")} vs {m.get("away_team")}')

# The collapsed object in app.js uses these keys:
# '小組賽', '32強', '16強', '8強', '4強', '季軍戰', '決賽'
# Check if data stage values match these keys
js_stages = ['小組賽', '32強', '16強', '8強', '4強', '季軍戰', '決賽']
print('\n=== Cross-check JS collapsed keys vs data stage values ===')
for js_s in js_stages:
    count = stages.get(js_s, 0)
    found = 'YES' if js_s in stages else 'NO'
    print(f'  JS key "{js_s}" found in data: {found} (count={count})')

# Check for mismatched stage names
print('\n=== All unique stage values in data ===')
for s in sorted(stages.keys()):
    matches_in_stage = [m['match_id'] for m in matches if m.get('stage') == s]
    print(f'  "{s}": matches {min(matches_in_stage)}-{max(matches_in_stage)} ({len(matches_in_stage)} total)')