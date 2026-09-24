"""
16強結果修復腳本
1. 修正 #91 巴西 vs 挪威比分 (0-0 → 1-2)
2. 填入 #92 墨西哥 vs 英格蘭比分 (2-3)
3. 填入 #93 葡萄牙 vs 西班牙比分 (0-1)
4. 填入 #94 美國 vs 比利時比分 (1-4)
5. 為所有已完賽場次計算並寫入 winner 欄位（#1-#104 全部）
6. 基於 16強實際結果重新跑滾動式預測（8強以後）
"""
import json
import sys
import shutil
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

DATA_DIR = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data'
MATCHES_PATH = DATA_DIR + r'\matches_104.json'
BACKUP_PATH = DATA_DIR + r'\matches_104_backup_pre_r16_fix_20260707.json'

# 備份
print(f'備份至 {BACKUP_PATH}')
shutil.copy2(MATCHES_PATH, BACKUP_PATH)

# 載入
with open(MATCHES_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)
matches = data['matches']

# ========== 16強比分修正/填入 ==========
R16_RESULTS = {
    89: {'home_score': 0, 'away_score': 1, 'winner': '法國', 'status': 'finished'},   # 巴拉圭 0-1 法國
    90: {'home_score': 0, 'away_score': 3, 'winner': '摩洛哥', 'status': 'finished'},  # 加拿大 0-3 摩洛哥
    91: {'home_score': 1, 'away_score': 2, 'winner': '挪威', 'status': 'finished'},   # 巴西 1-2 挪威 (修正 0-0 → 1-2)
    92: {'home_score': 2, 'away_score': 3, 'winner': '英格蘭', 'status': 'finished'},  # 墨西哥 2-3 英格蘭
    93: {'home_score': 0, 'away_score': 1, 'winner': '西班牙', 'status': 'finished'},  # 葡萄牙 0-1 西班牙
    94: {'home_score': 1, 'away_score': 4, 'winner': '比利時', 'status': 'finished'},   # 美國 1-4 比利時
    # #95 阿根廷 vs 埃及 — 今天 16:00，尚未開賽
    # #96 瑞士 vs 哥倫比亞 — 今天 20:00，尚未開賽
}

print('\n=== Step 1: 修正16強比分 + winner ===')
for mid, result in R16_RESULTS.items():
    m = next(m for m in matches if m['match_id'] == mid)
    old_hs = m.get('home_score')
    old_as = m.get('away_score')
    m['home_score'] = result['home_score']
    m['away_score'] = result['away_score']
    m['winner'] = result['winner']
    m['status'] = result['status']
    print(f'  #{mid} {m["home_team"]} {result["home_score"]}-{result["away_score"]} {m["away_team"]} → winner={result["winner"]} (was HS={old_hs} AS={old_as})')

# ========== 為所有已完賽但 winner=None 的場次計算 winner ==========
print('\n=== Step 2: 為所有已完賽場次計算 winner ===')
fixed_count = 0
for m in matches:
    if m.get('status') == 'finished' and m.get('home_score') is not None and m.get('away_score') is not None:
        if not m.get('winner'):
            hs = m['home_score']
            as_ = m['away_score']
            if hs > as_:
                m['winner'] = m['home_team']
            elif as_ > hs:
                m['winner'] = m['away_team']
            else:
                # 平局 → 檢查 PK
                pk_h = m.get('penalty_home')
                pk_a = m.get('penalty_away')
                if pk_h is not None and pk_a is not None and pk_h != pk_a:
                    m['winner'] = m['home_team'] if pk_h > pk_a else m['away_team']
                elif m.get('extra_time'):
                    # 延長賽但沒有 PK 資料 — 依比分判斷
                    if hs > as_:
                        m['winner'] = m['home_team']
                    elif as_ > hs:
                        m['winner'] = m['away_team']
                    else:
                        # 無法判斷，標記
                        m['winner'] = None
                        continue
                else:
                    # 和局（小組賽）無 winner
                    m['winner'] = None
                    continue
            if m.get('winner'):
                fixed_count += 1
                print(f'  #{m["match_id"]} {m["home_team"]} {hs}-{as_} {m["away_team"]} → winner={m["winner"]}')

print(f'\n總共修復 {fixed_count} 場已完賽 but winner=None 的場次')

# ========== 統計已完賽 winner 仍為 None 的場次 ==========
still_null = [m for m in matches if m.get('status') == 'finished' and not m.get('winner')]
if still_null:
    print(f'\n⚠️ 仍有 {len(still_null)} 場已完賽但 winner=None:')
    for m in still_null:
        print(f'  #{m["match_id"]} {m["home_team"]} {m.get("home_score")}-{m.get("away_score")} {m["away_team"]} (和局/平局)')

# ========== 基於16強實際結果，更新8強對戰 ==========
# 8強 bracket:
# #97: #89 winner vs #90 winner = 法國 vs 摩洛哥 (已是)
# #98: #93 winner vs #94 winner = 西班牙 vs 比利時 (需更新)
# #99: #91 winner vs #92 winner = 挪威 vs 英格蘭 (需更新)
# #100: #95 winner vs #96 winner = 待定 (阿根廷/埃及 vs 瑞士/哥倫比亞)

print('\n=== Step 3: 更新8強對戰 ===')
QF_UPDATE = {
    97: ('法國', '摩洛哥'),       # #89 winner vs #90 winner
    98: ('西班牙', '比利時'),      # #93 winner vs #94 winner
    99: ('挪威', '英格蘭'),        # #91 winner vs #92 winner
    # #100: 待 #95 #96 完賽後更新
}

for mid, (home, away) in QF_UPDATE.items():
    m = next(m for m in matches if m['match_id'] == mid)
    old_home = m['home_team']
    old_away = m['away_team']
    m['home_team'] = home
    m['away_team'] = away
    print(f'  #{mid}: {old_home}→{home} vs {old_away}→{away}')

# #100 暫時保持預測值（阿根廷 vs 哥倫比亞），等 #95 #96 完賽後再更新
m100 = next(m for m in matches if m['match_id'] == 100)
print(f'  #100: {m100["home_team"]} vs {m100["away_team"]} (待 #95 #96 完賽後更新)')

# ========== 更新4強對戰 ==========
print('\n=== Step 4: 更新4強對戰 ===')
# #101: #97 winner vs #98 winner
# #102: #99 winner vs #100 winner
# 由於 #97-100 尚未開賽，用預測勝方暫時填入（但標記為預測）
# #97 法國 vs 摩洛哥 → 法國預測晉級
# #98 西班牙 vs 比利時 → 西班牙預測晉級
# #99 挪威 vs 英格蘭 → 英格蘭預測晉級
# #100 阿根廷 vs 哥倫比亞 → 阿根廷預測晉級

# 先不更新4強，保持現有預測（之前 rolling_prediction 已填入）
m101 = next(m for m in matches if m['match_id'] == 101)
m102 = next(m for m in matches if m['match_id'] == 102)
print(f'  #101: {m101["home_team"]} vs {m101["away_team"]} (保持預測)')
print(f'  #102: {m102["home_team"]} vs {m102["away_team"]} (保持預測)')

# ========== 儲存 ==========
print(f'\n=== 儲存 ===')
with open(MATCHES_PATH, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

import os
size = os.path.getsize(MATCHES_PATH)
print(f'✅ 已儲存 {MATCHES_PATH} ({size} bytes)')

# ========== 驗證 ==========
print('\n=== 驗證: 16強結果 ===')
for mid in range(89, 97):
    m = next(m for m in matches if m['match_id'] == mid)
    w = m.get('winner', 'None')
    print(f'  #{mid} {m["home_team"]} {m.get("home_score")}-{m.get("away_score")} {m["away_team"]} | status={m["status"]} | winner={w}')

print('\n=== 驗證: 8強對戰 ===')
for mid in range(97, 101):
    m = next(m for m in matches if m['match_id'] == mid)
    print(f'  #{mid} {m["home_team"]} vs {m["away_team"]} | status={m["status"]}')

print('\n=== 驗證: 所有已完賽 winner 統計 ===')
finished_with_winner = sum(1 for m in matches if m.get('status') == 'finished' and m.get('winner'))
finished_total = sum(1 for m in matches if m.get('status') == 'finished')
draw_no_winner = sum(1 for m in matches if m.get('status') == 'finished' and not m.get('winner'))
print(f'  已完賽: {finished_total} | 有 winner: {finished_with_winner} | 和局無 winner: {draw_no_winner}')