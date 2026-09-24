"""
滾動式更新管線 (Rolling Update Pipeline)
=========================================

整合：數據抓取 → 交叉驗證 → 連鎖修復 → 預測重建 → 日誌記錄

核心流程：
1. 抓取最新比賽結果（中文維基 + 英文維基 cross-validation）
2. 更新 matches_104.json
3. 回頭驗證所有已完賽場次的數據一致性（cross_validator）
4. 連鎖驗證：修正某場後，檢查依賴它的後續場次
5. 重建滾動預測（rolling_prediction）
6. 記錄完整日誌

使用方式：
  python engine/rolling_update.py                    # 全量更新
  python engine/rolling_update.py --match 95         # 只更新指定場次
  python engine/rolling_update.py --validate-only   # 只驗證不抓取
  python engine/rolling_update.py --dry-run          # 預演不寫入
"""
import json
import sys
import copy
import time
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

# Import modules
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
sys.path.insert(0, str(BASE_DIR / "engine"))

from cross_validator import (
    load_matches, save_matches, load_teams, get_match_by_id,
    compute_winner, get_loser, validate_match, apply_fixes,
    validate_all, validate_from, cascade_validate, save_validation_log,
    BRACKET_DEPENDENCIES
)

# Import scraper for fetching results
try:
    from wiki_scraper import get_match_result_multi_source, fetch_wiki_html, parse_match_score
except ImportError:
    print("⚠️ wiki_scraper 不可用，將只做驗證模式")
    get_match_result_multi_source = None


class RollingUpdatePipeline:
    """滾動式更新管線：抓取 → 驗證 → 修復 → 預測重建"""
    
    def __init__(self, dry_run=False):
        self.data = load_matches()
        self.matches = self.data['matches']
        self.teams_data = load_teams()
        self.dry_run = dry_run
        self.report = {
            'timestamp': datetime.now().astonezone().isoformat(),
            'fetched': 0,
            'updated': 0,
            'validated': 0,
            'fixed': 0,
            'cascade_fixed': 0,
            'predictions_rebuilt': 0,
            'errors': [],
            'details': [],
        }
    
    def backup(self):
        """建立備份"""
        if self.dry_run:
            print("  [DRY RUN] 跳過備份")
            return
        backup_path = DATA_DIR / f"matches_104_backup_rolling_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        print(f"  💾 備份: {backup_path}")
        return backup_path
    
    def fetch_and_update_match(self, match):
        """
        抓取單場比賽結果並更新。
        回傳 (updated: bool, changes: dict)
        """
        mid = match['match_id']
        home = match['home_team']
        away = match['away_team']
        
        # 跳過已完賽場次（不重複抓取，除非 --force）
        if match.get('status') == 'finished':
            return False, {}
        
        if not get_match_result_multi_source:
            return False, {'error': 'scraper unavailable'}
        
        try:
            is_knockout = match.get('match_id', 0) >= 73
            result = get_match_result_multi_source(
                home_team=home,
                away_team=away,
                match_date=match.get('date', ''),
                match_time=match.get('time_taiwan', ''),
                is_knockout=is_knockout,
            )
        except Exception as e:
            self.report['errors'].append(f"#{mid} fetch error: {str(e)}")
            return False, {'error': str(e)}
        
        self.report['fetched'] += 1
        
        if result.get('status') != 'finished':
            return False, {}
        
        changes = {}
        old_hs = match.get('home_score')
        old_as = match.get('away_score')
        new_hs = result.get('home_score')
        new_as = result.get('away_score')
        
        # 比對變化
        if old_hs != new_hs:
            changes['home_score'] = {'old': old_hs, 'new': new_hs}
        if old_as != new_as:
            changes['away_score'] = {'old': old_as, 'new': new_as}
        
        old_status = match.get('status')
        if old_status != 'finished':
            changes['status'] = {'old': old_status, 'new': 'finished'}
        
        # PK / extra_time
        if result.get('penalty_home') is not None:
            changes['penalty_home'] = {'old': match.get('penalty_home'), 'new': result['penalty_home']}
            changes['penalty_away'] = {'old': match.get('penalty_away'), 'new': result['penalty_away']}
        
        if result.get('extra_time'):
            changes['extra_time'] = {'old': match.get('extra_time'), 'new': True}
        
        # 計算 winner
        temp_match = copy.deepcopy(match)
        temp_match['home_score'] = new_hs
        temp_match['away_score'] = new_as
        temp_match['status'] = 'finished'
        if result.get('penalty_home') is not None:
            temp_match['penalty_home'] = result['penalty_home']
            temp_match['penalty_away'] = result['penalty_away']
        
        computed_winner, reason = compute_winner(temp_match)
        old_winner = match.get('winner')
        if computed_winner != old_winner:
            changes['winner'] = {'old': old_winner, 'new': computed_winner, 'reason': reason}
        
        # 應用更新
        if changes and not self.dry_run:
            match['home_score'] = new_hs
            match['away_score'] = new_as
            match['status'] = 'finished'
            if result.get('penalty_home') is not None:
                match['penalty_home'] = result['penalty_home']
                match['penalty_away'] = result['penalty_away']
            if result.get('extra_time'):
                match['extra_time'] = True
            if computed_winner:
                match['winner'] = computed_winner
            
            self.report['updated'] += 1
            self.report['details'].append({
                'match_id': mid,
                'home': home,
                'away': away,
                'score': f"{new_hs}-{new_as}",
                'winner': computed_winner,
                'changes': changes,
            })
            
            print(f"  📥 #{mid}: {home} {new_hs}-{new_as} {away} → winner={computed_winner}")
        elif changes and self.dry_run:
            print(f"  [DRY RUN] #{mid}: {home} {new_hs}-{new_as} {away} → winner={computed_winner}")
        
        return bool(changes), changes
    
    def validate_previous_matches(self, start_id, depth=None):
        """
        回頭驗證：從 start_id 往回檢查已完賽場次。
        depth=None 表示檢查所有已完賽場次。
        depth=N 表示只檢查最近 N 場已完賽場次。
        """
        print(f"\n{'='*60}")
        print(f"🔍 回頭驗證 — 從 #{start_id-1} 往回檢查")
        print(f"{'='*60}")
        
        to_validate = [
            m for m in self.matches
            if m['match_id'] < start_id and m.get('status') == 'finished'
        ]
        to_validate.sort(key=lambda m: -m['match_id'])
        
        if depth:
            to_validate = to_validate[:depth]
        
        fixed_count = 0
        for match in to_validate:
            result = validate_match(match, verbose=True)
            self.report['validated'] += 1
            
            if not result['valid'] and result['fixes']:
                if not self.dry_run:
                    print(f"\n  🔧 修正 #{match['match_id']}:")
                    apply_fixes(match, result['fixes'])
                    fixed_count += 1
                    self.report['fixed'] += 1
                    
                    # 連鎖驗證
                    cascade_result = cascade_validate(
                        self.matches, match['match_id'],
                        auto_fix=not self.dry_run, verbose=True
                    )
                    self.report['cascade_fixed'] += cascade_result['fixed']
                else:
                    print(f"  [DRY RUN] 需要修正 #{match['match_id']}: {result['issues']}")
        
        print(f"\n  📊 回頭驗證: 檢查 {len(to_validate)} 場, 修正 {fixed_count} 場")
        return fixed_count
    
    def full_validate_and_fix(self):
        """全場次驗證 + 修復 + 連鎖"""
        print(f"\n{'='*60}")
        print(f"🔍 全場次交叉驗證")
        print(f"{'='*60}")
        
        if not self.dry_run:
            report = validate_all(self.matches, auto_fix=True, verbose=True)
        else:
            report = validate_all(self.matches, auto_fix=False, verbose=True)
        
        self.report['validated'] += report['valid'] + report['invalid']
        self.report['fixed'] += report['fixed']
        
        return report
    
    def rebuild_predictions(self):
        """重建滾動預測"""
        print(f"\n{'='*60}")
        print(f"📊 重建滾動預測")
        print(f"{'='*60}")
        
        if self.dry_run:
            print("  [DRY RUN] 跳過預測重建")
            return
        
        try:
            # 動態 import rolling_prediction（它會直接修改 JSON）
            # 我們已經在記憶體中操作，所以先保存再跑
            save_matches(self.data)
            
            # 重新載入並執行 rolling_prediction
            import importlib
            import rolling_prediction
            importlib.reload(rolling_prediction)
            
            # 重新載入修改後的數據
            self.data = load_matches()
            self.matches = self.data['matches']
            
            self.report['predictions_rebuilt'] = 1
            print("  ✅ 滾動預測已重建")
        except Exception as e:
            self.report['errors'].append(f"rolling_prediction error: {str(e)}")
            print(f"  ❌ 滾動預測重建失敗: {e}")
    
    def save(self):
        """保存數據"""
        if self.dry_run:
            print("\n  [DRY RUN] 跳過保存")
            return
        
        save_matches(self.data)
        print(f"\n  💾 matches_104.json 已保存")
        
        # 物理驗證
        verify = load_matches()
        print(f"  🔍 物理驗證: matches={len(verify['matches'])} 場")
    
    def save_log(self):
        """儲存管線日誌"""
        save_validation_log(self.report, extra_info={'pipeline': 'rolling_update'})
    
    def run_full(self, fetch=True, validate=True, rebuild=True):
        """
        完整管線執行：
        1. 備份
        2. 抓取最新結果
        3. 全場次交叉驗證 + 修復
        4. 回頭驗證
        5. 連鎖驗證
        6. 重建預測
        7. 保存 + 日誌
        """
        print("=" * 60)
        print("🚀 滾動式更新管線啟動")
        print(f"  模式: {'DRY RUN' if self.dry_run else 'LIVE'}")
        print(f"  抓取: {fetch} | 驗證: {validate} | 預測重建: {rebuild}")
        print("=" * 60)
        
        # Step 1: 備份
        self.backup()
        
        # Step 2: 抓取最新結果
        if fetch:
            print(f"\n{'='*60}")
            print("📥 抓取最新比賽結果")
            print(f"{'='*60}")
            
            # 找所有未完賽場次（或指定場次）
            to_fetch = [m for m in self.matches if m.get('status') != 'finished']
            
            for match in to_fetch:
                self.fetch_and_update_match(match)
        
        # Step 3: 全場次驗證
        if validate:
            self.full_validate_and_fix()
        
        # Step 4: 保存
        self.save()
        
        # Step 5: 重建預測
        if rebuild:
            self.rebuild_predictions()
        
        # Step 6: 最終驗證
        if validate and rebuild:
            print(f"\n{'='*60}")
            print("🔍 預測重建後最終驗證")
            print(f"{'='*60}")
            final_report = validate_all(self.matches, auto_fix=not self.dry_run, verbose=False)
            if final_report['invalid'] > 0:
                print(f"  ⚠️ 仍有 {final_report['invalid']} 場不一致")
                if not self.dry_run:
                    save_matches(self.data)
            else:
                print(f"  ✅ 全部 {final_report['total']} 場一致")
        
        # Step 7: 日誌
        self.save_log()
        
        # Summary
        print(f"\n{'='*60}")
        print(f"📊 管線執行完畢")
        print(f"{'='*60}")
        print(f"  抓取: {self.report['fetched']}")
        print(f"  更新: {self.report['updated']}")
        print(f"  驗證: {self.report['validated']}")
        print(f"  修正: {self.report['fixed']}")
        print(f"  連鎖修正: {self.report['cascade_fixed']}")
        print(f"  預測重建: {self.report['predictions_rebuilt']}")
        if self.report['errors']:
            print(f"  ❌ 錯誤: {len(self.report['errors'])}")
            for e in self.report['errors']:
                print(f"    - {e}")
        
        return self.report
    
    def run_single(self, match_id, validate_prev=True, rebuild=True):
        """
        更新單場比賽 + 回頭驗證 + 連鎖驗證 + 預測重建
        """
        print("=" * 60)
        print(f"🚀 滾動式更新 — 單場 #{match_id}")
        print(f"  模式: {'DRY RUN' if self.dry_run else 'LIVE'}")
        print("=" * 60)
        
        match = get_match_by_id(self.matches, match_id)
        if not match:
            print(f"  ❌ 找不到場次 #{match_id}")
            return
        
        # Step 1: 備份
        self.backup()
        
        # Step 2: 抓取結果
        print(f"\n📥 抓取 #{match_id}: {match['home_team']} vs {match['away_team']}")
        updated, changes = self.fetch_and_update_match(match)
        
        # Step 3: 回頭驗證
        if validate_prev:
            self.validate_previous_matches(match_id)
        
        # Step 4: 連鎖驗證（往前檢查依賴此場的後續場次）
        if updated or changes:
            cascade_validate(self.matches, match_id, auto_fix=not self.dry_run, verbose=True)
        
        # Step 5: 保存
        self.save()
        
        # Step 6: 重建預測
        if rebuild and (updated or changes):
            self.rebuild_predictions()
        
        # Step 7: 日誌
        self.save_log()
        
        return self.report
    
    def run_validate_only(self):
        """只驗證不抓取"""
        print("=" * 60)
        print("🔍 純驗證模式")
        print(f"  模式: {'DRY RUN' if self.dry_run else 'LIVE'}")
        print("=" * 60)
        
        self.backup()
        self.full_validate_and_fix()
        self.save()
        self.save_log()
        
        return self.report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='滾動式更新管線')
    parser.add_argument('--match', type=int, help='只更新指定場次')
    parser.add_argument('--validate-only', action='store_true', help='只驗證不抓取')
    parser.add_argument('--dry-run', action='store_true', help='預演不寫入')
    parser.add_argument('--no-fetch', action='store_true', help='跳過抓取')
    parser.add_argument('--no-validate', action='store_true', help='跳過驗證')
    parser.add_argument('--no-rebuild', action='store_true', help='跳過預測重建')
    args = parser.parse_args()
    
    pipeline = RollingUpdatePipeline(dry_run=args.dry_run)
    
    if args.validate_only:
        pipeline.run_validate_only()
    elif args.match:
        pipeline.run_single(
            args.match,
            validate_prev=not args.no_validate,
            rebuild=not args.no_rebuild,
        )
    else:
        pipeline.run_full(
            fetch=not args.no_fetch,
            validate=not args.no_validate,
            rebuild=not args.no_rebuild,
        )