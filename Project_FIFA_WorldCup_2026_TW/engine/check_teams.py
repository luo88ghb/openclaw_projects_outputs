import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\teams.json'
f = open(path, 'r', encoding='utf-8')
d = json.load(f)
f.close()

print(f"Type: {type(d).__name__}")
if isinstance(d, list):
    print(f"Count: {len(d)}")
    for t in d:
        name = t.get('name_zh', '?')
        fifa = t.get('fifa_ranking', '?')
        elo = t.get('elo_rating', '?')
        flag = t.get('flag', '')
        print(f"  {name} | fifa={fifa} | elo={elo} | flag={flag}")
elif isinstance(d, dict):
    print(f"Keys: {list(d.keys())[:20]}")
    for k, v in d.items():
        print(f"  {k}: {v}")