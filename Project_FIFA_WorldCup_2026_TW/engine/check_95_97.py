import sys, json
sys.stdout.reconfigure(encoding='utf-8')
with open('data/matches_104.json','r',encoding='utf-8') as f:
    d=json.load(f)
for m in d['matches']:
    if m['match_id'] in [95, 97]:
        p = m['prediction']
        mid = m["match_id"]
        ht = m["home_team"]
        at = m["away_team"]
        print(f"#{mid}: {ht} vs {at}")
        print(f"  stored:  H={p['home_win_prob']} D={p['draw_prob']} A={p['away_win_prob']}")
        print(f"  model:   {p.get('model')}")
        print(f"  reason:  {p.get('reason')}")
        l1=p.get('l1_pred',{})
        l2=p.get('l2_pred',{})
        w=p.get('weights',{})
        print(f"  L1:      H={l1.get('home_win_prob')} D={l1.get('draw_prob')} A={l1.get('away_win_prob')}")
        print(f"  L2:      H={l2.get('home_win_prob')} D={l2.get('draw_prob')} A={l2.get('away_win_prob')}")
        print(f"  weights: l1={w.get('l1',0):.4f} l2={w.get('l2',0):.4f}")
        raw_h = round(w['l1']*l1['home_win_prob'] + w['l2']*l2['home_win_prob'])
        raw_d = round(w['l1']*l1['draw_prob'] + w['l2']*l2['draw_prob'])
        raw_a = round(w['l1']*l1['away_win_prob'] + w['l2']*l2['away_win_prob'])
        total = raw_h + raw_d + raw_a
        print(f"  raw fus: H={raw_h} D={raw_d} A={raw_a} (total={total})")
        if total != 100:
            diff = 100 - total
            mx = max([('home',raw_h),('draw',raw_d),('away',raw_a)], key=lambda x: x[1])[0]
            adj = {'home':raw_h,'draw':raw_d,'away':raw_a}
            adj[mx] += diff
            print(f"  norm:    H={adj['home']} D={adj['draw']} A={adj['away']} (frontend style)")
        print()