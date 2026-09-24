import sys, json
sys.stdout.reconfigure(encoding='utf-8')

with open('data/matches_104.json','r',encoding='utf-8') as f:
    d=json.load(f)

for mid in [95, 97]:
    m = [x for x in d['matches'] if x['match_id']==mid][0]
    p = m['prediction']
    l1 = p['l1_pred']
    l2 = p['l2_pred']
    w = p['weights']
    w1 = w['l1']
    w2 = w['l2']
    
    # Now frontend will use stored l1_pred/l2_pred (same as backend)
    # Fusion with stored weights
    fe_h = round(w1 * l1['home_win_prob'] + w2 * l2['home_win_prob'])
    fe_d = round(w1 * l1['draw_prob'] + w2 * l2['draw_prob'])
    fe_a = round(w1 * l1['away_win_prob'] + w2 * l2['away_win_prob'])
    total = fe_h + fe_d + fe_a
    
    print(f"#{mid}: {m['home_team']} vs {m['away_team']}")
    print(f"  L1 (from JSON): H={l1['home_win_prob']} D={l1['draw_prob']} A={l1['away_win_prob']}")
    print(f"  L2 (from JSON): H={l2['home_win_prob']} D={l2['draw_prob']} A={l2['away_win_prob']}")
    print(f"  Weights: l1={w1:.4f} l2={w2:.4f}")
    print(f"  Fusion (raw): H={fe_h} D={fe_d} A={fe_a} (total={total})")
    
    if total != 100:
        diff = 100 - total
        mx = max([('home',fe_h),('draw',fe_d),('away',fe_a)], key=lambda x: x[1])[0]
        adj = {'home':fe_h,'draw':fe_d,'away':fe_a}
        adj[mx] += diff
        print(f"  Fusion (norm): H={adj['home']} D={adj['draw']} A={adj['away']}")
    
    print(f"  JSON stored:    H={p['home_win_prob']} D={p['draw_prob']} A={p['away_win_prob']}")
    
    # Check match
    norm_h = fe_h
    norm_d = fe_d
    norm_a = fe_a
    if total != 100:
        diff = 100 - total
        mx = max([('home',fe_h),('draw',fe_d),('away',fe_a)], key=lambda x: x[1])[0]
        norm = {'home':fe_h,'draw':fe_d,'away':fe_a}
        norm[mx] += diff
        norm_h, norm_d, norm_a = norm['home'], norm['draw'], norm['away']
    
    if norm_h == p['home_win_prob'] and norm_d == p['draw_prob'] and norm_a == p['away_win_prob']:
        print(f"  ✅ MATCH: Frontend fusion == JSON stored")
    else:
        print(f"  ❌ MISMATCH: Frontend={norm_h}/{norm_d}/{norm_a} vs JSON={p['home_win_prob']}/{p['draw_prob']}/{p['away_win_prob']}")
    print()