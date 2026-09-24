import sys, json
sys.stdout.reconfigure(encoding='utf-8')
with open('data/matches_104.json','r',encoding='utf-8') as f:
    d=json.load(f)
with open('data/teams.json','r',encoding='utf-8') as f:
    teams=json.load(f)

for mid in [95, 97]:
    m = [x for x in d['matches'] if x['match_id']==mid][0]
    ht = m['home_team']; at = m['away_team']
    home = teams.get(ht, {}); away = teams.get(at, {})
    print(f"#{mid}: {ht} vs {at}")
    print(f"  Home: {ht} fifa_rank={home.get('fifa_ranking')} elo={home.get('elo_rating')}")
    print(f"  Away: {at} fifa_rank={away.get('fifa_ranking')} elo={away.get('elo_rating')}")
    
    # Frontend L1
    homeRank = home.get('fifa_ranking', 999)
    awayRank = away.get('fifa_ranking', 999)
    homeVec = 50; awayVec = 50
    rankFactor = (awayRank - homeRank) * 0.3
    vectorFactor = (homeVec - awayVec) * 0.5
    homeAdvantage = 3.0
    homeExpected = max(0.5, 1.2 + (rankFactor + vectorFactor + homeAdvantage) / 30)
    awayExpected = max(0.5, 1.0 + (-rankFactor - vectorFactor) / 30)
    total = homeExpected + awayExpected + 0.5
    fe_l1_h = round(homeExpected / total * 100)
    fe_l1_a = round(awayExpected / total * 100)
    fe_l1_d = max(0, 100 - fe_l1_h - fe_l1_a)
    print(f"  Frontend L1: H={fe_l1_h} D={fe_l1_d} A={fe_l1_a}")
    bl1 = m['prediction']['l1_pred']
    print(f"  Backend  L1: H={bl1['home_win_prob']} D={bl1['draw_prob']} A={bl1['away_win_prob']}")
    
    # Frontend L2
    homeElo = home.get('elo_rating', 1500)
    awayElo = away.get('elo_rating', 1500)
    diff = homeElo - awayElo + 100
    winProb = 1.0 / (1.0 + 10 ** (-diff / 400.0))
    drawProb = 0.25
    adj = 1.0 - drawProb
    fe_l2_h = round(winProb * adj * 100)
    fe_l2_d = round(drawProb * 100)
    fe_l2_a = round((1.0 - winProb) * adj * 100)
    print(f"  Frontend L2: H={fe_l2_h} D={fe_l2_d} A={fe_l2_a}")
    bl2 = m['prediction']['l2_pred']
    print(f"  Backend  L2: H={bl2['home_win_prob']} D={bl2['draw_prob']} A={bl2['away_win_prob']}")
    
    # Frontend fusion with engine weights
    w = m['prediction']['weights']
    w1 = w['l1']; w2 = w['l2']
    fe_h = round(w1 * fe_l1_h + w2 * fe_l2_h)
    fe_d = round(w1 * fe_l1_d + w2 * fe_l2_d)
    fe_a = round(w1 * fe_l1_a + w2 * fe_l2_a)
    total_fe = fe_h + fe_d + fe_a
    print(f"  Frontend fusion (raw): H={fe_h} D={fe_d} A={fe_a} (total={total_fe})")
    if total_fe != 100:
        diff_val = 100 - total_fe
        mx = max([('home',fe_h),('draw',fe_d),('away',fe_a)], key=lambda x: x[1])[0]
        adj_d = {'home':fe_h,'draw':fe_d,'away':fe_a}
        adj_d[mx] += diff_val
        print(f"  Frontend fusion (norm): H={adj_d['home']} D={adj_d['draw']} A={adj_d['away']}")
    p = m['prediction']
    print(f"  JSON stored:            H={p['home_win_prob']} D={p['draw_prob']} A={p['away_win_prob']}")
    print()