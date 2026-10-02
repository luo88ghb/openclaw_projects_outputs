# 📋 AI 超然傲嬌女友 — 版本迭代索引 (Version Index)

> 本檔為版本查詢索引：每次迭代更新版本號與日期，方便快速對應 git tag 與 commit。

| 版本 | 日期 | 主要內容 | Git 標記 |
|---|---|---|---|
| **V3.0** | 2026-01-23 | 原始單頁應用（Gemini LLM + 雙 TTS 原型） | （無 tag） |
| **V3.1** | 2026-09-23 | Ollama 化改造（移除 Gemini LLM）+ Fish Audio 嘉嵐3.0 音色 Reference ID + CORS 本地代理 + localStorage 版本遷移機制 | — |
| **V3.5** | 2026-09-24 | **回覆 300 字限制**（軟 prompt + 硬 maxOutputTokens 500 雙層）+ Gemini 串接基礎 + 503 重試 + Ollama 備援 | tag `v3.5-stable` (18157ebb) |
| **V3.6** | 2026-09-28 | **生圖提示詞編輯彈窗**（語音播完後彈窗編輯 prompt 手動送圖）+ Gemini 3 系列生圖模型 + **token/費用顯示**（美元/台幣 1:32）+ Pollinations 生成代理 + 圖片成對存檔（png+txt）+ 圖片右側 📝/💾 按鈕 | tag `v3.6-final` (0f58f2a4) |

## V3.6 詳細變更（2026-09-28）

- 分支 `feature/image-prompt-editor` 併入 main（20 commits）
- 生圖預設模型：`gemini-3.1-flash-image` (Nano Banana 2)；`gemini-2.5-flash-image` 淘汰移除（官方 2026-10-02 停服）
- 生圖引擎設定：Pollinations（含 API Token 欄）/ Gemini Image（含獨立金鑰欄）跟隨引擎切換顯示
- 彈窗模型下拉：4 選項（3.1-flash-image 預設排首、3.1-lite、3-pro、Pollinations flux 免費）
- Pollinations 生圖走 server.py `/api/pollinations-img` 代理（避開瀏覽器來源限制 403）
- 費用計算：`usageMetadata` 輸入/輸出圖像/輸出文字分列計價，USD + 約 NT$（1:32）

## 版本號規則

- V3.x 里程碑功能版（有 tag，可回滾）
- commit 訊息前綴：`feat:` 新功能 / `fix:` 修復 / `chore:` 整理 / `docs:` 文件

## 保留的安全標記

- `v3.5-stable` (18157ebb)：300 字限制前、Gemini 串接完成的穩定版
- `v3.6-final` (0f58f2a4)：目前最新（彈窗生圖 + 費用顯示完整版）