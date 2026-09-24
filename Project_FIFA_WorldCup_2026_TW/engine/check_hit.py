import sys, json
sys.stdout.reconfigure(encoding='utf-8')

with open('data/matches_104.json','r',encoding='utf-8') as f:
    d = json.load(f)

for mid in [103, 104]:
    m = [x for x in d['matches'] if x['match_id']==mid][0]
    p = m['prediction']
    hs = m['home_score']
    as_ = m['away_score']
    w = m['winner']
    hwp = p['home_win_prob']
    dwp = p['draw_prob']
    awp = p['away_win_prob']
    
    # Determine predicted direction
    if hwp > dwp and hwp > awp:
        pred_dir = 'home'
        pred_label = '主勝'
    elif awp > dwp and awp > hwp:
        pred_dir = 'away'
        pred_label = '客勝'
    else:
        pred_dir = 'draw'
        pred_label = '和局'
    
    # Determine actual result
    if hs > as_:
        actual_dir = 'home'
        actual_label = '主勝'
    elif as_ > hs:
        actual_dir = 'away'
        actual_label = '客勝'
    else:
        actual_dir = 'draw'
        actual_label = '和局'
    
    hit = pred_dir == actual_dir
    et = m.get('extra_time')
    
    print(f'#{mid} {m["stage"]}: {m["home_team"]} {hs}-{as_} {m["away_team"]} (ET={et})')
    print(f'  Prediction: H={hwp}% D={dwp}% A={awp}% -> {pred_label}')
    print(f'  Actual: {actual_label} (winner={w})')
    print(f'  Hit: {"YES" if hit else "NO"}')
    print()