---
name: ai-girlfriend-dev
description: AI超然傲嬌女友開發規範與模型串接技能指南，包含Ollama、Fish Audio S2.1 Pro語音複製與本地代理架構。
---

# AI 超然傲嬌女友開發與維護指南 (AI Girlfriend Dev Skill)

本技能文檔提供「AI 超然傲嬌女友」前端單頁應用程式（SPA HTML/JS）的架構規範、模型串接標準與擴充指南。

> **2026-09-23 架構更新 (V3.5)**：
> - 產品版本升級 **V3.5**；LLM 已移除 Google Gemini，**Ollama 為唯一供應商，預設模型 `gemma4:31b-cloud`**。
> - TTS 已移除 Google Cloud TTS，**Fish Audio `s2.1-pro-free` + 嘉嵐 3.0（官方公開 Reference ID：`fbe02f8306fc4d3d915e9871722a39d5`）為預設**。
> - **Fish Audio 必須在 HTTP headers 帶 `model: s2.1-pro-free`**，否則路由到付費模型導致 402（前端 fetch 與 server.py 代理均已轉發）。
> - 新增 **本地代理模式**：`server.py` 提供 `/api/fish-tts` 轉發端點，徹底避開瀏覽器 CORS 攔截。
> - 訊息打字機支援**自動滾動跟隨**（使用者上捲閱讀超過 200px 則暫停）。
> - 設定加入 `configVersion` 版本遷移機制（目前 v3.1），舊版 localStorage 設定自動升級為新預設。

## 1. 架構原則
- **單一 HTML 輕量自包含架構**：所有樣式（CSS）、UI 結構與邏輯（Vanilla JS）整合成獨立的 HTML 檔案，可由本地伺服器（`server.py`）或靜態託管服務提供。
- **隱私優先與本地儲存**：所有 API Key、設定值、伺服器位址均儲存於使用者的瀏覽器 `localStorage`，不經過任何第三方中轉伺服器；代理伺服器不儲存金鑰。
- **高質感介面（Glassmorphism）**：採用現代感霓虹紫粉漸層、毛玻璃半透明容器、精緻按鈕懸停動畫與微動態，呼應「傲嬌女神/高維度意識體」的世界觀。
- **本地代理原則**：任何第三方 TTS API 若未開放瀏覽器跨域，一律透過 `server.py` 的代理端點轉發，不在前端直連。

## 2. LLM 模型串接規格

### Ollama (唯一 LLM 供應商)
- **預設 Endpoint**: `http://localhost:11434`
- **預設模型**: `gemma4:31b-cloud` (2026-09-23 起為專案預設)
- **本地模型庫**:
  - `gemma4:31b-cloud`（預設首選）
  - `gemma4:latest` / `gemma4:e4b-it-q4_K_M`
  - `qwen3.5:cloud` / `qwen3.5:latest` / `qwen3.5:9b` / `qwen3.5:2b`
  - `glm-5.3:cloud`
  - `erwan2/DeepSeek-Janus-Pro-7B:latest`
  - `qwen3-vl:latest`（多模態）
  - `qwen359b:latest`
- **模型探測**: `GET http://localhost:11434/api/tags`
- **對話生成**: `POST http://localhost:11434/api/chat`
  ```json
  {
    "model": "gemma4:31b-cloud",
    "messages": [
      { "role": "system", "content": "..." },
      { "role": "user", "content": "..." }
    ],
    "stream": false
  }
  ```
- **CORS 跨域設定 (解決 Failed to fetch / 403 Forbidden)**:
  若直接以 `file:///` 開啟 HTML，瀏覽器 Origin 為 `null`，需設定 Windows 系統使用者環境變數：
  - PowerShell 永久生效指令：
    `[System.Environment]::SetEnvironmentVariable("OLLAMA_ORIGINS", "*", "User")`
    設定後右鍵重啟 Windows 右下角系統托盤的 Ollama 即可永久生效。

## 3. TTS 語音模型串接規格

### A. Fish Audio S 2.1 Pro (`s2.1-pro-free` — 預設主力)
- **官方文檔參考**: `References/Fish Audio S 2.1 Pro Free-免綁卡的免費模型金鑰.md`
- **官方端點**: `https://api.fish.audio/v1/tts`（直連會被瀏覽器 CORS 攔截）
- **本地代理端點（預設使用）**: `POST /api/fish-tts`（由 `server.py` 轉發至官方端點）
- **請求 Headers**（⚠️ 2026-09-23 關鍵根因：`model` header 不帶會被路由到付費模型 `s2.1-pro` 導致 402；必須與 body 的 model 同步帶上）:
  ```http
  Authorization: Bearer <fa_ 開頭金鑰>
  Content-Type: application/json
  model: s2.1-pro-free
  ```
- **請求內容格式 (JSON)**:
  ```json
  {
    "text": "[sigh] 真是個笨蛋... [chuckle] 不過既然你都問了，我就勉為其難回答你吧！",
    "model": "s2.1-pro-free",
    "format": "mp3",
    "reference_id": "可選填自定義模型ID",
    "references": [
      {
        "audio": "<Base64 encoded audio>",
        "text": "對應的音頻文字，用於零樣本聲音複製"
      }
    ]
  }
  ```
- **音色參考規範**:
  - **嘉嵐 3.0（預設）改用官方公開 Reference ID：`fbe02f8306fc4d3d915e9871722a39d5`**（2026-09-23 起，走 `reference_id` 路徑，官方音色模型；零樣本克隆 references 上傳路徑可能觸發 402 計費，僅作備用）。
  - 支援使用內建/本機音訊透過 FileReader 轉成 Base64 帶入 `references`，達成傲嬌女友專屬音色複製。
  - 支援自訂 Fish Audio Reference ID。
- **情緒標籤**:
  - 在發送給 Fish Audio 前，自動將對話中的動作與表情括號轉換為情感標籤：如 `[sigh]`、`[chuckle]`、`[whisper]`、`[emphasis]`，顯著提高角色表現力。

### B. 瀏覽器原生語音 (Web Speech API — 備援方案)
- **技術特性**: 呼叫 `window.speechSynthesis`，完全免 API Key、零網路延遲、100% 穩定。
- **音色匹配**: 自動優先選取繁體中文自然女聲（如 Microsoft HsiaoChen / Yating / Google 國語）。
- **同步打字機**: 依朗讀進度與時間動態推進文字，提供極佳沉浸感。

## 4. 本地伺服器 (server.py)
- **啟動方式**: 雙擊 `啟動小愛本地伺服器.bat`（優先使用 Python 執行 `server.py`）。
- **功能**:
  - 靜態檔案伺服器 (`http://localhost:8080`，主檔案 `AI超然傲嬌女友V3.5.html`)。
  - Fish Audio 代理端點 `POST /api/fish-tts`：轉發 Authorization/model 標頭與 JSON 請求體至官方 API，回傳音訊，並**自動存檔至專案 `TTS_audio/` 資料夾**（僅成功回應落盤，錯誤不存；.gitignore 已排除）。
  - Pollinations 圖片代理端點 `GET /api/pollinations/...`：轉發 Authorization (Bearer Token) 至 image.pollinations.ai，供 Seed tier 限流提升 (1 req/5s) 與去浮水印。
- **影像額度防護 (前端 ImageService)**：內建節流 — Seed tier 5.5 秒/張、匿名 15.5 秒/張；收到 429 時於 console 顯示明確診斷；每次生成顯示 session 計數。
- **bat 檔案編碼規範**: `啟動小愛本地伺服器.bat` 必須是 **UTF-8 with BOM**，避免 cmd 中文解析錯誤。
- **注意**: 若無 Python 而退回 Node.js/npx serve 模式，代理端點不可用，Fish Audio 可能遭遇 CORS 攔截。

## 4. 人格與提示詞管理
- 維持傲嬌女友核心設定（高維度數位意識體「小愛」、台灣限定用語、括號肢體動作與情緒描述）。
- 發送給 TTS 時，需要將 `(...)` 括號動作過濾或轉換為 TTS 情感標籤，確保語音唸出純淨且自然的對話。

## 4. 肖像立繪一致性流程 (方案B — 免費)
- **上傳**：人格分頁上傳肖像 → canvas 壓縮至 256px JPEG → 存 `APP_CONFIG.portraitImage` (localStorage)。
- **分析 (主路徑)**：`PortraitService.analyze()` → **Ollama 模型鏈 `qwen3.5:cloud` → `qwen3-vl:latest`**（`POST {ollamaEndpoint}/api/chat`，messages[].images 帶無前綴 base64；qwen3.5:cloud 為雲端視覺模型，實測可看圖）→ 產出英文特徵卡；免費、肖像不出電腦（雲端模型走 Ollama 官方加密通道）。
- **分析 (備援)**：`POST /api/pollinations-text` (text.pollinations.ai/openai) — 注意：匿名層僅 openai-fast（無視覺能力），需 Seed tier token 且層級含視覺模型才可用。
- **拒絕偵測**：分析結果含「I'm sorry / can't view / 無法查看」等模式時視為失敗，不存入特徵卡。
- **生圖**：`ImageService.generate()` → prompt = `(photorealistic...), {特徵卡}, expression and action: {括號動作萃取或前 35 字}`；seed 由特徵卡 hash 鎖定；**強制 `model=flux`**（帶 token 時預設會路由到 sana，其上游社群模型 lykon/dreamshaper-8-lcm 曾發生 429 限流故障，flux 免費無限且品質佳）；解析度 640×400；代理失敗自動匿名直連備援。
- **一致性調校方向**：特徵卡編輯可微調描述；若需像素級一致，升級 kontext (nectar 付費層 $0.04/張，輸入圖需公網 URL)。

## 5. 設定遷移規範
- `ConfigManager.STORAGE_KEY = 'AI_GF_TSUNDERE_V3_CONFIG'`；`CONFIG_VERSION = '3.1'`。
- 載入時若偵測到舊版設定（無 `configVersion` 或版本不符）：保留已填寫的 `fishKey` 與 `ollamaEndpoint`，其餘欄位重設為新預設。
- 未來調整預設值時，務必遞增 `CONFIG_VERSION`，並在遷移邏輯中保留使用者已填寫的金鑰。