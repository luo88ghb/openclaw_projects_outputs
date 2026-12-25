# 2026-06-22 世界盃時區修正紀錄

## 問題
儀表板顯示 #27~#37 場次的台北時間都比正確時間少 8 小時。
例如 #36 突尼西亞 vs 日本：維基百科為 2026-06-20 22:00 UTC−6，正確台北時間應為 2026-06-21 12:00，但儀表板顯示 2026-06-21 04:00。

## 根因
`fix_times_from_wiki.py` 的 `parse_wiki_datetime()` 函數中：
```python
dt_utc = dt - timedelta(hours=offset)
dt_tw = dt_utc.astimezone(timezone(timedelta(hours=8)))
```
`dt_utc` 是 naive datetime，對 naive datetime 呼叫 `.astimezone()` 時，Python 會先把它解讀為**系統本地時區**（羅哥的 Windows 是 UTC+8），再轉到 UTC+8，導致台北的 +8 小時被吃掉。

## 修正
將 `dt_utc` 標記為 UTC：
```python
dt_utc = (dt - timedelta(hours=offset)).replace(tzinfo=timezone.utc)
dt_tw = dt_utc.astimezone(timezone(timedelta(hours=8)))
```

## 執行結果
重新執行 `fix_times_from_wiki.py`，更新 70 場次。
#36 驗證：date = "2026-06-21", time_taiwan = "12:00" ✅

## 影響檔案
- `projects/Project_FIFA_WorldCup_2026_TW/fix_times_from_wiki.py`
- `projects/Project_FIFA_WorldCup_2026_TW/data/matches_104.json`
- `projects/Project_FIFA_WorldCup_2026_TW/data/matches_104.json.bak_wiki_times` (備份)

## 後續
儀表板讀取同一個 `data/matches_104.json`，重新整理頁面後時間即會正確。
