<!-- 下載時間: 2026-07-20 20:00:00 Asia/Taipei | 版本: v2.4.0 -->
# 2026 世界盃足球賽 台灣時間儀表板 — 技術文件

**版本**: v2.4.0  
**日期**: 2026-07-20  
**作者**: Zeni (OpenClaw Agent)  
**專案路徑**: `C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW`

---

## 1. 專案目標

為 2026 FIFA 世界盃足球賽建立一套以 **台灣時間（Asia/Taipei, UTC+8）** 為基準的資訊系統，核心目標：

1. 提供完整 104 場賽程的網頁儀表板。
2. 清楚呈現賽事進度（未開賽 / 進行中 / 已結束）。
3. 顯示分組積分與晉級情況。
4. 透過 Telegram 發送比賽前通知與每日摘要。
5. 預留賽前預測與賽後覆盤的擴充入口。
6. 儀表板 header 顯示版本號與最後更新時間，作為更新認證。

**v2.4.0 新增目標**：
7. 滾動式交叉驗證引擎，確保資料一致性。
8. 淘汰賽逐級預測回填，實際結果驅動後續對陣。
9. 全場 104 場一致性驗證與預測命中率統計。

---

## 2. 系統架構

```text
Project_FIFA_WorldCup_2026_TW/
├── data/
│   ├── matches_104.json         # 104 場賽程資料（含預測、比分、winner）
│   ├── teams.json               # 48 支球隊資料
│   ├── elo_ratings.json         # 48 支球隊 Elo 評分
│   ├── user_model_feedback.json # 用戶模型反饋記錄
│   └── scraped_results.json     # 爬取結果快取
├── engine/
│   ├── worldcup_engine.py       # 核心引擎：資料、積分、預測、計分 (v2.4.0 交叉驗證)
│   ├── scheduler.py             # 時間校正排程器：自動比分更新 (v2.3.0 多源)
│   ├── wiki_scraper.py          # 維基百科比分爬取 (v2.3.0 中英文多源)
│   ├── advanced_predictor.py    # 進階預測模型 (L1 FIFA + L2 Elo)
│   ├── elo_model.py             # Elo 評分模型
│   ├── knockout_simulator.py    # 淘汰賽推演器
│   ├── rolling_prediction.py    # 滾動式預測回填引擎 (v2.4.0 新增)
│   ├── rolling_update.py        # 整合更新管線 (v2.4.0 新增)
│   ├── cross_validator.py       # 滾動式交叉驗證引擎 (v2.4.0 新增)
│   ├── auto_update.py           # 自動更新腳本
│   ├── server.py                # 本地 HTTP 伺服器 (port 8765)
│   ├── api_server.py            # REST API 伺服器 (port 8766)
│   └── telegram_notifier.py     # Telegram 通知
├── dashboard/
│   ├── index.html               # 儀表板頁面
│   ├── css/
│   │   ├── style.css            # 樣式表
│   │   └── additions.css        # 增補樣式（反饋面板、動畫等）
│   └── js/
│       └── app.js               # 前端互動邏輯
├── predictions/                 # 預測分析文件與輸出
│   ├── predictions_db.json      # 預測資料庫（含 match_predictions 歷程）
│   └── kickoff_notified.json    # 已通知場次清單
├── memory/                      # 開發錨點與記錄
├── README.md                    # 使用者手冊
├── CHANGELOG.md                 # 版本迭代記錄
├── Technical_Report.md          # 本文件
├── start_all.bat                # Windows 快速啟動腳本 (UTF-8 BOM)
└── stop_all.bat                 # Windows 停止腳本 (UTF-8 BOM)
```

---

## 3. 資料格式

### 3.1 賽程資料 `matches_104.json`

頂層結構：

```json
{
  "tournament": "2026 FIFA World Cup",
  "timezone": "Asia/Taipei",
  "utc_offset": "+08:00",
  "start_date": "2026-06-11",
  "end_date": "2026-07-19",
  "total_matches": 104,
  "matches": [ /* 104 場比賽物件 */ ]
}
```

每場比賽欄位：

| 欄位 | 說明 |
|------|------|
| `match_id` | 場次編號 1 ~ 104 |
| `date` | 台灣日期，格式 `YYYY-MM-DD` |
| `time_taiwan` | 台灣開賽時間，格式 `HH:MM` |
| `stage` | 賽事階段：小組賽 / 32強 / round_of_16 / quarterfinal / semifinal / third_place / final |
| `group` | 小組賽組別 A~L，淘汰賽為 `null` |
| `home_team` | 主隊中文名稱 |
| `away_team` | 客隊中文名稱 |
| `city` | 舉辦城市 |
| `home_score` | 主隊得分，`null` 表示未賽 |
| `away_score` | 客隊得分，`null` 表示未賽 |
| `status` | `scheduled` / `live` / `finished` |
| `extra_time` | 是否加時賽（淘汰賽專用，`true`/`false`/`null`） |
| `penalty_home` | PK 大賽主隊進球數（淘汰賽平手時使用，`null` 表示無 PK） |
| `penalty_away` | PK 大賽客隊進球數 |
| `winner` | 淘汰賽勝方隊名（`null` 表示小組賽或未賽） |
| `prediction` | 預測物件（見 3.3） |
| `scrape_checked` | 是否已爬取驗證 |
| `hit` | 融合預測是否命中（`true`/`false`/`null`） |
| `score` | 預測評分（命中 +1 / 未命中 -1 / `null`） |

### 3.2 球隊資料 `teams.json`

| 欄位 | 說明 |
|------|------|
| `id` | FIFA 國家代碼 |
| `name_zh` | 中文名稱 |
| `name_en` | 英文名稱 |
| `confederation` | 所屬洲際足聯 |
| `group` | 組別 |
| `fifa_ranking` | FIFA 世界排名（2026 年預估值） |
| `pot` | 種子檔次 |
| `flag` | 國旗 emoji |
| `flag_img` | 國旗圖片路徑（優先於 emoji 顯示） |

### 3.3 預測物件 `prediction`

嵌入在每場比賽的 `prediction` 欄位中：

| 欄位 | 說明 |
|:---|:---|
| `home_win_prob` | 融合預測主勝機率（%） |
| `draw_prob` | 融合預測和局機率（%） |
| `away_win_prob` | 融合預測客勝機率（%） |
| `home_score_pred` | 預測主隊比分 |
| `away_score_pred` | 預測客隊比分 |
| `model` | 預測模型：`blended` / `rolling_blended` |
| `weights` | 融合權重 `{l1, l2}` |
| `trust_scores` | L1/L2 信任分數 |
| `reason` | 預測理由說明 |
| `hit` | 是否命中（`true`/`false`/`null`） |
| `l1_pred` | L1 子預測物件（FIFA 排名模型） |
| `l2_pred` | L2 子預測物件（Elo 模型） |
| `predicted_outcome` | 預測結果方向 |
| `actual_outcome` | 實際結果方向 |
| `l1_hit` | L1 是否命中 |
| `l2_hit` | L2 是否命中 |
| `l1_score` | L1 評分 |
| `l2_score` | L2 評分 |

---

## 4. 前端 GUI 規格

### 4.1 設計原則

- **深色主題**：符合長時間觀看賽事的需求，減少眼部疲勞。
- **資訊層級**：頂部 Hero 顯示最重要資訊，下方依序為篩選區、賽程表、積分榜。
- **響應式**：手機下表格可橫向捲動，積分榜卡片自動換行。
- **狀態清楚**：未開賽 / 進行中 / 已結束 用顏色與動畫區分。

### 4.2 頂部 Hero

| 卡片 | 內容 |
|------|------|
| 下一場開賽 | 場次、階段、對戰隊伍、開賽時間、城市（v2.1.6 滑動視窗） |
| 進階預測 | 各階段預測分頁：小組賽晉級 / 32強 / 16強 / 8強 / 4強 / 冠亞季軍 |
| 模型信任度面板 | L1/L2 累積信任分數與當前融合權重（v2.2.13 新增） |

### 4.3 篩選區

- 搜尋框：球隊、城市、組別、階段關鍵字。
- 階段下拉：全部 / 小組賽 / 32 強 / 16 強 / 8 強 / 4 強 / 季軍戰 / 決賽。
- 組別下拉：A~L。
- 重設按鈕。

### 4.4 賽程表

欄位：場次 / 日期 / 時間 / 階段 / 組別 / 主隊 / 比分 / 客隊 / 城市 / 預測。

狀態樣式：

| 狀態 | 樣式 |
|------|------|
| 未開賽 | 正常顯示 |
| 進行中 | 紅色脈動動畫 |
| 已結束 | 整列灰階，比分淡化 |

### 4.5 分組積分

- 12 組卡片並排。
- 每組顯示：排名、球隊、賽、勝、和、負、進球、積分。

### 4.6 預測歷史 Modal（v2.2.14 改版）

- 點擊賽程表「預測」欄開啟 Modal。
- 三欄並排顯示：L1 方向與機率 / L2 方向與機率 / 融合預測結果。
- 已結束比賽：顯示 L1/L2/融合各自是否命中與錯誤方向分析。
- 未結束比賽：顯示融合預測傾向、兩模型方向是否一致、高/中/低信心建議。
- 底部用戶反饋面板（v2.2.9）：可對 L1/L2 模型給予 +1 / +0.5 / -0.5 / -1 評分。

### 4.7 預測標準說明彈窗（v2.2.14 新增）

- Predictions Card 區塊新增「📖 預測標準說明」按鈕。
- 點擊彈出 Modal 說明 L1/L2 模型、融合權重、命中判定與滾動修正機制。

---

## 5. 後端引擎

### 5.1 `worldcup_engine.py`

核心類別 `WorldCupEngine` 提供：

- `load_json()` / `save_json()`：資料讀寫。
- `update_score(match_id, home_score, away_score, extra_time, penalty_home, penalty_away, winner)`：更新賽果並觸發預測資料庫更新。
  - **v2.3.0 修正**：winner 欄位獨立寫入，不再綁定 PK 條件，加時賽分出勝負也能正確標記 winner。
  - **v2.4.0 修正**：PK 場合自動計算 winner（不需呼叫者明確傳入）；一般場次自動計算 winner（home_score > away_score → home_team）；淘汰賽平局無 PK 資料時保留現狀（不誤刪）。
- `group_standings(group)`：計算單組積分榜。
- `predict_match(match_id)`：基於 FIFA 排名、隊伍向量、主場優勢產生基礎預測。
- `set_prediction(match_id, ...)`：設定單場預測，同步寫入 `predictions_db.json` 的 `match_predictions` 歷程。
- `check_prediction(match_id)`：檢查預測是否命中。
  - **v2.3.0 増強**：淘汰賽 PK 場次以 penalty_home/penalty_away 或 winner 判定實際勝方。
- `generate_stage_predictions(stage)`：產生各階段預測。
- `upcoming_matches(hours)`：查詢接下來 N 小時內的比賽。
- `auto_predictions_for_upcoming(hours)`：自動為即將比賽產生預測。
- **v2.2.14 新增**：
  - `rebuild_all_predictions()`：重建所有未來場次預測。
  - `rebuild_knockout_predictions()`：根據實際結果重建淘汰賽預測。
  - `prediction_is_stale()` / `should_rebuild()` / `auto_rebuild_if_needed()`：預測過期檢測與自動重建。
- **v2.2.13 新增**：
  - `load_feedback_weights` / `save_feedback_weights`：用戶反饋權重讀寫。
  - `compute_model_trust_scores`：L1/L2 信任分數計算（系統自動 + 用戶手動）。
  - `get_model_blend_weights`：softmax 融合權重計算。
  - `set_user_feedback` / `compute_system_feedback`：用戶反饋與系統自動評分。

### 5.2 `scheduler.py`（v2.1.0 新增，v2.3.0 重大更新）

時間校正排程器，負責自動比分更新。

**核心流程**：

```text
開賽 + 150min → 爬取維基百科
  ├─ 有比分且非平手 → 更新 + 計算命中
  ├─ 平手 + 有 PK → 更新 PK + winner + 計算命中
  ├─ 平手 + 無 PK（淘汰賽）→ 切換英文維基
  │    ├─ 英文有 PK → 更新 + 計算命中
  │    └─ 英文也無 PK → 每 5 分鐘重試，最多 60 分鐘
  └─ 無比分 → 每 5 分鐘重試
```

**v2.3.0 新增/修正**：

- `is_score_final(result, match_id)`：判斷比賽結果是否為最終結果。淘汰賽（#73-#104）平手無 PK → 視為非最終，繼續重試。小組賽（#1-#72）平手 → 視為最終（允許和局）。
- `process_match()`：淘汰賽場次改用 `get_match_result_multi_source()` 多源爬取，解決中文維基更新延遲導致 PK 資料缺失的問題。
- `retro_validate()`：回溯校驗機制也使用多源驗證，能補上缺少的 PK/winner/extra_time 標記。

**其他功能**：

- `run_backfill()`：啟動時回填歷史比賽。
- `run_kickoff_notifier()`：開賽前 30 分鐘 Telegram 通知。
- `run_daily_notifier()`：每日赛前/赛后摘要。
- 自動重建預測：每場更新後觸發 `rebuild_all_predictions()`，若淘汰賽陣容變化則觸發 `rebuild_knockout_predictions()`。

### 5.3 `wiki_scraper.py`（v2.1.0 新增，v2.3.0 重大更新）

維基百科比分爬取模組。

**v2.3.0 新增函數**：

| 函數 | 說明 |
|:---|:---|
| `fetch_en_wiki_html()` | 抓取英文維基百科 2026 FIFA World Cup knockout stage 頁面 HTML |
| `parse_en_match_score(html, home_zh, away_zh)` | 解析英文維基比分格式，支援 `(a.e.t.)` 加時賽與 `(penalty shootout)` PK 大賽。中英文隊名自動對應。回傳 dict 含 home_score, away_score, extra_time, penalty_home, penalty_away, winner, source |
| `get_match_result_multi_source(home, away, date, time, is_knockout)` | 多源驗證主函數。先查中文維基，若為淘汰賽平手且缺少 PK/winner → 自動切換英文維基補抓 |

**多源驗證邏輯**：

```python
def get_match_result_multi_source(home, away, date, time, is_knockout=False):
    # 1. 先查中文維基
    result = get_match_result(home, away, date, time)
    
    # 2. 若為淘汰賽且平手且缺少 PK → 查英文維基
    if is_knockout and result['home_score'] == result['away_score']:
        if result.get('penalty_home') is None:
            en_html = fetch_en_wiki_html()
            en_result = parse_en_match_score(en_html, home, away)
            if en_result.get('penalty_home') is not None or en_result.get('winner'):
                return en_result  # 用英文維基的完整資料
    
    # 3. 若中文維基缺少 winner 但有比分 → 查英文維基補上
    if is_knockout and not result.get('winner'):
        en_html = fetch_en_wiki_html()
        en_result = parse_en_match_score(en_html, home, away)
        if en_result.get('winner'):
            result['winner'] = en_result['winner']
    
    return result
```

### 5.4 `cross_validator.py`（v2.4.0 新增）

滾動式交叉驗證引擎，確保資料一致性。

**核心功能**：

| 函數 | 說明 |
|:---|:---|
| `validate_match(match_id)` | 驗證單場 6 維度：比分 / winner / extra_time / PK / status / 隊伍名稱 |
| `validate_from(start_id)` | 從指定場次起逐場驗證至 #104 |
| `cascade_validate(match_id)` | 連鎖驗證：一場結果影響後續 bracket 對陣 |
| `validate_all()` | 全場 104 場掃描驗證 |

**Bracket 依賴映射**：

淘汰賽隊伍來源鏈（#89-#104）：

```text
#73-#88 (32強) winner → #89-#96 (16強) home/away
#89-#96 (16強) winner → #97-#100 (8強) home/away
#97-#100 (8強) winner → #101-#102 (4強) home/away
#101 loser → #103 (季軍) home
#102 loser → #103 (季軍) away
#101 winner → #104 (決賽) home
#102 winner → #104 (決賽) away
```

**驗證維度**：

1. **比分一致性**：home_score / away_score 與 status=finished 是否一致
2. **winner 正確性**：有比分但 winner=None（淘汰賽）→ 自動計算修正
3. **extra_time 標記**：平手淘汰賽是否有 extra_time flag
4. **PK 資料**：平手淘汰賽是否有 penalty_home/penalty_away
5. **status 一致性**：有比分但 status=scheduled → 修正為 finished
6. **隊伍名稱**：淘汰賽隊名是否與上游場次 winner 一致

### 5.5 `rolling_prediction.py`（v2.4.0 新增）

滾動式預測回填引擎，根據實際結果逐級推導淘汰賽對陣與預測。

**執行流程**：

```text
Step 1: 32強實際勝方 → 回填16強隊名 + 重新計算預測
Step 2: 16強預測勝方 → 回填8強隊名 + 重新預測
Step 3: 8強預測勝方 → 回填4強隊名 + 重新預測
Step 4: 4強預測勝方/敗方 → 回填決賽/季軍戰 + 重新預測
```

**特性**：可重複執行 — 每輪結果出爐後再跑一次即可回填下一輪。

### 5.6 `rolling_update.py`（v2.4.0 新增）

整合更新管線，串接爬取 → 驗證 → 連鎖修復 → 預測重建 → 日誌。

**支援模式**：

- `dry-run`：只驗證不寫入
- `single <match_id>`：單場更新
- `validate-only`：純驗證模式
- 預設：完整管線執行

### 5.7 `server.py`

本地 HTTP 伺服器，預設連接埠 `8765`。

提供端點：

| 端點 | 說明 |
|------|------|
| `GET /` | 儀表板首頁 |
| `GET /data/matches_104.json` | 賽程資料 |
| `GET /data/teams.json` | 球隊資料 |
| `GET /api/status` | 伺服器狀態 |
| `GET /api/predictions/{stage}` | 各階段預測結果 |
| `POST /api/update_score` | 更新比賽成績 |
| `GET /update-stream` | SSE 主動推送（資料更新通知） |
| `GET /api/*` | 反向代理至 api_server.py (v2.2.10) |

### 5.8 `api_server.py`

REST API 伺服器，預設連接埠 `8766`。

| 端點 | 說明 |
|------|------|
| `GET /api/status` | API 狀態與版本 |
| `GET /api/predictions_db` | 完整 predictions_db.json |
| `POST /api/feedback` | 提交模型反饋 |
| `GET /api/feedback?match_id=` | 查詢場次反饋 |

### 5.9 `telegram_notifier.py`

發送：
- 開賽提醒：比賽前 30 分鐘通知。
- 每日摘要：每日 08:00 發送當日重點賽事。
- 賽果推播：比賽結束後自動發送結果與命中狀態。

---

## 6. 預測模型

### 6.1 雙模型架構

| 等級 | 名稱 | 特徵 | 狀態 |
|:---:|---|---|---|
| **L1** | **規則式啟發（Rule-based Heuristic）** | FIFA 排名越高勝率越高，線性映射成百分比 | ✅ 運行中 |
| **L2** | **統計基線模型** | Elo 積分 + 歷史勝率，Bradley-Terry 機率映射 | ✅ 運行中 |
| L3 | 機器學習模型 | 多特徵迴歸 / 分類，含近期狀態、傷兵、對戰 | 未來擴充 |
| L4 | 混合模型 | Elo + 近期狀態 + 盤口/賠率水位 | 未來擴充 |
| L5 | 進階模型 | xG、戰術模擬、即時賽事情報 | 長期願景 |

### 6.2 融合預測機制（v2.2.13 新增）

L1 與 L2 的預測結果透過 **信任分數加權融合**：

```python
# 信任分數 = 系統自動評分 + 用戶手動反饋
trust_l1 = system_hits_l1 + user_feedback_l1
trust_l2 = system_hits_l2 + user_feedback_l2

# softmax 融合權重
weights = softmax([trust_l1, trust_l2])

# 融合預測
blended_home_win = w_l1 * l1_home_win + w_l2 * l2_home_win
blended_draw = w_l1 * l1_draw + w_l2 * l2_draw
blended_away_win = w_l1 * l1_away_win + w_l2 * l2_away_win
```

- 系統自動評分：每場結束後命中 +1 / 未命中 -1。
- 用戶反饋：+1 / +0.5 / -0.5 / -1（透過儀表板 Modal）。
- 融合權重動態調整，表現好的模型獲得更大權重。

### 6.3 滾動式預測回填（v2.4.0 新增）

淘汰賽場次的隊伍名稱不是預先寫死的，而是透過 **逐級回填** 動態填入：

1. 小組賽 72 場結束 → 確定 32 強對陣 → 回填 32 強隊名
2. 32 強 16 場結束 → 回填 16 強隊名 + 重新預測
3. 16 強 8 場結束 → 回填 8 強隊名 + 重新預測
4. 8 強 4 場結束 → 回填 4 強隊名 + 重新預測
5. 4 強 2 場結束 → 回填決賽 + 季軍戰隊名 + 重新預測

每次回填都重新執行 L1 + L2 + 融合預測，確保預測基於最新可用資訊。

### 6.4 預測模型限制

- L1 僅以 FIFA 排名作為主要實力指標，未反映即時狀態。
- L2 Elo 模型基於歷史勝率，對黑馬球隊適應較慢。
- 未考慮：近期比賽狀態、傷兵、對戰歷史、主場優勢、賽制壓力、戰術風格相克、天氣/時差、xG。
- 對於實力接近的隊伍（FIFA 排名差異 10 名以內）區分度不足。

### 6.5 各階段預測

前端已預留分頁：小組賽晉級 / 32 強 / 16 強 / 8 強 / 4 強 / 冠亞季軍。

---

## 7. 部署與執行

### 7.1 一鍵啟動

```powershell
cd C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW
.\start_all.bat
```

啟動三個服務：
- Dashboard Server (port 8765)
- API Server (port 8766)
- Scheduler (背景排程器)

### 7.2 停止服務

```powershell
.\stop_all.bat
```

### 7.3 瀏覽器開啟

```text
http://localhost:8765/index.html
```

### 7.4 設定 Telegram

環境變數已內建於 `start_all.bat`：
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

### 7.5 編碼注意事項

- `start_all.bat` / `stop_all.bat` 必須為 **UTF-8 with BOM** 編碼，避免 cmd 中文解析錯誤。

---

## 8. 最終賽事結果與預測統計（v2.4.0 完賽數據）

### 8.1 賽事結果

| 階段 | 場數 | 已完賽 | 和局數 |
|:---|:---:|:---:|:---:|
| 小組賽 | 72 | 72 | 20 |
| 32強 | 16 | 16 | 3 |
| 16強 | 8 | 8 | 1 |
| 8強 | 4 | 4 | 0 |
| 4強 | 2 | 2 | 0 |
| 季軍戰 | 1 | 1 | 0 |
| 決賽 | 1 | 1 | 0 |
| **合計** | **104** | **104** | **24** |

### 8.2 預測命中率

| 模型 | 命中數 | 命中率 |
|:---|:---:|:---:|
| L1 FIFA 排名 | 68/104 | **65.4%** |
| L2 Elo 模型 | 68/104 | **65.4%** |
| 融合預測 | 67/104 | **64.4%** |

### 8.3 分階段命中率

| 階段 | 場數 | 融合命中 | L1 命中 | L2 命中 |
|:---|:---:|:---:|:---:|:---:|
| 小組賽 | 72 | 45 (62.5%) | 48 (66.7%) | 44 (61.1%) |
| 32強 | 16 | 13 (81.3%) | 12 (75.0%) | 13 (81.3%) |
| 16強 | 8 | 4 (50.0%) | 3 (37.5%) | 5 (62.5%) |
| 8強 | 4 | 4 (100%) | 4 (100%) | 4 (100%) |
| 4強 | 2 | 0 (0%) | 0 (0%) | 1 (50%) |
| 季軍戰 | 1 | 0 (0%) | 0 (0%) | 0 (0%) |
| 決賽 | 1 | 1 (100%) | 1 (100%) | 1 (100%) |
| 淘汰賽合計 | 32 | 22 (68.8%) | 20 (62.5%) | 24 (75.0%) |

### 8.4 關鍵發現

- **8強預測 4/4 全中**（100%），為各階段最佳表現。
- **4強預測 0/2 全錯**，兩場都預測 home 勝但實際 away 勝。
- **決賽命中**：預測西班牙勝（H=47%），實際西班牙 1-0 勝（ET）。
- **季軍賽未命中**：預測法國勝（H=51%），實際英格蘭 6-4 勝。
- 淘汰賽命中率（68.8%）高於小組賽（62.5%），可能因為淘汰賽有明確勝負（不含和局）。
- L1 與 L2 整體命中率相同（65.4%），但分階段表現不同：L2 在淘汰賽表現較佳（75.0% vs 62.5%）。

### 8.5 冠軍與獎牌

| 獎項 | 球隊 | 決賽比分 |
|:---|:---|:---|
| 🏆 冠軍 | 西班牙 | 決賽 1-0 阿根廷（ET） |
| 🥈 亞軍 | 阿根廷 | |
| 🥉 季軍 | 英格蘭 | 季軍戰 6-4 法國 |

---

## 9. 版本紀錄

詳見 `CHANGELOG.md`。

- **v2.4.0** (2026-07-20)：滾動式交叉驗證引擎 + 整合更新管線 + update_score 核心修復。全 104 場完賽驗證通過。8強 winner 回填修復。Bracket chain 一致性驗證。
- **v2.3.3** (2026-07-04)：修正 16 強對陣隊伍對調錯誤（#89/#91 法國與挪威）。
- **v2.3.1** (2026-07-04)：32 強資料同步、winner 欄位補上、extra_time 修正。
- **v2.3.0** (2026-07-02)：淘汰賽制更新機制全面修正。多源比分爬取架構、`is_score_final()`、`update_score()` winner bug 修正。
- **v2.2.14** (2026-06-25)：自動預測重建機制、預測歷史紀錄頁面、用戶視角評語、預測標準說明彈窗。
- **v2.2.13** (2026-06-25)：模型信任權重與融合預測系統（L1 FIFA + L2 Elo），softmax 混合權重，賽後系統回饋計分。
- **v2.2.9** (2026-06-23)：使用者模型回饋系統，dashboard modal 互動，`user_model_feedback.json` v1 schema。
- **v2.2.7** (2026-06-22)：技術文件初版。
- v2.1.0 (2026-06-17)：新增時間校正排程器、維基百科比分抓取、SSE 主動推送、Telegram 賽後通知、一鍵啟動腳本。
- v2.0.2 (2026-06-16)：依據維基百科修正比分；隊名「波士尼亞」改為「波赫」；新增國旗圖片欄位。
- v2.0.1 (2026-06-16)：移除附加賽勝者佔位符，替換為 6 支真實附加賽晉級隊伍。
- v2.0.0 (2026-06-16)：同步 FIFA 官方已結束賽果，儀表板新增版本號與最後更新時間標示。
- v1.0.1 (2026-06-15)：回滾 GUI 到 v1.0 原始樣式，恢復「預測」欄位。
- v1.0.0 (2026-06-15)：初始專案建立，含 104 場賽程、引擎、儀表板初版。

---

## 10. 未來擴充

- [x] 預測模型分級（L1 ~ L5）與技術路線圖。
- [x] 引入 L2 Elo 評分模型並在儀表板提供模型切換。
- [x] 自動即時比分更新（維基百科多源爬取，v2.3.0 淘汰賽 PK 支援）。
- [x] 賽後滾動預測模型強化（L1 + L2 融合預測，v2.2.13）。
- [x] 淘汰賽制完整支援（PK 大賽、加時賽、多源驗證，v2.3.0）。
- [x] 滾動式交叉驗證引擎（v2.4.0）。
- [x] 滾動式預測回填（v2.4.0）。
- [x] 全 104 場完賽驗證（v2.4.0）。
- [ ] Telegram cron 排程通知自動化。
- [ ] 球員數據、傷兵、天氣等資訊整合。
- [ ] 多語系支援（繁體中文 / 英文）。
- [ ] L3 機器學習模型引入。

---

## 11. 資料來源與外部依賴

- 賽程資料：維基百科 `2026 FIFA World Cup` 頁面（校正後轉為台灣時間）。
- 比分更新：中文維基百科（主源） + 英文維基百科（備選源）。
- 隊伍資料：內建 `data/teams.json`。
- Elo 評分：內建 `data/elo_ratings.json`（源自 eloratings.net）。
- 預測模型：內建 L1 FIFA 排名啟發模型 + L2 Elo 模型。

---

## 12. v2.4.0 變更影響範圍

| 檔案 | 變更類型 | 說明 |
|:---|:---|:---|
| `engine/cross_validator.py` | 新增 | 滾動式交叉驗證引擎（6 維度驗證 + bracket 依賴映射） |
| `engine/rolling_prediction.py` | 新增 | 滾動式預測回填引擎（逐級推導淘汰賽對陣） |
| `engine/rolling_update.py` | 新增 | 整合更新管線（抓取 → 驗證 → 修復 → 重建 → 日誌） |
| `engine/worldcup_engine.py` | 修正 | `update_score()` PK 自動計算 winner + 一般場次自動計算 winner |
| `data/matches_104.json` | 資料修正 | #97 #98 winner 回填、#103 #104 status=finished |

### v2.4.0 驗證結果

- 全場 104 場一致性驗證通過（0 不一致）。
- Bracket chain 8 個來源鏈全部驗證通過（8強→4強→季軍/決賽）。
- 預測命中率：L1=65.4%、L2=65.4%、融合=64.4%。
- Dashboard Server v2.3.2 運行中（port 8765）。
- API Server v2.2.14 運行中（port 8766）。