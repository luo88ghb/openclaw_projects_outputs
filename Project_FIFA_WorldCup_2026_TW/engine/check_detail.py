import json
d = json.load(open('data/matches_104.json', 'r', encoding='utf-8'))
for mid in [74, 75, 82]:
    m = [x for x in d['matches'] if x['match_id'] == mid][0]
    print(f"=== #{mid} ===")
    print(f"home_score={m.get('home_score')} away_score={m.get('away_score')}")
    print(f"extra_time={m.get('extra_time')} penalty_home={m.get('penalty_home')} penalty_away={m.get('penalty_away')} winner={m.get('winner')}")
    pred = m.get('prediction', {})
    print(f"actual_outcome={pred.get('actual_outcome')} predicted_outcome={pred.get('predicted_outcome')} hit={pred.get('hit')}")
    print(f"l1_hit={pred.get('l1_hit')} l2_hit={pred.get('l2_hit')}")
    print()