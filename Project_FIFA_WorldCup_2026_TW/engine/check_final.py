import sys, json
sys.stdout.reconfigure(encoding='utf-8')
with open('data/matches_104.json','r',encoding='utf-8') as f:
    d = json.load(f)
for mid in range(89, 105):
    m = [x for x in d['matches'] if x['match_id']==mid][0]
    hs = m.get('home_score')
    as_ = m.get('away_score')
    st = m.get('status')
    w = m.get('winner')
    et = m.get('extra_time')
    pk = m.get('penalty')
    p = m.get('prediction', {})
    stage = m['stage']
    ht = m['home_team']
    at = m['away_team']
    print(f'#{mid} {stage:15s} {ht:6s} vs {at:6s} | HS={hs} AS={as_} status={st} winner={w} ET={et} PK={pk}')
    if p:
        hwp = p.get('home_win_prob')
        dwp = p.get('draw_prob')
        awp = p.get('away_win_prob')
        model = p.get('model')
        print(f'      pred: H={hwp} D={dwp} A={awp} model={model}')