import json, sys
sys.stdout.reconfigure(encoding='utf-8')
with open('data/matches_104.json','r',encoding='utf-8') as f:
    data = json.load(f)
for m in data['matches']:
    if m.get('status')=='finished' and m.get('prediction',{}).get('hit') is None:
        mid = m['match_id']
        hs = m.get('home_score')
        aws = m.get('away_score')
        ht = m['home_team']
        at = m['away_team']
        w = m.get('winner')
        model = m.get('prediction',{}).get('model')
        print(f'#{mid} {ht} {hs}-{aws} {at} winner={w} model={model}')