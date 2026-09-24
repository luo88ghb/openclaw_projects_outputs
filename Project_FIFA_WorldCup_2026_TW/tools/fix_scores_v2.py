#!/usr/bin/env python3
"""
World Cup 2026 比分修正 v2 - 根據羅哥查證的 FIFA/維基百科資訊
"""
import json
from pathlib import Path

# 羅哥查證後需要更正的比賽
CORRECTIONS = {
    30: {"home_score": 0, "away_score": 1, "reason": "蘇格蘭 0-1 摩洛哥 (FIFA/Wikipedia official)"},
    52: {"home_score": 4, "away_score": 2, "reason": "摩洛哥 4-2 海地 (FIFA/Wikipedia official)"},
    65: {"home_score": 1, "away_score": 5, "reason": "紐西蘭 1-5 比利時 (FIFA/Wikipedia official)"},
    71: {"home_score": 3, "away_score": 3, "reason": "阿爾及利亞 3-3 奧地利 (FIFA/Wikipedia official)"},
    72: {"home_score": 1, "away_score": 3, "reason": "約旦 1-3 阿根廷 (FIFA/Wikipedia official)"},
}

def determine_outcome(home_score, away_score):
    """根據比分判斷結果"""
    if home_score > away_score:
        return "home"
    elif home_score < away_score:
        return "away"
    else:
        return "draw"

def fix_scores():
    """修正比分並更新預測命中狀態"""
    path = Path(__file__).parent.parent / "data" / "matches_104.json"
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    matches = data['matches']
    fixed_count = 0
    
    print("=" * 80)
    print("開始修正比分 (v2 - 根據羅哥查證)...")
    print("=" * 80)
    
    for match_id, correction in CORRECTIONS.items():
        match = matches[match_id - 1]
        old_home = match['home_score']
        old_away = match['away_score']
        new_home = correction['home_score']
        new_away = correction['away_score']
        
        print(f"\n#{match_id} {match['home_team']} vs {match['away_team']}")
        print(f"  舊比分: {old_home}-{old_away}")
        print(f"  新比分: {new_home}-{new_away}")
        print(f"  來源: {correction['reason']}")
        
        # 更新比分
        match['home_score'] = new_home
        match['away_score'] = new_away
        
        # 判斷實際結果
        actual_outcome = determine_outcome(new_home, new_away)
        match['prediction']['actual_outcome'] = actual_outcome
        
        # 融合預測命中更新
        pred = match.get('prediction', {})
        predicted_outcome = pred.get('predicted_outcome')
        if predicted_outcome == actual_outcome:
            pred['hit'] = True
            pred['score'] = 1.0
            match['hit'] = True
            match['score'] = 1.0
            print(f"  融合預測命中: {predicted_outcome} == {actual_outcome}")
        else:
            pred['hit'] = False
            pred['score'] = -1.0
            match['hit'] = False
            match['score'] = -1.0
            print(f"  融合預測未命中: {predicted_outcome} != {actual_outcome}")
        
        # L1/L2 命中更新
        for model_key in ['l1_pred', 'l2_pred']:
            if model_key not in pred:
                continue
            model_pred = pred[model_key]
            model_name = model_key.split('_')[0]  # l1 或 l2
            hit_key = f"{model_name}_hit"
            score_key = f"{model_name}_score"
            
            m_home = model_pred.get('home_score_pred', 0)
            m_away = model_pred.get('away_score_pred', 0)
            model_outcome = determine_outcome(m_home, m_away)
            
            if model_outcome == actual_outcome:
                pred[hit_key] = True
                pred[score_key] = 1.0
            else:
                pred[hit_key] = False
                pred[score_key] = -1.0
        
        fixed_count += 1
    
    # 備份原檔案
    backup_path = path.with_suffix('.json.bak_scores_v2')
    with open(backup_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    # 寫入修正後的檔案
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print("\n" + "=" * 80)
    print(f"修正完成！共修正 {fixed_count} 場比賽")
    print(f"備份檔案: {backup_path}")
    print(f"原始檔案已更新: {path}")
    print("=" * 80)
    
    return fixed_count

if __name__ == "__main__":
    fix_scores()