import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\predictions\predictions_db.json'
f = open(path, 'r', encoding='utf-8')
d = json.load(f)
f.close()

mp = d.get('match_predictions', [])
# Show full structure of first few
for r in mp[:3]:
    print(json.dumps(r, ensure_ascii=False, indent=2))
    print("---")

# Show M89-M96 specifically
for r in mp:
    mid = r.get('match_id', 0)
    if 89 <= mid <= 96:
        print(f"\n=== M{mid} ===")
        print(json.dumps(r, ensure_ascii=False, indent=2))