import json, sys, os
sys.stdout.reconfigure(encoding='utf-8')

with open('data/matches_104.json','r',encoding='utf-8') as f:
    data = json.load(f)

pred_path = 'predictions/predictions_db.json'
if os.path.exists(pred_path):
    with open(pred_path,'r',encoding='utf-8') as f:
        pdb = json.load(f)
    results = [r for r in pdb.get('match_results',[]) if r.get('match_id')==94]
    print(f'=== predictions_db.json match_results for #94: {len(results)} entries ===')
    for r in results:
        print(json.dumps(r, ensure_ascii=False, indent=2))
else:
    print('predictions_db.json not found')

m94 = [m for m in data['matches'] if m['match_id']==94][0]
pred = m94.get('prediction',{})
print('')
print(f'=== prediction.hit = {pred.get("hit")} ===')
print(f'=== prediction.model = {pred.get("model")} ===')
print(f'=== home_win_prob = {pred.get("home_win_prob")} ===')
print(f'=== away_win_prob = {pred.get("away_win_prob")} ===')
print(f'=== weights = {pred.get("weights")} ===')

# Now check: what does the frontend display vs what the fusion logic says
print('')
print('=== Frontend display logic analysis ===')
hw = pred.get('home_win_prob', 0)
dw = pred.get('draw_prob', 0)
aw = pred.get('away_win_prob', 0)
print(f'JSON probabilities: home={hw}% draw={dw}% away={aw}%')
max_prob = max(hw, dw, aw)
if max_prob == hw:
    display_pred = '主勝'
elif max_prob == aw:
    display_pred = '客勝'
else:
    display_pred = '和局'
print(f'Frontend would display: {display_pred} ({max_prob}%)')

# Fusion calculation
l1 = pred.get('l1_pred',{})
l2 = pred.get('l2_pred',{})
weights = pred.get('weights',{})
w_l1 = weights.get('l1', 0.5)
w_l2 = weights.get('l2', 0.5)

l1_hw = l1.get('home_win_prob', 0)
l1_dw = l1.get('draw_prob', 0)
l1_aw = l1.get('away_win_prob', 0)
l2_hw = l2.get('home_win_prob', 0)
l2_dw = l2.get('draw_prob', 0)
l2_aw = l2.get('away_win_prob', 0)

fusion_hw = w_l1 * l1_hw + w_l2 * l2_hw
fusion_dw = w_l1 * l1_dw + w_l2 * l2_dw
fusion_aw = w_l1 * l1_aw + w_l2 * l2_aw

print(f'')
print(f'=== Fusion calculation ===')
print(f'L1: home={l1_hw}% draw={l1_dw}% away={l1_aw}%')
print(f'L2: home={l2_hw}% draw={l2_dw}% away={l2_aw}%')
print(f'Weights: L1={w_l1} L2={w_l2}')
print(f'Fusion: home={fusion_hw:.1f}% draw={fusion_dw:.1f}% away={fusion_aw:.1f}%')
max_fusion = max(fusion_hw, fusion_dw, fusion_aw)
if max_fusion == fusion_hw:
    fusion_pred = '主勝'
elif max_fusion == fusion_aw:
    fusion_pred = '客勝'
else:
    fusion_pred = '和局'
print(f'Fusion prediction: {fusion_pred} ({max_fusion:.1f}%)')

actual = m94.get('winner')
print(f'')
print(f'=== Actual result ===')
print(f'Score: {m94["home_score"]}-{m94["away_score"]}')
print(f'Winner: {actual}')
actual_result = '主勝' if m94['home_score'] > m94['away_score'] else ('客勝' if m94['away_score'] > m94['home_score'] else '和局')
print(f'Actual: {actual_result}')

print(f'')
print(f'=== THE BUG ===')
print(f'JSON stored probabilities say: {display_pred} ({max_prob}%)')
print(f'Fusion calculation says: {fusion_pred} ({max_fusion:.1f}%)')
print(f'Frontend displays: {display_pred}')
print(f'Hit/miss judged by: fusion prediction = {fusion_pred}')
print(f'Actual: {actual_result}')
print(f'Display says {display_pred}, judge says {fusion_pred}, actual is {actual_result}')
print(f'Confusion: display and judgment use DIFFERENT logic!')