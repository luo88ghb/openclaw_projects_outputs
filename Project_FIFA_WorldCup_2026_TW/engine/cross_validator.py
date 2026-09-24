"""
滾動式交叉驗證引擎 (Cross-Validation Engine)
============================================

核心設計理念：
1. 每次更新一場比賽結果時，自動回頭驗證「上一場已完成比賽」的數據一致性
2. 驗證維度：比分、winner、extra_time、PK、status、隊伍名稱
3. 發現不一致時：自動修正 + 記錄修正日誌 + 連鎖檢查受影響的後續場次
4. 連鎖修復：修正 #N 場後，檢查依賴 #N 勝方的 #N+1 場隊伍是否正確

驗證流程：
  update_match(N) →
    validate_match(N-1) → 若不一致 → fix_match(N-1) →
      validate_match(N-2) → 若不一致 → fix_match(N-2) →
        ...直到最早已完賽場次
  然後 → cascade_check(N) → 檢查依賴 N 場結果的後續場次隊伍名稱

適用範圍：#1-#104 全部場次
"""
import json
import sys
import copy
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MATCHES_PATH = DATA_DIR / "matches_104.json"
TEAMS_PATH = DATA_DIR / "teams.json"
VALIDATION_LOG = DATA_DIR / "validation_log.json"

# Bracket structure: which matches depend on which
# {match_id: (source_match_id_1, source_match_id_2, type)}
# type='winner' means use winner of source match
# type='loser' means use loser of source match
BRACKET_DEPENDENCIES = {
    # 16強: from 32強 winners
    89: (74, 77, 'winner', 'winner'),
    90: (73, 75, 'winner', 'winner'),
    91: (76, 78, 'winner', 'winner'),
    92: (79, 80, 'winner', 'winner'),
    93: (83, 84, 'winner', 'winner'),
    94: (81, 82, 'winner', 'winner'),
    95: (86, 88, 'winner', 'winner'),
    96: (85, 87, 'winner', 'winner'),
    # 8強: from 16強 winners
    97: (89, 90, 'winner', 'winner'),
    98: (93, 94, 'winner', 'winner'),
    99: (91, 92, 'winner', 'winner'),
    100: (95, 96, 'winner', 'winner'),
    # 4強: from 8強 winners
    101: (97, 98, 'winner', 'winner'),
    102: (99, 100, 'winner', 'winner'),
    # 季軍戰: 4強 losers
    103: (101, 102, 'loser', 'loser'),
    # 決賽: 4強 winners
    104: (101, 102, 'winner', 'winner'),
}

# Stage boundaries
GROUP_STAGE_END = 72
R32_START = 73
R32_END = 88
R16_START = 89
R16_END = 96
QF_START = 97
QF_END = 100
SF_START = 101
SF_END = 102
FINAL_START = 103
FINAL_END = 104


def load_matches():
    with open(MATCHES_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_matches(data):
    with open(MATCHES_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_teams():
    with open(TEAMS_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_match_by_id(matches, match_id):
    for m in matches:
        if m['match_id'] == match_id:
            return m
    return None


def compute_winner(match):
    """
    根據比分、PK、加時賽計算正確的 winner。
    回傳 (winner_name, reason) 或 (None, reason)
    """
    if match.get('status') != 'finished':
        return None, 'not_finished'
    
    hs = match.get('home_score')
    aws = match.get('away_score')
    
    if hs is None or aws is None:
        return None, 'no_score'
    
    # PK 場合
    pk_h = match.get('penalty_home')
    pk_a = match.get('penalty_away')
    if pk_h is not None and pk_a is not None:
        if pk_h > pk_a:
            return match['home_team'], f'PK {pk_h}-{pk_a}'
        elif pk_a > pk_h:
            return match['away_team'], f'PK {pk_h}-{pk_a}'
        else:
            return None, f'PK tie {pk_h}-{pk_a} (invalid)'
    
    # 一般場次
    if hs > aws:
        return match['home_team'], f'regular {hs}-{aws}'
    elif aws > hs:
        return match['away_team'], f'regular {hs}-{aws}'
    else:
        # 和局：小組賽合理，淘汰賽不合理（應該有 PK 或加時賽）
        if match.get('stage') == '小組賽':
            return None, f'draw {hs}-{aws}'
        else:
            # 淘汰賽平局但沒有 PK 資料 → 數據可能有缺失
            return None, f'knockout_draw_no_pk {hs}-{aws}'


def get_loser(match):
    """取得敗方"""
    winner = match.get('winner')
    if not winner:
        computed, _ = compute_winner(match)
        winner = computed
    if not winner:
        return None
    return match['away_team'] if winner == match['home_team'] else match['home_team']


def validate_match(match, verbose=True):
    """
    驗證單場比賽的數據一致性。
    回傳 dict: {
        'valid': bool,
        'issues': [str],  # 問題描述列表
        'fixes': [dict],  # 建議修正列表
    }
    """
    issues = []
    fixes = []
    mid = match['match_id']
    
    # 1. status=finished 但比分為 None
    if match.get('status') == 'finished':
        if match.get('home_score') is None or match.get('away_score') is None:
            issues.append(f"#{mid}: status=finished 但比分為 None (hs={match.get('home_score')}, aws={match.get('away_score')})")
            # 無法自動修復，需要外部數據
    
    # 2. 有比分但 status != finished
    if match.get('home_score') is not None and match.get('away_score') is not None:
        if match.get('status') != 'finished':
            issues.append(f"#{mid}: 有比分 {match['home_score']}-{match['away_score']} 但 status={match.get('status')}")
            fixes.append({'field': 'status', 'old': match.get('status'), 'new': 'finished'})
    
    # 3. winner 一致性
    if match.get('status') == 'finished' and match.get('home_score') is not None and match.get('away_score') is not None:
        computed_winner, reason = compute_winner(match)
        stored_winner = match.get('winner')
        
        if computed_winner is None and match.get('stage') != '小組賽':
            # 淘汰賽應該有 winner
            if match.get('home_score') == match.get('away_score'):
                issues.append(f"#{mid}: 淘汰賽平局 {match['home_score']}-{match['away_score']} 但無 PK 資料")
        elif computed_winner is None and match.get('stage') == '小組賽':
            # 小組賽平局：winner 應為 null
            if stored_winner is not None:
                issues.append(f"#{mid}: 小組賽平局但 winner={stored_winner} (應為 null)")
                fixes.append({'field': 'winner', 'old': stored_winner, 'new': None})
        elif computed_winner is not None:
            if stored_winner != computed_winner:
                issues.append(f"#{mid}: winner 不一致 — stored={stored_winner}, computed={computed_winner} ({reason})")
                fixes.append({'field': 'winner', 'old': stored_winner, 'new': computed_winner})
    
    # 4. 小組賽不該有 PK 資料
    if match.get('stage') == '小組賽':
        if match.get('penalty_home') is not None or match.get('penalty_away') is not None:
            issues.append(f"#{mid}: 小組賽不該有 PK 資料 (pk_h={match.get('penalty_home')}, pk_a={match.get('penalty_away')})")
            fixes.append({'field': 'penalty_home', 'old': match.get('penalty_home'), 'new': None})
            fixes.append({'field': 'penalty_away', 'old': match.get('penalty_away'), 'new': None})
    
    # 5. 淘汰賽隊伍名稱驗證（檢查是否為佔位符）
    if match.get('match_id', 0) >= R32_START:
        home = match.get('home_team', '')
        away = match.get('away_team', '')
        if '組' in home and '第' in home:
            issues.append(f"#{mid}: home_team 仍為佔位符 '{home}'")
        if '組' in away and '第' in away:
            issues.append(f"#{mid}: away_team 仍為佔位符 '{away}'")
    
    # 6. bracket 一致性：淘汰賽隊伍應為來源場次的勝方/敗方
    mid_int = match.get('match_id', 0)
    if mid_int in BRACKET_DEPENDENCIES:
        src1, src2, type1, type2 = BRACKET_DEPENDENCIES[mid_int]
        matches_list = load_matches()['matches']
        m_src1 = get_match_by_id(matches_list, src1)
        m_src2 = get_match_by_id(matches_list, src2)
        
        if m_src1 and m_src2 and m_src1.get('status') == 'finished' and m_src2.get('status') == 'finished':
            # 來源場次都已完成，驗證隊伍名稱
            if type1 == 'winner':
                expected_home, _ = compute_winner(m_src1)
            else:
                expected_home = get_loser(m_src1)
            if type2 == 'winner':
                expected_away, _ = compute_winner(m_src2)
            else:
                expected_away = get_loser(m_src2)
            
            if expected_home and expected_home != match.get('home_team'):
                issues.append(f"#{mid}: home_team={match.get('home_team')} 但來源 #{src1} {type1}={expected_home}")
                fixes.append({'field': 'home_team', 'old': match.get('home_team'), 'new': expected_home})
            if expected_away and expected_away != match.get('away_team'):
                issues.append(f"#{mid}: away_team={match.get('away_team')} 但來源 #{src2} {type2}={expected_away}")
                fixes.append({'field': 'away_team', 'old': match.get('away_team'), 'new': expected_away})
    
    valid = len(issues) == 0
    if verbose and issues:
        print(f"  {'❌' if not valid else '✅'} #{mid} {match.get('home_team','?')} vs {match.get('away_team','?')}")
        for issue in issues:
            print(f"    ⚠️ {issue}")
        if fixes:
            print(f"    🔧 建議修正: {len(fixes)} 項")
    
    return {'valid': valid, 'issues': issues, 'fixes': fixes}


def apply_fixes(match, fixes):
    """應用修正到 match 物件"""
    for fix in fixes:
        field = fix['field']
        old_val = fix['old']
        new_val = fix['new']
        if new_val is None:
            match.pop(field, None)
        else:
            match[field] = new_val
        print(f"    ✅ {field}: {old_val} → {new_val}")


def validate_all(matches, auto_fix=True, verbose=True):
    """
    驗證全部場次，可選擇自動修復。
    回傳驗證報告。
    """
    report = {
        'total': len(matches),
        'valid': 0,
        'invalid': 0,
        'fixed': 0,
        'unfixable': 0,
        'issues_detail': [],
        'fixes_applied': [],
        'cascade_triggers': [],  # 修正後需要連鎖檢查的場次
    }
    
    print("=" * 60)
    print("🔍 滾動式交叉驗證 — 全場次掃描")
    print("=" * 60)
    
    for match in matches:
        result = validate_match(match, verbose=verbose)
        
        if result['valid']:
            report['valid'] += 1
        else:
            report['invalid'] += 1
            report['issues_detail'].append({
                'match_id': match['match_id'],
                'issues': result['issues'],
                'fixes': result['fixes'],
            })
            
            if auto_fix and result['fixes']:
                print(f"\n  🔧 修正 #{match['match_id']}:")
                apply_fixes(match, result['fixes'])
                report['fixes_applied'].append({
                    'match_id': match['match_id'],
                    'fixes': result['fixes'],
                })
                report['fixed'] += 1
                
                # 標記需要連鎖檢查的場次
                mid = match['match_id']
                for dependent_mid, deps in BRACKET_DEPENDENCIES.items():
                    if mid in deps[:2]:
                        report['cascade_triggers'].append(dependent_mid)
            else:
                report['unfixable'] += 1
    
    # 連鎖驗證
    if auto_fix and report['cascade_triggers']:
        print(f"\n{'='*60}")
        print(f"🔗 連鎖驗證 — 檢查受影響的後續場次")
        print(f"{'='*60}")
        
        cascade_checked = set()
        for cascade_mid in sorted(set(report['cascade_triggers'])):
            if cascade_mid in cascade_checked:
                continue
            cascade_match = get_match_by_id(matches, cascade_mid)
            if cascade_match:
                cascade_result = validate_match(cascade_match, verbose=True)
                if not cascade_result['valid'] and cascade_result['fixes']:
                    print(f"\n  🔧 連鎖修正 #{cascade_mid}:")
                    apply_fixes(cascade_match, cascade_result['fixes'])
                    report['fixes_applied'].append({
                        'match_id': cascade_mid,
                        'fixes': cascade_result['fixes'],
                        'cascade': True,
                    })
                    report['fixed'] += 1
                cascade_checked.add(cascade_mid)
    
    # Summary
    print(f"\n{'='*60}")
    print(f"📊 驗證報告")
    print(f"{'='*60}")
    print(f"  總場次: {report['total']}")
    print(f"  ✅ 一致: {report['valid']}")
    print(f"  ❌ 不一致: {report['invalid']}")
    print(f"  🔧 已修正: {report['fixed']}")
    print(f"  ⛔ 無法自動修復: {report['unfixable']}")
    
    if report['unfixable'] > 0:
        print(f"\n  ⛔ 需要外部數據修復的場次:")
        for d in report['issues_detail']:
            if not d['fixes']:
                print(f"    #{d['match_id']}: {d['issues']}")
    
    return report


def validate_from(matches, start_match_id, auto_fix=True, verbose=True):
    """
    從指定場次開始，往回驗證所有已完賽場次。
    用於「更新 #N 場後，回頭驗證 #N-1, #N-2, ...」
    """
    # 找出所有 match_id < start_match_id 且已完賽的場次，按 ID 降序
    to_validate = [
        m for m in matches 
        if m['match_id'] < start_match_id 
        and m.get('status') == 'finished'
    ]
    to_validate.sort(key=lambda m: -m['match_id'])
    
    print(f"\n{'='*60}")
    print(f"🔍 回頭驗證 — 從 #{start_match_id-1} 往回檢查 {len(to_validate)} 場")
    print(f"{'='*60}")
    
    report = {'checked': 0, 'valid': 0, 'fixed': 0, 'issues': []}
    
    for match in to_validate:
        result = validate_match(match, verbose=verbose)
        report['checked'] += 1
        
        if result['valid']:
            report['valid'] += 1
        else:
            if auto_fix and result['fixes']:
                print(f"\n  🔧 修正 #{match['match_id']}:")
                apply_fixes(match, result['fixes'])
                report['fixed'] += 1
            report['issues'].append({
                'match_id': match['match_id'],
                'issues': result['issues'],
            })
    
    print(f"\n  📊 回頭驗證: 檢查 {report['checked']} 場, ✅ {report['valid']}, 🔧 {report['fixed']}")
    return report


def cascade_validate(matches, match_id, auto_fix=True, verbose=True):
    """
    連鎖驗證：修正 #N 場後，檢查依賴 #N 的所有後續場次。
    遞迴檢查直到沒有依賴場次。
    """
    affected = set()
    
    def find_dependents(mid):
        for dep_mid, deps in BRACKET_DEPENDENCIES.items():
            if mid in deps[:2] and dep_mid not in affected:
                affected.add(dep_mid)
                find_dependents(dep_mid)  # 遞迴
    
    find_dependents(match_id)
    
    if not affected:
        return {'checked': 0, 'fixed': 0}
    
    print(f"\n  🔗 連鎖驗證 — #{match_id} 影響 {len(affected)} 場: {sorted(affected)}")
    
    fixed_count = 0
    for dep_mid in sorted(affected):
        dep_match = get_match_by_id(matches, dep_mid)
        if not dep_match:
            continue
        result = validate_match(dep_match, verbose=verbose)
        if not result['valid'] and result['fixes'] and auto_fix:
            print(f"\n  🔧 連鎖修正 #{dep_mid}:")
            apply_fixes(dep_match, result['fixes'])
            fixed_count += 1
    
    return {'checked': len(affected), 'fixed': fixed_count}


def save_validation_log(report, extra_info=None):
    """儲存驗證日誌"""
    log_entry = {
        'timestamp': datetime.now().astimezone().isoformat(),
        'report': report,
        'extra_info': extra_info or {},
    }
    
    # 讀取現有日誌
    logs = []
    if VALIDATION_LOG.exists():
        try:
            with open(VALIDATION_LOG, 'r', encoding='utf-8') as f:
                logs = json.load(f)
                if not isinstance(logs, list):
                    logs = [logs]
        except:
            logs = []
    
    logs.append(log_entry)
    
    # 保留最近 100 筆
    if len(logs) > 100:
        logs = logs[-100:]
    
    with open(VALIDATION_LOG, 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)
    
    print(f"  📝 驗證日誌已儲存: {VALIDATION_LOG}")


def full_validation(auto_fix=True, save=True):
    """
    完整驗證流程：
    1. 全場次掃描 + 修正
    2. 連鎖驗證
    3. 儲存結果
    """
    data = load_matches()
    matches = data['matches']
    
    # 備份
    if auto_fix:
        backup_path = DATA_DIR / f"matches_104_backup_pre_validation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"  💾 備份: {backup_path}")
    
    report = validate_all(matches, auto_fix=auto_fix, verbose=True)
    
    if save:
        save_validation_log(report)
    
    if auto_fix:
        save_matches(data)
        print(f"\n  💾 matches_104.json 已更新")
    
    # 物理驗證
    verify_data = load_matches()
    print(f"\n  🔍 物理驗證: matches={len(verify_data['matches'])} 場")
    
    return report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='滾動式交叉驗證引擎')
    parser.add_argument('--no-fix', action='store_true', help='只驗證不修復')
    parser.add_argument('--from-id', type=int, help='從指定場次往回驗證')
    parser.add_argument('--cascade', type=int, help='連鎖驗證指定場次的後續場次')
    parser.add_argument('--no-save', action='store_true', help='不儲存結果')
    args = parser.parse_args()
    
    if args.from_id:
        data = load_matches()
        validate_from(data['matches'], args.from_id, auto_fix=not args.no_fix, verbose=True)
        if not args.no_save:
            save_matches(data)
    elif args.cascade:
        data = load_matches()
        cascade_validate(data['matches'], args.cascade, auto_fix=not args.no_fix, verbose=True)
        if not args.no_save:
            save_matches(data)
    else:
        full_validation(auto_fix=not args.no_fix, save=not args.no_save)