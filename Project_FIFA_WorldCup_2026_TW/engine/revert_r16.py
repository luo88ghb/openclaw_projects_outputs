import json, sys
sys.stdout.reconfigure(encoding='utf-8')

# Step 1: Revert #89 and #91 back to v2.3.2 correct values
path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

for m in data['matches']:
    mid = m.get('match_id', 0)
    if mid == 89:
        old = m.get('away_team', '')
        m['away_team'] = '法國'
        print(f"M89: away_team '{old}' → '法國' (reverted to v2.3.2)")
    elif mid == 91:
        old = m.get('away_team', '')
        m['away_team'] = '挪威'
        print(f"M91: away_team '{old}' → '挪威' (reverted to v2.3.2)")

f2 = open(path, 'w', encoding='utf-8')
json.dump(data, f2, ensure_ascii=False, indent=2)
f2.close()
print("matches_104.json reverted ✓")