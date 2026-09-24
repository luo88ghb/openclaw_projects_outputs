#!/usr/bin/env python3
"""
修正 World Cup 2026 小組賽比分錯誤
"""
import json
from pathlib import Path
from datetime import datetime

# 需要更正的比賽
CORRECTIONS = {
    30: {"home_score": 0, "away_score": 3, "reason": "蘇格蘭 0-3 摩洛哥 (FIFA official)"},
    55: {"home_score": 0, "away_score": 2, "reason": "庫拉索 0-2 象牙海岸 (FIFA official)"},
    56: {"home_score": 2, "away_score": 1, "reason": "厄瓜多 2-1 德國 (AP/FIFA official)"},
    59: {"home_score": 3, "away_score": 2, "reason": "土耳其 3-2 美國 (FIFA official)"},
    70: {"home_score": 3, "away_score": 1, "reason": "剛果民主共和國 3-1 烏茲別克 (BBC official)"},
    71: {"home_score": 0, "away_score": 0, "reason": "阿爾及利亞 0-0 奧地利 (RTE official)"},
}

def fix_scores():
    """修正比分並更新預測命中狀態"""
    path = Path(__file__).parent.parent / "data" / "matches_104.json"
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    matches = data['matches']
    fixed_count = 0
    
    print("=" * 80)
    print("開始修正比分...")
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
        
        # 更新命中狀態
        pred = match.get('prediction', {})
        if pred:
            pred_home = pred.get('home_score_pred', 0)
            pred_away = pred.get('away_score_pred', 0)
            
            # 判斷實際結果
            if new_home > new_away:
                actual_outcome = "home"
            elif new_home < new_away:
                actual_outcome = "away"
            else:
                actual_outcome = "draw"
            
            # 更新結果
            pred['actual_outcome'] = actual_outcome
            
            # 判斷是否命中（方向正確）
            if pred.get('predicted_outcome') == actual_outcome:
                pred['hit'] = True
                pred['score'] = 1.0
                match['hit'] = True
                match['score'] = 1.0
                print(f"  預測方向命中: {pred['predicted_outcome']} == {actual_outcome}")
            else:
                pred['hit'] = False
                pred['score'] = -1.0
                match['hit'] = False
                match['score'] = -1.0
                print(f"  預測方向未命中: {pred['predicted_outcome']} != {actual_outcome}")
            
            # 更新 L1 和 L2 命中狀態
            for model in ['l1_pred', 'l2_pred']:
                if model in pred:
                    model_pred = pred[model]
                    model_home = model_pred.get('home_score_pred', 0)
                    model_away = model_pred.get('away_score_pred', 0)
                    
                    # L1/L2 也需要更新
                    if model_home > model_away:
                        model_pred_outcome = "home"
                    elif model_home < model_away:
                        model_pred_outcome = "away"
                    else:
                        model_pred_outcome = "draw"
                    
                    model_hit_key = f"{model.split('_')[0]}_hit"
                    model_score_key = f"{model.split('_')[0]}_score"
                    
                    if model_pred_outcome == actual_outcome:
                        pred[model_hit_key] = True
                        pred[model_score_key] = 1.0
                    else:
                        pred[model_hit_key] = False
                        pred[model_score_key] = -1.0
        
        fixed_count += 1
    
    # 備份原檔案
    backup_path = path.with_suffix('.json.bak_scores')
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