import sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'engine')
from worldcup_engine import WorldCupEngine
engine = WorldCupEngine()
scores = engine.compute_model_trust_scores()
weights = engine.get_model_blend_weights(scores)
print('Engine blend_weights:', json.dumps(weights, indent=2))
print()
print('Engine trust_scores:', json.dumps(scores, indent=2))
print()
with open('data/matches_104.json','r',encoding='utf-8') as f:
    d=json.load(f)
m95 = [x for x in d['matches'] if x['match_id']==95][0]
print('JSON #95 weights:', json.dumps(m95['prediction']['weights'], indent=2))
print()
l1 = m95['prediction']['l1_pred']
l2 = m95['prediction']['l2_pred']
fb_h = round(0.5 * l1['home_win_prob'] + 0.5 * l2['home_win_prob'])
fb_d = round(0.5 * l1['draw_prob'] + 0.5 * l2['draw_prob'])
fb_a = round(0.5 * l1['away_win_prob'] + 0.5 * l2['away_win_prob'])
total = fb_h + fb_d + fb_a
print(f'Fallback 50/50: H={fb_h} D={fb_d} A={fb_a} (total={total})')
if total != 100:
    diff = 100 - total
    mx = max([('home',fb_h),('draw',fb_d),('away',fb_a)], key=lambda x: x[1])[0]
    adj = {'home':fb_h,'draw':fb_d,'away':fb_a}
    adj[mx] += diff
    print(f'Fallback norm:  H={adj["home"]} D={adj["draw"]} A={adj["away"]}')

# Also compute with engine weights for #95
ew_h = round(weights['l1'] * l1['home_win_prob'] + weights['l2'] * l2['home_win_prob'])
ew_d = round(weights['l1'] * l1['draw_prob'] + weights['l2'] * l2['draw_prob'])
ew_a = round(weights['l1'] * l1['away_win_prob'] + weights['l2'] * l2['away_win_prob'])
etotal = ew_h + ew_d + ew_a
print(f'Engine weights: H={ew_h} D={ew_d} A={ew_a} (total={etotal})')
if etotal != 100:
    diff = 100 - etotal
    mx = max([('home',ew_h),('draw',ew_d),('away',ew_a)], key=lambda x: x[1])[0]
    adj = {'home':ew_h,'draw':ew_d,'away':ew_a}
    adj[mx] += diff
    print(f'Engine norm:    H={adj["home"]} D={adj["draw"]} A={adj["away"]}')