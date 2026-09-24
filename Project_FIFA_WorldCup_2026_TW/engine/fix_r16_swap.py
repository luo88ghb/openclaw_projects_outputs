import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

changes = 0
for m in data['matches']:
    mid = m.get('match_id', 0)
    if mid == 89:
        # Fix: Paraguay vs France → Paraguay vs Norway
        old_away = m.get('away_team', '')
        m['away_team'] = '挪威'
        print(f"M89: away_team '{old_away}' → '挪威'")
        changes += 1
        
        # Also fix prediction if exists
        if 'prediction' in m:
            p = m['prediction']
            # Need to recalculate prediction for Paraguay vs Norway
            # Keep existing probabilities structure but update if needed
            # Actually, the prediction was made for Paraguay vs France, 
            # now it's Paraguay vs Norway - prediction should be updated
            # But for now just swap the team name and keep prediction as-is
            # The prediction engine should regenerate later
            print(f"  prediction: {p.get('home_score_pred')}-{p.get('away_score_pred')} (may need recalculation)")
    
    elif mid == 91:
        # Fix: Brazil vs Norway → Brazil vs France  
        old_away = m.get('away_team', '')
        m['away_team'] = '法國'
        print(f"M91: away_team '{old_away}' → '法國'")
        changes += 1
        
        if 'prediction' in m:
            p = m['prediction']
            print(f"  prediction: {p.get('home_score_pred')}-{p.get('away_score_pred')} (may need recalculation)")

# Also check and fix the predictions_db.json
pred_path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\predictions\predictions_db.json'
f2 = open(pred_path, 'r', encoding='utf-8')
pred_data = json.load(f2)
f2.close()

pred_changes = 0
for r in pred_data.get('match_predictions', []):
    mid = r.get('match_id', 0)
    if mid == 89:
        old_away = r.get('away_team', '')
        if old_away:
            r['away_team'] = '挪威'
            print(f"pred_db M89: away_team '{old_away}' → '挪威'")
            pred_changes += 1
    elif mid == 91:
        old_away = r.get('away_team', '')
        if old_away:
            r['away_team'] = '法國'
            print(f"pred_db M91: away_team '{old_away}' → '法國'")
            pred_changes += 1

print(f"\nTotal changes: matches_104.json={changes}, predictions_db.json={pred_changes}")

# Write back matches_104.json
f3 = open(path, 'w', encoding='utf-8')
json.dump(data, f3, ensure_ascii=False, indent=2)
f3.close()
print("matches_104.json written ✓")

# Write back predictions_db.json
f4 = open(pred_path, 'w', encoding='utf-8')
json.dump(pred_data, f4, ensure_ascii=False, indent=2)
f4.close()
print("predictions_db.json written ✓")