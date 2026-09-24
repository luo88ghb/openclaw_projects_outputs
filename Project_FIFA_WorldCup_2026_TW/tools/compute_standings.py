#!/usr/bin/env python3
"""
計算小組賽積分表並確定晉級隊伍
"""
import json
from pathlib import Path
from collections import defaultdict

def compute_group_standings():
    """計算每組積分表"""
    path = Path(__file__).parent.parent / "data" / "matches_104.json"
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    matches = data['matches']
    
    # 只看小組賽
    group_matches = [m for m in matches if m.get('stage') == '小組賽' and m.get('status') == 'finished']
    
    # 組別對應
    groups = {}
    
    for m in group_matches:
        group = m.get('group')
        if not group:
            continue
        
        if group not in groups:
            groups[group] = {}
        
        home = m['home_team']
        away = m['away_team']
        home_score = m['home_score']
        away_score = m['away_score']
        
        # 初始化隊伍
        if home not in groups[group]:
            groups[group][home] = {'points': 0, 'gd': 0, 'goals_for': 0, 'goals_against': 0}
        if away not in groups[group]:
            groups[group][away] = {'points': 0, 'gd': 0, 'goals_for': 0, 'goals_against': 0}
        
        # 更新進球
        groups[group][home]['goals_for'] += home_score
        groups[group][home]['goals_against'] += away_score
        groups[group][away]['goals_for'] += away_score
        groups[group][away]['goals_against'] += home_score
        
        # 更新淨勝球
        groups[group][home]['gd'] += home_score - away_score
        groups[group][away]['gd'] += away_score - home_score
        
        # 更新積分
        if home_score > away_score:
            groups[group][home]['points'] += 3
        elif home_score < away_score:
            groups[group][away]['points'] += 3
        else:
            groups[group][home]['points'] += 1
            groups[group][away]['points'] += 1
    
    # 輸出積分表
    print("=" * 100)
    print("World Cup 2026 小組賽積分表")
    print("=" * 100)
    
    third_place_teams = []
    
    for group_name in sorted(groups.keys()):
        group_teams = groups[group_name]
        
        # 排序：積分 > 淨勝球 > 進球
        sorted_teams = sorted(
            group_teams.items(),
            key=lambda x: (x[1]['points'], x[1]['gd'], x[1]['goals_for']),
            reverse=True
        )
        
        print(f"\n{group_name} 組:")
        print("-" * 60)
        print(f"{'排名':<4} {'隊伍':<15} {'積分':<6} {'淨勝球':<8} {'進球':<6} {'失球':<6}")
        print("-" * 60)
        
        for rank, (team, stats) in enumerate(sorted_teams, 1):
            print(f"{rank:<4} {team:<15} {stats['points']:<6} {stats['gd']:<+8} {stats['goals_for']:<6} {stats['goals_against']:<6}")
            
            # 收集第三名
            if rank == 3:
                third_place_teams.append({
                    'group': group_name,
                    'team': team,
                    'points': stats['points'],
                    'gd': stats['gd'],
                    'goals_for': stats['goals_for']
                })
    
    # 排序第三名
    third_place_teams.sort(key=lambda x: (x['points'], x['gd'], x['goals_for']), reverse=True)
    
    print("\n" + "=" * 100)
    print("各組第三名排名（前 8 晉級）")
    print("=" * 100)
    print(f"{'排名':<4} {'隊伍':<15} {'組別':<4} {'積分':<6} {'淨勝球':<8}")
    print("-" * 60)
    
    for rank, team in enumerate(third_place_teams, 1):
        status = "[OK]" if rank <= 8 else "[X]"
        print(f"{rank:<4} {team['team']:<15} {team['group']:<4} {team['points']:<6} {team['gd']:<+8} {status}")
    
    # 晉級隊伍
    print("\n" + "=" * 100)
    print("晉級隊伍（32 強）")
    print("=" * 100)
    
    qualified = []
    for group_name in sorted(groups.keys()):
        group_teams = groups[group_name]
        sorted_teams = sorted(
            group_teams.items(),
            key=lambda x: (x[1]['points'], x[1]['gd'], x[1]['goals_for']),
            reverse=True
        )
        
        # 前兩名
        qualified.append({'team': sorted_teams[0][0], 'group': group_name, 'position': 1})
        qualified.append({'team': sorted_teams[1][0], 'group': group_name, 'position': 2})
    
    # 加入前 8 第三名
    for i, team in enumerate(third_place_teams[:8]):
        qualified.append({'team': team['team'], 'group': team['group'], 'position': 3})
    
    print(f"共 {len(qualified)} 支隊伍晉級")
    
    return groups, qualified

if __name__ == "__main__":
    groups, qualified = compute_group_standings()