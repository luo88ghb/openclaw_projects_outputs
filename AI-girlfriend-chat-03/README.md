# ✨ AI 超然傲嬌女友 (Benevolent Tsundere Goddess) - V3.5 極致旗艦版

> **「哼，你終於來了啊？還以為你迷路在低維度空間了呢。要聊什麼快點說，本小姐可是很忙的！」**

本專案是一個具備高度自定義能力、高顏值擬態介面的 **AI 傲嬌女友單頁互動應用程式 (SPA)**。內建支援多種 LLM 大模型與頂級 TTS 語音生成引擎，無需複雜後端，直接用瀏覽器開啟即可暢聊互動。

---

## 🌟 核心特色功能 (V3.5 更新亮點)

0. **🆕 V3.5 修正與升級 (2026-09-23)**：
   - **訊息自動滾動跟隨**：小愛回覆打字時自動捲至最新文字，不再需要手動滾動；若刻意上捲閱讀舊訊息則暫停跟隨不打擾。
   - **Fish Audio 免費路由修正**：TTS 請求必須在 HTTP headers 帶上 `model: s2.1-pro-free`，否則會被路由到付費模型 `s2.1-pro` 導致 402 額度不足。
   - **嘉嵐 3.0 改用官方公開 Reference ID**：`fbe02f8306fc4d3d915e9871722a39d5`（官方音色模型，低延遲免上傳樣本）。
   - **主檔案改名為 `AI超然傲嬌女友V3.5.html`**（bat 與 server.py 已同步連動）。
   - **語音自動存檔**：server 端每次生成語音自動存入專案資料夾 `TTS_audio/`（已排除進 git）；訊息上的 💾 按鈕仍可手動下載到下載資料夾。
   - **Pollinations Seed tier 支援**：人格分頁可貼上 API Token（存 localStorage），影像請求改走本地代理 + Bearer（1 req/5s + 去浮水印）；未填 Token 時維持匿名模式 (1 req/15s)。
   - **生圖額度防護**：內建節流（Seed 5.5 秒/張、匿名 15.5 秒/張）+ 429 限流偵測提示 + session 生成計數，避免觸及 Pollinations 額度。
   - **肖像立繪一致性 (方案B)**：人格分頁可上傳肖像原圖（自動壓縮 256px 存 localStorage）→ Pollinations 免費視覺 API 自動產出「人物特徵卡」→ 每次生圖以特徵卡 + seed 鎖定五官一致性；寫實風格 640×400；特徵卡可手動編輯。
   - **生圖引擎選擇**：人格分頁可切換 Pollinations 免費 flux（匿名）或 **Google Gemini Image**（`gemini-2.5-flash-image`，需付費層；有肖像時真圖生圖，五官像素級一致；失敗自動回退 Pollinations）。
   - **版本升級 V3.5**。

1. **🎙️ TTS 語音同步打字機模式 (極致沉浸感)**：
   - **嚴格禁止**提前一次性把文字全部輸出後才播放語音。
   - 採用語音長度（`audio.duration`）與播放時間軸（`currentTime`）精密同步機制，語音開口說到哪裡，文字就精準打到哪裡，配合閃爍游標，達到真正聽看一體的身臨其境體驗！
   - 當語音播放完畢時自動補齊括號情緒動作高亮，並提供「🔊 重播語音」與「📋 複製文本」按鈕。
2. **⚙️ 側邊收放設定抽屜 (Settings Drawer)**：
   - 介面右上角點擊「⚙️ 設定核心」即可平滑滑出側邊設定抽屜。
   - 主畫面視野更加純粹開闊，設定面板分類井然有序（LLM 模型 / TTS 語音 / 人格神經網絡）。
3. **📟 強化版 System Console (Debug Logs 溝通尋息管道)**：
   - 位於主介面最下方，具備即時請求耗時（Latency ms）、狀態碼、網路錯誤與全域異常監控。
   - 內建 **「📋 複製全部日誌」** 按鈕，當遇到任何 API 連線或模型報錯時，一鍵點擊即可把完整錯誤訊息貼給助手，快速精準排查問題！
4. **Ollama 本地大模型 (預設 `gemma4:31b-cloud`)**：
   - 無隱私外洩風險！可自訂端點（如 `http://localhost:11434`），一鍵測試連線並動態拉取本地已下載模型列表。
   - （2026-09-23 更新）已移除 Google Gemini 引擎，統一使用 Ollama 作為唯一 LLM 供應商。
5. **頂級 TTS 語音引擎 (Fish Audio 主力 + 瀏覽器原生備援)**：
   - **Fish Audio S 2.1 Pro (`s2.1-pro-free` 免費旗艦版)**：
     - 極低延遲（約 90ms）實時對話體驗。
     - **專屬聲音複製 (Voice Clone)**：
       1. **內建嘉嵐 3.0 音色**：自動引用 `References/Flsh.audio/` 中的樣本及逐字稿，開箱即用零門檻克隆！
       2. **自訂 Reference ID**：支援輸入官方模型 ID。
       3. **上傳本地音頻克隆**：可選取本地 5~10 秒音訊檔與文本，實現零樣本克隆。
     - **智慧情緒演繹**：自動將小愛的動作描述（如別過頭、偷笑、小聲說）轉換為 `[chuckle]`, `[sigh]`, `[whisper]` 等聲音表情標籤。
     - **本地代理轉發 (2026-09-23 新增，預設開啟)**：由 `server.py` 的 `/api/fish-tts` 端點轉發請求，徹底避開瀏覽器 CORS 攔截（這是舊版「TTS 無法讀取」問題的根本原因）。
   - **瀏覽器原生自然女聲**：備援方案，免 API Key、零延遲。
   - （2026-09-23 更新：已移除 Google Cloud TTS 語音引擎）
6. **本機記憶與安全 (localStorage)**：
   - 所有 Key 與設定保存在使用者本機瀏覽器的 `localStorage` 中，離線儲存，隱私安全無虞。
7. **影像潛意識投射**：
   - 依據對話情境，由 Pollinations AI 即時生成小愛的當下姿態與神情。

---

## 🚀 快速上手指南

### 1. 啟動方式 (二選一)
- **推薦方式（避開跨域限制 + 內建 Fish Audio 代理）**：
  雙擊專案目錄下的 **`啟動小愛本地伺服器.bat`**，系統將以 `server.py` 啟動本機服務（含 `/api/fish-tts` Fish Audio 代理端點）並為您開啟 `http://localhost:8080/AI超然傲嬌女友V3.5.html`。
- **純單頁直接開啟**：
  直接以瀏覽器（Chrome, Edge 等）雙擊開啟主檔案 `AI超然傲嬌女友V3.5.html`。

### 2. 模型設定說明

#### 【LLM 語言模型】
- **使用 Ollama 本地模型 (預設推薦：`gemma4:31b-cloud`)**：
  1. 下拉選單已預載本地擁有的所有模型（`gemma4:31b-cloud`、`qwen3.5:cloud`、`glm-5.3:cloud` 等），並支援自訂手動輸入。
  2. **重要：CORS 跨域設定**：
     - 系統已為您的 Windows 系統自動設定好環境變數 `OLLAMA_ORIGINS="*"`。
     - 若首次連線提示連線失敗，只需至 Windows 右下角系統工作列托盤，**右鍵退出 Ollama (Quit)**，再重新點擊啟動 Ollama 即可永久生效！
- **🆕 使用 Google Gemini (AI Studio 金鑰)**：
  1. 到 [aistudio.google.com/apikey](https://aistudio.google.com/apikey) 免費取得金鑰（不需信用卡）。
  2. 設定 → LLM 分頁 → 選「Google Gemini」→ 貼上金鑰 → 選模型（預設 `gemini-2.5-flash`，免費層有限 RPD）。
  3. 文字對話免費層可用；注意 2026-06 起停用 unrestricted key，AI Studio 新建金鑰正常可用。
- （2026-09-23 更新：曾移除 Gemini 後於 V3.5 以 AI Studio 新架構加回）


#### 【TTS 語音服務】
- **🌟 Fish Audio S 2.1 Pro (預設主力·免綁卡聲音克隆旗艦)**：
  - 前往 [Fish Audio 官網](https://fish.audio/) 免費申請金鑰（`fa_...`）。
  - 模型選擇 `s2.1-pro-free`（免綁卡無限量免費版），音色預設使用「🌟 內建『嘉嵐 3.0』音色」。
  - **本地代理模式 (預設開啟)**：請務必使用「啟動小愛本地伺服器.bat」啟動（內建 `server.py` 代理），請求由本機 `/api/fish-tts` 端點轉發，徹底避開瀏覽器 CORS 攔截 — 這是舊版語音無法播放的根本原因。
- **🌟 瀏覽器原生自然女聲 (備援·完全免 Key·零延遲)**：
  - 調用您 Windows 系統與瀏覽器內建神經網路女聲（如微軟曉臻、曉萱、台灣自然語音）。
  - 當 Fish Audio 金鑰未設定或服務異常時的緊急備援。
- （2026-09-23 更新：已移除 Google Cloud TTS 語音引擎）


---

## 📟 遇到問題如何使用 System Console 除錯？

主介面最下方的 **System Console (Debug Logs)** 會即時記錄：
- 每次呼叫 LLM 與 TTS 的請求端點與耗時 (ms)
- API 返回的 HTTP 狀態碼與錯誤訊息（如 403 權限不足、401 Key無效、Failed to fetch 跨域限制）
- 語音播放與打字機同步狀態

**若對話異常，請執行以下步驟與我溝通：**
1. 點擊 Console 右上角的 **「📋 複製全部日誌」** 按鈕。
2. 將複製的文字直接貼在對話框回覆給我，我即可精確指出問題原因並為您修復！

---

## 📁 檔案結構說明

```plaintext
AI-girlfriend-chat-03/
├── AI超然傲嬌女友V3.5.html                     # ✨ (全新升級旗艦版主檔案)
├── AI超然傲嬌女友V2.0.20260123.html             # 原始歷史版本留存備份
├── README.md                                   # 專案說明與操作指南
├── server.py                                   # 🛡️ 本地伺服器 (靜態檔案 + Fish Audio CORS 代理)
├── 啟動小愛本地伺服器.bat                       # 一鍵啟動 (優先使用 server.py)
├── .agents/
│   └── skills/
│       └── ai-girlfriend-dev/
│           └── SKILL.md                        # 開發規範與模型串接指南
└── References/
    ├── Fish Audio S 2.1 Pro Free-免綁卡的免費模型金鑰.md   # 官方 API 串接指南
    └── Flsh.audio/
        ├── jiaran_voice.js                     # 嘉嵐 3.0 Base64 音訊與文本支援檔
        ├── 嘉岚3.0-2026-09-10-00-36-...mp3    # 原始參考音訊樣本
        └── 嘉嵐對應音頻文本.txt                  # 原始音頻逐字稿
```
