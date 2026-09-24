import sys, json
sys.stdout.reconfigure(encoding='utf-8')
with open('data/matches_104.json','r',encoding='utf-8') as f:
    d = json.load(f)
for mid in [101, 102, 103, 104]:
    m = [x for x in d['matches'] if x['match_id']==mid][0]
    stage = m['stage']
    ht = m['home_team']
    at = m['away_team']
    hs = m.get('home_score', '?')
    as_ = m.get('away_score', '?')
    st = m['status']
    w = m.get('winner')
    et = m.get('extra_time')
    pk = m.get('penalty')
    print(f'#{mid} {stage}: {ht} {hs} - {as_} {at} | status={st} winner={w} ET={et} PK={pk}')