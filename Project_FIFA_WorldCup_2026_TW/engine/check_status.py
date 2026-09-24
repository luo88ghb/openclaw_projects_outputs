import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()
matches = data['matches']

print("=== 16強 (#89-96) 狀態 ===")
for m in matches:
    mid = m.get('match_id', 0)
    if 89 <= mid <= 96:
        print(f'  #{mid} stage={m["stage"]} | {m["home_team"]} vs {m["away_team"]}')
        print(f'    HS={m.get("home_score")} AS={m.get("away_score")} status={m.get("status")} winner={m.get("winner")} ET={m.get("extra_time")} PK={m.get("penalty_home")}-{m.get("penalty_away")}')
        pred = m.get('prediction')
        if pred:
            print(f'    pred: home_win={pred.get("home_win_prob")}% away_win={pred.get("away_win_prob")}% model={pred.get("model")}')

print("\n=== 8強+ (#97-104) 狀態 ===")
for m in matches:
    mid = m.get('match_id', 0)
    if mid >= 97:
        print(f'  #{mid} stage={m["stage"]} | {m["home_team"]} vs {m["away_team"]}')
        print(f'    status={m.get("status")} winner={m.get("winner")}')

print("\n=== 檢查所有已完賽但 winner=null 的場次 ===")
for m in matches:
    if m.get('status') == 'finished' and not m.get('winner'):
        print(f'  #{m["match_id"]} {m["home_team"]} vs {m["away_team"]} | HS={m.get("home_score")} AS={m.get("away_score")} | winner=NULL!')