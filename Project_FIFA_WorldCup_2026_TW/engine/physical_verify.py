import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

# Physical verification
for m in data['matches']:
    mid = m.get('match_id', 0)
    if mid in (89, 91):
        print(f"#{mid}: {m.get('home_team','')} vs {m.get('away_team','')} | city={m.get('city','')} | status={m.get('status','')}")

# Also verify dashboard version
import re
with open(r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\dashboard\index.html', 'r', encoding='utf-8') as f:
    html = f.read()
    ver = re.search(r'id="version">(v[\d.]+)<', html)
    ts = re.search(r'id="last-update">([^<]+)（', html)
    comment = re.search(r'<!-- (.+?) -->', html)
    print(f"\nDashboard version: {ver.group(1) if ver else '?'}")
    print(f"Last update: {ts.group(1) if ts else '?'}")
    print(f"Comment: {comment.group(1) if comment else '?'}")