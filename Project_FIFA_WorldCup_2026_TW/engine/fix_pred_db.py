import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\predictions\predictions_db.json'
f = open(path, 'r', encoding='utf-8')
db = json.load(f)
f.close()

# Backup first
import shutil
shutil.copy2(path, path + '.bak_v2.3.2')

# 1. Fix team_vectors: merge duplicates
tv = db.get('team_vectors', {})
# Merge: 波士尼亞與赫塞哥維納 → 波赫, 韓國 → 南韓
# Keep the standard name (matches teams.json), copy any missing data
fixes = {
    '波士尼亞與赫塞哥維納': '波赫',
    '韓國': '南韓',
}
removed = []
for old_name, new_name in fixes.items():
    if old_name in tv and new_name in tv:
        # Merge any missing fields from old to new
        for k, v in tv[old_name].items():
            if k not in tv[new_name]:
                tv[new_name][k] = v
        del tv[old_name]
        removed.append(old_name)
    elif old_name in tv and new_name not in tv:
        tv[new_name] = tv.pop(old_name)
        removed.append(old_name + ' (renamed)')

# Remove 附加賽勝者 placeholder entries
playoff_keys = ['附加賽勝者A', '附加賽勝者B', '附加賽勝者C', '附加賽勝者D']
for k in playoff_keys:
    if k in tv:
        del tv[k]
        removed.append(k)

print(f"Removed from team_vectors: {removed}")
print(f"team_vectors count: {len(db.get('team_vectors', {}))} → {len(tv)}")
db['team_vectors'] = tv

# 2. Fix prediction entries: replace alternate names with standard
preds = db.get('predictions', [])
name_fixes = {
    '波士尼亞與赫塞哥維納': '波赫',
    '韓國': '南韓',
    '附加賽勝者A': '巴拉圭',  # Actually these were placeholders, shouldn't appear in finished matches
    '附加賽勝者B': '波赫',
    '附加賽勝者C': '突尼西亞',
    '附加賽勝者D': '約旦',
}

fixed_count = 0
for p in preds:
    for field in ['home_team', 'away_team']:
        val = p.get(field, '')
        if val in name_fixes:
            p[field] = name_fixes[val]
            fixed_count += 1
    # Fix l1_pred and l2_pred nested
    for pred_key in ['l1_pred', 'l2_pred']:
        sub = p.get(pred_key, {})
        if isinstance(sub, dict):
            for field in ['home_team', 'away_team']:
                val = sub.get(field, '')
                if val in name_fixes:
                    sub[field] = name_fixes[val]
                    fixed_count += 1

print(f"Fixed {fixed_count} name references in predictions")

# 3. Fix any placeholder teams in l1_pred/l2_pred for #97-104
# These should resolve from actual match results
for p in preds:
    mid = p.get('match_id', 0)
    if mid >= 97:
        for pred_key in ['l1_pred', 'l2_pred']:
            sub = p.get(pred_key, {})
            if isinstance(sub, dict):
                ht = sub.get('home_team', '')
                at = sub.get('away_team', '')
                # These will be resolved by the frontend's resolveTeamName function
                # But we can note them
                if '勝方' in str(ht) or '敗方' in str(ht) or '勝方' in str(at) or '敗方' in str(at):
                    print(f"  M{mid} {pred_key}: home='{ht}' away='{at}' (will be resolved by frontend)")

# Write back
f = open(path, 'w', encoding='utf-8')
json.dump(db, f, ensure_ascii=False, indent=2)
f.close()
print(f"\nDone. Written to {path}")