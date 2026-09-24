import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\predictions\predictions_db.json'
f = open(path, 'r', encoding='utf-8')
db = json.load(f)
f.close()

# Check team_vectors for duplicate names
print("=== team_vectors keys ===")
if 'team_vectors' in db:
    tv = db['team_vectors']
    print(f"Count: {len(tv)}")
    for k in sorted(tv.keys()):
        print(f"  {k}")
else:
    print("No team_vectors")

# Check predictions for placeholder team names
print("\n=== Predictions with placeholder teams ===")
preds = db.get('predictions', [])
for p in preds:
    mid = p.get('match_id', 0)
    ht = p.get('home_team', '')
    at = p.get('away_team', '')
    l1 = p.get('l1_pred', {})
    l2 = p.get('l2_pred', {})
    l1h = l1.get('home_team', '') if isinstance(l1, dict) else ''
    l1a = l1.get('away_team', '') if isinstance(l1, dict) else ''
    l2h = l2.get('home_team', '') if isinstance(l2, dict) else ''
    l2a = l2.get('away_team', '') if isinstance(l2, dict) else ''
    
    issues = []
    if '勝方' in str(ht) or '敗方' in str(ht):
        issues.append(f"home='{ht}'")
    if '勝方' in str(at) or '敗方' in str(at):
        issues.append(f"away='{at}'")
    if '勝方' in str(l1h) or '敗方' in str(l1h):
        issues.append(f"l1.home='{l1h}'")
    if '勝方' in str(l1a) or '敗方' in str(l1a):
        issues.append(f"l1.away='{l1a}'")
    if '勝方' in str(l2h) or '敗方' in str(l2h):
        issues.append(f"l2.home='{l2h}'")
    if '勝方' in str(l2a) or '敗方' in str(l2a):
        issues.append(f"l2.away='{l2a}'")
    
    if issues:
        print(f"  M{mid}: {', '.join(issues)}")

# Check for duplicate team names (different names for same team)
print("\n=== Potential duplicate team names ===")
all_names = set()
for p in preds:
    all_names.add(p.get('home_team', ''))
    all_names.add(p.get('away_team', ''))
    l1 = p.get('l1_pred', {})
    l2 = p.get('l2_pred', {})
    if isinstance(l1, dict):
        all_names.add(l1.get('home_team', ''))
        all_names.add(l1.get('away_team', ''))
    if isinstance(l2, dict):
        all_names.add(l2.get('home_team', ''))
        all_names.add(l2.get('away_team', ''))

# Known duplicates to check
dupes = {
    '波赫': ['波士尼亞與赫塞哥維納', '波士尼亞赫塞哥維納'],
    '南韓': ['韓國', '南韓共和國'],
    '象牙海岸': ['科特迪瓦', '象牙海岸共和國'],
    '剛果民主共和國': ['剛果（金）', '民主剛果', '剛果民主共和國'],
}
for std, alts in dupes.items():
    found = [n for n in all_names if n in alts]
    if found:
        print(f"  Standard: '{std}' → Found duplicates: {found}")