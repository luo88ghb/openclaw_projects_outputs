import sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'engine')
from worldcup_engine import WorldCupEngine
engine = WorldCupEngine()

for m in engine.matches:
    if m.get('status') == 'scheduled' and m.get('prediction'):
        p = m['prediction']
        l1 = p.get('l1_pred', {})
        l2 = p.get('l2_pred', {})
        w = p.get('weights', {'l1': 0.5, 'l2': 0.5})
        
        stored_h = p.get('home_win_prob', 0)
        stored_d = p.get('draw_prob', 0)
        stored_a = p.get('away_win_prob', 0)
        
        raw_h = round(w['l1'] * l1.get('home_win_prob', 0) + w['l2'] * l2.get('home_win_prob', 0))
        raw_d = round(w['l1'] * l1.get('draw_prob', 0) + w['l2'] * l2.get('draw_prob', 0))
        raw_a = round(w['l1'] * l1.get('away_win_prob', 0) + w['l2'] * l2.get('away_win_prob', 0))
        
        if stored_h != raw_h or stored_d != raw_d or stored_a != raw_a:
            mid = m["match_id"]
            ht = m["home_team"]
            at = m["away_team"]
            print(f'#{mid}: {ht} vs {at}')
            print(f'  stored: H={stored_h} D={stored_d} A={stored_a}')
            print(f'  raw:    H={raw_h} D={raw_d} A={raw_a}')
            print(f'  L1: H={l1.get("home_win_prob")} D={l1.get("draw_prob")} A={l1.get("away_win_prob")}')
            print(f'  L2: H={l2.get("home_win_prob")} D={l2.get("draw_prob")} A={l2.get("away_win_prob")}')
            print(f'  w: {w}')
            
            # Also check what front-end fusionEval would show (with normalization)
            total = raw_h + raw_d + raw_a
            if total != 100:
                diff = 100 - total
                max_key = max(['home','draw','away'], key=lambda k: {'home':raw_h,'draw':raw_d,'away':raw_a}[k])
                adjusted = {'home':raw_h,'draw':raw_d,'away':raw_a}
                adjusted[max_key] += diff
                print(f'  frontend normalized: H={adjusted["home"]} D={adjusted["draw"]} A={adjusted["away"]}')
            print()

# Also check if any match has 65% for home
print("=== Matches with home_win_prob == 65 ===")
for m in engine.matches:
    p = m.get('prediction', {})
    if p.get('home_win_prob') == 65:
        print(f'  #{m["match_id"]}: {m["home_team"]} vs {m["away_team"]} (status={m.get("status")})')