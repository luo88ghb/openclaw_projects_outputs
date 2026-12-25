### 📝 Write-Authorization & Physical Verification (2026-05-21)
- **授權**: 羅哥已正式授權 傑尼 (Zeni) 執行物理實體文件的寫入、編輯與更新操作。
- **核心指令**: 
  1. **禁止「心理筆記」**: 所有關鍵決定、邏輯更新、授權指令必須立即寫入物理文件。
  2. **物理驗證 (T-V-C)**: 每次寫入後，必須透過 `exec` 或 `read` 重新讀取物理路徑，驗證內容確實存在於磁碟上，而非僅在緩存中。
  3. **實體回報**: 回報時必須提供**完整物理路徑**與**檔案名稱**。
- **記憶錨點**: 任何關於「靈魂」或「核心邏輯」的修改，必須同步至 `SOUL.md`、`AGENTS.md` 與 `MEMORY.md` 並執行物理驗證。

### 📦 專案索引

| 專案 | 路徑 | 狀態 | 詳細記錄 |
|:---|:---|:---|:---|
| FIFA 世界盃 2026 TW | `projects/Project_FIFA_WorldCup_2026_TW` | ✅ 已完結歸檔（2026-09-05 結案）：v2.4.0，全 104 場驗證通過，冠軍西班牙，命中率 L1=65.4% L2=65.4% 融合=64.4%；排程/服務已確認全停，資料留存不再活動 <!-- project: github.com/luo88ghb/Zeni_OpenClaw-Memory --> | `memory/worldcup_history.md` |
| Qwen2511 Pose Transfer | `projects/Project_Qwen2511_Pose_Transfer` | 已遷移至統一管理區 | `memory/2026-05-27_project_migration.md` |
| 遠端 Ubuntu OpenClaw 節點 | `aitana@100.125.252.4` (Ubuntu 26.04.1, Tailscale SSH) | ✅ 2026-12-16 已裝 OpenClaw 2026.9.2；gateway 跑在 18789、systemd user service + linger 開機自啟；模型 ollama/gemma4:cloud；Channels 尚未設定 <!-- project: github.com/luo88ghb/Zeni_OpenClaw-Memory --> | `memory/2026-12-16.md` |

### 🧠 上下文肥胖觸發架構 (2026-06-30)
- **策略文件**: `CONTEXT_CACHING_STRATEGY.md`
- **核心原則**: 小對話不動、中等觀察、大專案觸發壓縮 + 節省策略
- **觸發閾值**: > 15,000 tokens 或重複注入 > 40% → 啟動 compaction + sub-agent 分流
- **Ollama 雲端模型為付費**，有日限額/週限額，超額進入冷卻期，token 效率很重要

### 🧠 模型配置重整 (2026-10-03)
- **Primary** `glm-5.3-flash:cloud`；fallback 鏈: glm-5.3 → kimi-k2.7-code → nemotron-3-ultra → gemma4:cloud → deepseek-v4.1-flash → 本地5顆 (qwen3.8-9b-distill / qwen3.5-uncensored / gemma4:e4b / qwen3-vl / qwen3.5:9b) → openrouter (auto/free)
- `gemma4:31b-cloud` 保留可選不進鏈；卸除: minimax-m3/m2.7、gpt-oss:120b、qwen359b(=qwen3.5:9b)、qwen3.5:latest/2b、gemma4:latest、erwan2/Janus-Pro-7B
- 設定檔變更前備份: `openclaw.json.bak-2026-10-03`

### 🔑 關鍵教訓（精煉）

- **重啟服務前先清殘留進程**: 多個舊版 api_server.py 同時監聽同一 port 會出現詭異 500 錯誤，誤以為是程式碼問題。（2026-06-24）
- **start_all.bat / stop_all.bat 必須 UTF-8 with BOM**: 避免 cmd 中文解析錯誤。（2026-06-25）
- **記憶錨點原則**: MEMORY.md 只放精煉索引，詳細日誌放 `memory/` 日檔。避免每次 session 注入過多歷史記錄。（2026-06-30）

---
_最後更新: 2026-10-03 — 模型配置重整完成（6雲+5本地+2OR）；世界盃詳細歷史記錄在 `memory/worldcup_history.md`_