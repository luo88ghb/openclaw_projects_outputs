import json, sys
sys.stdout.reconfigure(encoding='utf-8')

# Check predictions_db.json
path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\predictions\predictions_db.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()
print('Keys:', list(data.keys()))
mp = data.get('match_predictions', [])
print(f'Total match_predictions: {len(mp)}')

knockout = [r for r in mp if r.get('match_id', 0) >= 73]
print(f'Knockout predictions (>=73): {len(knockout)}')
for r in knockout[:5]:
    mid = r.get('match_id')
    ht = r.get('home_team', '')
    at = r.get('away_team', '')
    hsp = r.get('home_score_pred', '-')
    asp = r.get('away_score_pred', '-')
    st = r.get('stage', '')
    print(f'  #{mid}: {ht} vs {at} | pred={hsp}-{asp} | stage={st}')
print('...')
for r in knockout[-5:]:
    mid = r.get('match_id')
    ht = r.get('home_team', '')
    at = r.get('away_team', '')
    hsp = r.get('home_score_pred', '-')
    asp = r.get('away_score_pred', '-')
    st = r.get('stage', '')
    print(f'  #{mid}: {ht} vs {at} | pred={hsp}-{asp} | stage={st}')

# Also check what matches_104.json has for prediction field
print()
print('=== matches_104.json prediction fields ===')
path2 = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f2 = open(path2, 'r', encoding='utf-8')
data2 = json.load(f2)
f2.close()
for m in data2['matches']:
    mid = m.get('match_id', 0)
    if mid >= 73:
        p = m.get('prediction', None)
        if p:
            ht = m.get('home_team', '')
            at = m.get('away_team', '')
            hsp = p.get('home_score_pred', p.get('predicted_home_score', '-'))
            asp = p.get('away_score_pred', p.get('predicted_away_score', '-'))
            print(f'  #{mid}: {ht} vs {at} | pred={hsp}-{asp} | keys={list(p.keys())[:5]}')
        else:
            print(f'  #{mid}: NO prediction field')