# Context Caching & 壓縮策略 (2026-06-30)

> 羅哥指示建立。回應 Ollama 雲端模型付費 + 日/週限額 + 超額冷卻的事實。

## 背景修正

- ❌ ~~Ollama 雲端模型免費~~
- ✅ Ollama 雲端代理（`*:cloud`）是**付費的**，有日限額和週限額，超額進入冷卻期
- ✅ Token 效率對羅哥的使用成本有直接影響

## 已實作策略

### 1. MEMORY.md 減肥
- 原本：~4.5KB（大量世界盃歷史記錄）
- 減肥後：~1.2KB（精煉索引 + 活躍專案路徑）
- 歷史記錄搬至 `memory/worldcup_history.md`
- **效果**: 每次 session 啟動注入固定 context 減少 ~3KB

### 2. AGENTS.md 新增「上下文肥胖觸發架構」
- 三級判斷：Level 0 (<5K) / Level 1 (5K-15K) / Level 2 (>15K)
- 觸發指標：token 量、重複注入比例、工具結果大小、對話輪數
- 大任務策略：compaction + sub-agent 分流 + 工具結果截斷

### 3. OpenClaw compaction 參數調整
- `maxHistoryShare`: 0.45（歷史佔比上限 45%）
- `keepRecentTokens`: 4000（保留近期 4K tokens）
- `reserveTokens`: 8000（預留 8K tokens 回應空間）
- `truncateAfterCompaction`: true（壓縮後截斷）
- `maxActiveTranscriptBytes`: 20mb（20MB 觸發閾值）
- `recentTurnsPreserve`: 4（保留 4 輪完整對話）
- `notifyUser`: true（觸發時通知用戶）

### 4. SOUL.md 智慧調度邏輯
- 已有 token 流量管控規則（單次 8K 上限、200-500ms 間隔、15K 分段閾值）
- 降級與備援順序已建立

## 未來可考慮方向

- **Sub-agent 隔離**: 大任務用 `sessions_spawn` 分流，避免主 session 上下文膨脹
- **工具結果截斷**: `web_fetch` 使用 `maxChars`、`read` 使用 `limit`
- **記憶分層檢索**: L1 索引 → L2 藍圖 → L3 實作（已在 SOUL.md 定義）
- **Lossless-Claw 插件**: 已啟用，`contextThreshold: 0.75`，配合 compaction 運作

## 相關檔案

- `AGENTS.md` — 上下文肥胖觸發架構段落
- `SOUL.md` — 智慧調度邏輯與 token 流量管控
- `MEMORY.md` — 精煉索引
- `memory/worldcup_history.md` — 世界盃歷史記錄
- `C:\Users\danny\.openclaw\openclaw.json` — compaction 參數