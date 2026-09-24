"""
滾動式預測引擎 - Rolling Prediction Engine
32強結束後，根據實際結果重新預測16強→8強→4強→決賽

核心邏輯：
1. 32強已完賽 → 實際勝方填入16強 home_team/away_team
2. 16強未開賽 → 基於球隊強度(FIFA ranking + Elo)重新計算預測
3. 16強預測勝方 → 填入8強 home_team/away_team + 重新預測
4. 8強預測勝方 → 填入4強 + 重新預測
5. 4強預測勝方 → 填入決賽/季軍戰 + 重新預測

佔位符處理：
- 前端 resolveTeamName 遞迴解析 → 保留為佔位符，前端解析
- 數據層面 → 填入實際隊名，不再保留佔位符
"""
import json
import sys
import math
import copy

sys.stdout.reconfigure(encoding='utf-8')

# Paths
DATA_DIR = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data'
MATCHES_PATH = DATA_DIR + r'\matches_104.json'
TEAMS_PATH = DATA_DIR + r'\teams.json'

# Load data
with open(MATCHES_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)
matches = data['matches']

with open(TEAMS_PATH, 'r', encoding='utf-8') as f:
    teams_data = json.load(f)

# Build team lookup
team_lookup = {t['name_zh']: t for t in teams_data['teams']}

# ========== 預測模型 ==========

def get_team_strength(team_name, model='l1'):
    """取得球隊強度分數 (0-1)"""
    team = team_lookup.get(team_name, {})
    if model == 'l2':
        # L2: Elo rating (如果有的話，否則用 FIFA ranking 反推)
        elo = team.get('elo_rating')
        if elo and elo > 0:
            return max(0, min(1, (elo - 1200) / 1200))
        # Fallback: 用 FIFA ranking 反推近似 Elo
        rank = team.get('fifa_ranking', 200)
        # 近似公式: rank 1 → 2100, rank 50 → 1500, rank 100 → 1300
        approx_elo = max(1200, 2100 - (rank - 1) * 15)
        return max(0, min(1, (approx_elo - 1200) / 1200))
    else:
        # L1: FIFA ranking, 越小越強
        rank = team.get('fifa_ranking', 200)
        return max(0, min(1, 1 - (rank - 1) / 200))

def compute_prediction(home_team, away_team, match_id):
    """計算單場預測 (融合 L1 + L2)"""
    # L1 預測
    home_str_l1 = get_team_strength(home_team, 'l1')
    away_str_l1 = get_team_strength(away_team, 'l1')
    total_l1 = home_str_l1 + away_str_l1
    if total_l1 > 0:
        home_win_l1 = home_str_l1 / total_l1
    else:
        home_win_l1 = 0.5
    
    # L2 預測
    home_str_l2 = get_team_strength(home_team, 'l2')
    away_str_l2 = get_team_strength(away_team, 'l2')
    total_l2 = home_str_l2 + away_str_l2
    if total_l2 > 0:
        home_win_l2 = home_str_l2 / total_l2
    else:
        home_win_l2 = 0.5
    
    # 融合 (L1 權重 54.3%, L2 權重 45.7%)
    w_l1 = 0.543
    w_l2 = 0.457
    
    home_win_blended = home_win_l1 * w_l1 + home_win_l2 * w_l2
    
    # 加入平局概率 (淘汰賽約 25-30%)
    draw_prob = 0.25
    home_win_prob = round(home_win_blended * (1 - draw_prob) * 100)
    away_win_prob = round((1 - home_win_blended) * (1 - draw_prob) * 100)
    draw_prob_pct = round(draw_prob * 100)
    
    # 預測比分 (淘汰賽常見 1-1, 2-1, 0-1 等)
    if home_win_prob > away_win_prob:
        if home_win_prob > 60:
            home_pred, away_pred = 2, 0
        else:
            home_pred, away_pred = 1, 0
    elif away_win_prob > home_win_prob:
        if away_win_prob > 60:
            home_pred, away_pred = 0, 2
        else:
            home_pred, away_pred = 0, 1
    else:
        home_pred, away_pred = 1, 1
    
    # 信任度
    home_rank = team_lookup.get(home_team, {}).get('fifa_ranking', 100)
    away_rank = team_lookup.get(away_team, {}).get('fifa_ranking', 100)
    trust_l1 = max(10, min(90, 100 - abs(home_rank - away_rank) * 0.5))
    trust_l2 = max(10, min(80, 100 - abs(home_rank - away_rank) * 0.7))
    
    prediction = {
        "home_score_pred": home_pred,
        "away_score_pred": away_pred,
        "home_win_prob": home_win_prob,
        "draw_prob": draw_prob_pct,
        "away_win_prob": away_win_prob,
        "reason": f"滾動預測 L1={round(w_l1*100,1)}% / L2={round(w_l2*100,1)}% (32強結果回填)",
        "model": "rolling_blended",
        "hit": None,  # 下方 _compute_hit 會補算
        "l1_pred": {
            "match_id": match_id,
            "home_team": home_team,
            "away_team": away_team,
            "home_score_pred": home_pred,
            "away_score_pred": away_pred,
            "home_win_prob": round(home_win_l1 * (1 - draw_prob) * 100),
            "draw_prob": draw_prob_pct,
            "away_win_prob": round((1 - home_win_l1) * (1 - draw_prob) * 100),
            "model": "l1",
            "reason": f"L1 FIFA 排名模型 ({home_rank} vs {away_rank})"
        },
        "l2_pred": {
            "match_id": match_id,
            "home_team": home_team,
            "away_team": away_team,
            "home_score_pred": home_pred,
            "away_score_pred": away_pred,
            "home_win_prob": round(home_win_l2 * (1 - draw_prob) * 100),
            "draw_prob": draw_prob_pct,
            "away_win_prob": round((1 - home_win_l2) * (1 - draw_prob) * 100),
            "model": "l2",
            "reason": f"L2 Elo 模型 ({home_team} vs {away_team})"
        },
        "trust_scores": {
            "l1": round(trust_l1, 1),
            "l2": round(trust_l2, 1)
        },
        "weights": {
            "l1": w_l1,
            "l2": w_l2
        }
    }
    return prediction

def get_predicted_winner(match):
    """從 match 數據取得預測勝方"""
    if match.get('winner'):
        return match['winner']
    if match.get('status') == 'finished' and match.get('home_score') is not None:
        if match['home_score'] > match['away_score']:
            return match['home_team']
        if match['away_score'] > match['home_score']:
            return match['away_team']
    p = match.get('prediction', {})
    if not p:
        return None
    hp = p.get('home_win_prob', 0)
    ap = p.get('away_win_prob', 0)
    return match['home_team'] if hp >= ap else match['away_team']

def get_predicted_loser(match):
    """從 match 數據取得預測敗方"""
    winner = get_predicted_winner(match)
    if not winner:
        return None
    return match['away_team'] if winner == match['home_team'] else match['home_team']

# ========== 滾動式回填 ==========

# Bracket 結構定義
# 16強: #89-96, 由32強 #73-88 的勝方組成
R16_BRACKET = {
    89: (74, 77),  # #74 winner vs #77 winner
    90: (73, 75),  # #73 winner vs #75 winner
    91: (76, 78),  # #76 winner vs #78 winner
    92: (79, 80),  # #79 winner vs #80 winner
    93: (83, 84),  # #83 winner vs #84 winner
    94: (81, 82),  # #81 winner vs #82 winner
    95: (86, 88),  # #86 winner vs #88 winner
    96: (85, 87),  # #85 winner vs #87 winner
}

# 8強: #97-100, 由16強勝方組成
QF_BRACKET = {
    97: (89, 90),  # #89 winner vs #90 winner
    98: (93, 94),  # #93 winner vs #94 winner
    99: (91, 92),  # #91 winner vs #92 winner
    100: (95, 96), # #95 winner vs #96 winner
}

# 4強: #101-102, 由8強勝方組成
SF_BRACKET = {
    101: (97, 98),  # #97 winner vs #98 winner
    102: (99, 100), # #99 winner vs #100 winner
}

# 冠亞季軍: #103-104
FINAL_BRACKET = {
    103: (101, 102, 'loser'),  # #101 loser vs #102 loser (季軍戰)
    104: (101, 102, 'winner'), # #101 winner vs #102 winner (決賽)
}

# --- Step 1: 回填16強 (#89-96) ---
print('='*60)
print('Step 1: 回填16強 (#89-96)')
print('='*60)

for mid, (r1, r2) in R16_BRACKET.items():
    # 找32強比賽
    m_r1 = next(m for m in matches if m['match_id'] == r1)
    m_r2 = next(m for m in matches if m['match_id'] == r2)
    
    home_team = m_r1['winner']
    away_team = m_r2['winner']
    
    # 找16強 match
    m = next(m for m in matches if m['match_id'] == mid)
    old_home = m['home_team']
    old_away = m['away_team']
    
    # 回填隊名
    m['home_team'] = home_team
    m['away_team'] = away_team
    
    # 重新計算預測
    m['prediction'] = compute_prediction(home_team, away_team, mid)
    
    h_rank = team_lookup.get(home_team, {}).get('fifa_ranking', '?')
    a_rank = team_lookup.get(away_team, {}).get('fifa_ranking', '?')
    print(f'  #{mid}: {old_home}→{home_team}(#{h_rank}) vs {old_away}→{away_team}(#{a_rank})')
    print(f'    pred: H{m["prediction"]["home_win_prob"]}% D{m["prediction"]["draw_prob"]}% A{m["prediction"]["away_win_prob"]}%')

# --- Step 2: 回填8強 (#97-100) ---
print('\n' + '='*60)
print('Step 2: 回填8強 (#97-100)')
print('='*60)

for mid, (r1, r2) in QF_BRACKET.items():
    m_r1 = next(m for m in matches if m['match_id'] == r1)
    m_r2 = next(m for m in matches if m['match_id'] == r2)
    
    home_team = get_predicted_winner(m_r1)
    away_team = get_predicted_winner(m_r2)
    
    m = next(m for m in matches if m['match_id'] == mid)
    old_home = m['home_team']
    old_away = m['away_team']
    
    m['home_team'] = home_team
    m['away_team'] = away_team
    m['prediction'] = compute_prediction(home_team, away_team, mid)
    
    h_rank = team_lookup.get(home_team, {}).get('fifa_ranking', '?')
    a_rank = team_lookup.get(away_team, {}).get('fifa_ranking', '?')
    print(f'  #{mid}: {old_home}→{home_team}(#{h_rank}) vs {old_away}→{away_team}(#{a_rank})')
    print(f'    pred: H{m["prediction"]["home_win_prob"]}% D{m["prediction"]["draw_prob"]}% A{m["prediction"]["away_win_prob"]}%')

# --- Step 3: 回填4強 (#101-102) ---
print('\n' + '='*60)
print('Step 3: 回填4強 (#101-102)')
print('='*60)

for mid, (r1, r2) in SF_BRACKET.items():
    m_r1 = next(m for m in matches if m['match_id'] == r1)
    m_r2 = next(m for m in matches if m['match_id'] == r2)
    
    home_team = get_predicted_winner(m_r1)
    away_team = get_predicted_winner(m_r2)
    
    m = next(m for m in matches if m['match_id'] == mid)
    old_home = m['home_team']
    old_away = m['away_team']
    
    m['home_team'] = home_team
    m['away_team'] = away_team
    m['prediction'] = compute_prediction(home_team, away_team, mid)
    
    h_rank = team_lookup.get(home_team, {}).get('fifa_ranking', '?')
    a_rank = team_lookup.get(away_team, {}).get('fifa_ranking', '?')
    print(f'  #{mid}: {old_home}→{home_team}(#{h_rank}) vs {old_away}→{away_team}(#{a_rank})')
    print(f'    pred: H{m["prediction"]["home_win_prob"]}% D{m["prediction"]["draw_prob"]}% A{m["prediction"]["away_win_prob"]}%')

# --- Step 4: 回填決賽/季軍戰 (#103-104) ---
print('\n' + '='*60)
print('Step 4: 回填決賽/季軍戰 (#103-104)')
print('='*60)

# #103 季軍戰: #101 loser vs #102 loser
m_101 = next(m for m in matches if m['match_id'] == 101)
m_102 = next(m for m in matches if m['match_id'] == 102)

# 季軍戰 #103
m_103 = next(m for m in matches if m['match_id'] == 103)
loser_101 = get_predicted_loser(m_101)
loser_102 = get_predicted_loser(m_102)
old_home_103 = m_103['home_team']
old_away_103 = m_103['away_team']
m_103['home_team'] = loser_101
m_103['away_team'] = loser_102
m_103['prediction'] = compute_prediction(loser_101, loser_102, 103)
print(f'  #103 季軍戰: {old_home_103}→{loser_101} vs {old_away_103}→{loser_102}')
print(f'    pred: H{m_103["prediction"]["home_win_prob"]}% D{m_103["prediction"]["draw_prob"]}% A{m_103["prediction"]["away_win_prob"]}%')

# 決賽 #104
m_104 = next(m for m in matches if m['match_id'] == 104)
winner_101 = get_predicted_winner(m_101)
winner_102 = get_predicted_winner(m_102)
old_home_104 = m_104['home_team']
old_away_104 = m_104['away_team']
m_104['home_team'] = winner_101
m_104['away_team'] = winner_102
m_104['prediction'] = compute_prediction(winner_101, winner_102, 104)
print(f'  #104 決賽: {old_home_104}→{winner_101} vs {old_away_104}→{winner_102}')
print(f'    pred: H{m_104["prediction"]["home_win_prob"]}% D{m_104["prediction"]["draw_prob"]}% A{m_104["prediction"]["away_win_prob"]}%')

# --- Compute hit for finished matches ---
print('\n' + '='*60)
print('Computing hit status for finished matches...')
print('='*60)

def _actual_outcome(m):
    if m.get('penalty_home') is not None and m.get('penalty_away') is not None:
        if m.get('winner'):
            return 'home' if m['winner'] == m['home_team'] else 'away'
        return 'home' if int(m['penalty_home']) > int(m['penalty_away']) else 'away'
    hs, aws = m.get('home_score'), m.get('away_score')
    if hs is None or aws is None:
        return None
    hs, aws = int(hs), int(aws)
    return 'home' if hs > aws else ('draw' if hs == aws else 'away')

hit_fixed = 0
for m in matches:
    if m.get('status') != 'finished':
        continue
    pred = m.get('prediction')
    if not pred:
        continue
    actual = _actual_outcome(m)
    if actual is None:
        continue
    bp = {
        'home': float(pred.get('home_win_prob', 0) or 0),
        'draw': float(pred.get('draw_prob', 0) or 0),
        'away': float(pred.get('away_win_prob', 0) or 0),
    }
    if sum(bp.values()) == 0:
        continue
    predicted_outcome = max(bp, key=bp.get)
    hit = (predicted_outcome == actual)
    pred['hit'] = hit
    pred['predicted_outcome'] = predicted_outcome
    pred['actual_outcome'] = actual
    pred['score'] = 1.0 if hit else -1.0
    m['hit'] = hit
    m['score'] = pred['score']
    # L1/L2 individual
    for mk in ('l1', 'l2'):
        raw = pred.get(f'{mk}_pred', {})
        mp = {
            'home': float(raw.get('home_win_prob', 0) or 0),
            'draw': float(raw.get('draw_prob', 0) or 0),
            'away': float(raw.get('away_win_prob', 0) or 0),
        }
        if sum(mp.values()) > 0:
            mp_pred = max(mp, key=mp.get)
            pred[f'{mk}_hit'] = (mp_pred == actual)
            pred[f'{mk}_score'] = 1.0 if mp_pred == actual else -1.0
    if pred.get('hit') is not None:
        hit_fixed += 1
print(f'  Hit status computed for {hit_fixed} finished matches')

# --- Save ---
print('\n' + '='*60)
print('Saving matches_104.json...')
print('='*60)

with open(MATCHES_PATH, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f'✅ Saved to {MATCHES_PATH}')

# --- Final Summary ---
print('\n' + '='*60)
print('🎯 滾動式預測完成 - 全景圖')
print('='*60)
print('\n32強 (已完賽):')
for mid in range(73, 89):
    m = next(m for m in matches if m['match_id'] == mid)
    print(f'  #{mid}: {m["home_team"]} {m["home_score"]}-{m["away_score"]} {m["away_team"]} → {m["winner"]}')

print('\n16強 (預測):')
for mid in range(89, 97):
    m = next(m for m in matches if m['match_id'] == mid)
    w = get_predicted_winner(m)
    p = m['prediction']
    print(f'  #{mid}: {m["home_team"]} vs {m["away_team"]} → 預測: {w} (H{p["home_win_prob"]}%/A{p["away_win_prob"]}%)')

print('\n8強 (預測):')
for mid in range(97, 101):
    m = next(m for m in matches if m['match_id'] == mid)
    w = get_predicted_winner(m)
    p = m['prediction']
    print(f'  #{mid}: {m["home_team"]} vs {m["away_team"]} → 預測: {w} (H{p["home_win_prob"]}%/A{p["away_win_prob"]}%)')

print('\n4強 (預測):')
for mid in range(101, 103):
    m = next(m for m in matches if m['match_id'] == mid)
    w = get_predicted_winner(m)
    p = m['prediction']
    print(f'  #{mid}: {m["home_team"]} vs {m["away_team"]} → 預測: {w} (H{p["home_win_prob"]}%/A{p["away_win_prob"]}%)')

print('\n季軍戰 & 決賽 (預測):')
m103 = next(m for m in matches if m['match_id'] == 103)
m104 = next(m for m in matches if m['match_id'] == 104)
print(f'  #103 季軍戰: {m103["home_team"]} vs {m103["away_team"]} → 預測: {get_predicted_winner(m103)}')
print(f'  #104 決賽: {m104["home_team"]} vs {m104["away_team"]} → 預測冠軍: 🏆 {get_predicted_winner(m104)}')