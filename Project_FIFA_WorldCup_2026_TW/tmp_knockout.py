import json
from pathlib import Path
p = Path('projects/Project_FIFA_WorldCup_2026_TW/data/matches_104.json')
with open(p, 'r', encoding='utf-8') as f:
    data = json.load(f)
print('Total matches:', len(data['matches']))
for m in data['matches']:
    if m['match_id'] >= 73:
        print(m['match_id'], m['stage'], m.get('group',''), m['home_team'], 'vs', m['away_team'], '|', m.get('date'), m.get('time_taiwan'), m.get('stadium',''))
