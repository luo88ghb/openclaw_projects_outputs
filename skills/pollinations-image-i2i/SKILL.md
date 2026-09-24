---
name: "pollinations-image-i2i"
description: "Pollinations 圖生圖 500 與 sana 429 時使用；產出參考圖公網化與 i2i 測試流程。"
---

# Pollinations 圖生圖 (i2i) 整合

呼叫 image.pollinations.ai 的圖生圖模型（kontext / nanobanana / seedream）做「參考圖 + 編輯指令」的一致性生成（保五官、改表情/服裝/髮型）。

## Steps

1. **先確認模型層級與可用性**。i2i 模型（kontext / nanobanana / seedream）全部屬 nectar 付費層：匿名與 auth.pollinations.ai 的 seed 層 token 一律 HTTP 500 `{model} model is only available on enter.pollinations.ai`。需 enter.pollinations.ai 註冊 + Pollen 餘額（$1 ≈ 1 Pollen ≈ kontext 200 張；註冊開發者有每日 Pollen 補助）。免費可用只有 flux（文生圖為主，忽略參考圖）與 sana（上游常故障）。
   - 完成準則：已知目標模型層級與對應錯誤訊息，再決定免費或付費路徑。

2. **準備參考圖公網 URL**。i2i 的 `image` 參數需公網 URL，本機檔案先上傳臨時圖床，順序：telegra.ph/upload（multipart file 欄位 → JSON src → https://telegra.ph + src）→ litterbox.catbox.moe（1 小時自動刪）→ 0x0.st（30 天）。tmpfiles.org 常連不上。隱私：圖會短暫存在公網，肖像照需告知用戶。
   - 完成準則：取得 URL 且以 urllib 回讀確認可存取。

3. **組請求**：`GET https://image.pollinations.ai/prompt/{quote(prompt)}?image={quote(image_url,safe="")}&width=&height=&seed=&nologo=true`。⚠️ 陷阱：**`model=flux` 與 `seed` 同時出現會被錯誤路由到 sana（上游 429 包成 500）**— 匿名預設就是 flux，i2i 場景移除 model 參數即可。帶 token 時加 `Authorization: Bearer`。
   - 完成準則：回應 Content-Type 為 image/* 即成功。

4. **拒絕與限流偵測**：上游回文字含 "I'm sorry / can't view / can't analyze" 或 HTTP 429 時視為失敗，不採用結果；匿名限流 15 秒/張（token 5 秒）— 逐張間隔至少 15.5 秒，錯誤內文顯示給用戶。
   - 完成準則：錯誤有上游內文、節流有紀錄。

5. **批次測試工具模式**：參考圖 → 逐模型逐表情組 URL（prompt 經 quote）→ GET 下載存檔 → 輸出 results_時間戳.json（每張記 prompt/seed/model/狀態/錯誤內文）。金鑰讀取順序：--token > 環境變數 POLLINATIONS_TOKEN > 同目錄 token.txt（gitignore 排除）。
   - 完成準則：多模型批次單張失敗不中斷，JSON 含全部上游錯誤內文。

## Reference

- 模型費用（官方 registry）：kontext $0.04/張、nanobanana $0.02/張、seedream $0.03/張；flux 免費無限。
- 匿名 flux 圖右下角有 pollinations.ai 浮水印（nologo 需帳號）。
- 陷阱：`model=flux + seed` 同時出現 → 被路由到 sana（上游 429）— 移除 model 參數即可。
- 陷阱：匿名文字層只有 openai-fast（無視覺）— 肖像特徵分析改用本機 Ollama 視覺模型（如 qwen3-vl / qwen3.5:cloud，messages[].images 帶無前綴 base64，實測可正確辨識顏色）。
- 陷阱：測試腳本 `proc.terminate()` 後必須 `proc.wait()`，否則殘留舊 server 佔住連接埠，新代碼請求誤判 404/500。

- 陷阱：測試腳本 `proc.terminate()` 後必須 `proc.wait()`，否則殘留舊 server 佔住連接埠，新代碼請求誤判 404/500。
- 替代供應商全景（2026-09-23 實測）：Pollinations i2i×3 全鎖 enter 付費牆（見步驟 1）；**Replicate API 全模型 402 Insufficient credit** — try-for-free 只限網頁遊樂場，未綁卡新帳號限速 6 RPM，儲值後可用（`test-tools/replicate_i2i_test.py`，token 讀 replicate_token.txt，input_image 支援 data URI 肖像不出本機）；HF Inference Providers 免費僅 $0.10/月（SDXL 約 2-5 張）不足。
- 最後免費路徑：**Google AI Studio 金鑰 + Gemini 2.5 Flash Image（nano-banana 本尊）** — 免費層可圖生圖（有限 RPD，2026-06 起 unrestricted key 停用、AI Studio 新金鑰正常綁定即可）。工具 `test-tools/gemini_i2i_test.py`：token 讀 aistudio_token.txt，`POST {v1beta}/models/{model}:generateContent` 帶 `x-goog-api-key`，contents.parts = text + inline_data(base64) 直送（肖像不出本機、免圖床），回應從 candidates[].content.parts[].inline_data 取圖，15 秒 RPM 保護，results_gemini/ JSON 記錄。
- 圖床探測陷阱：tmpfiles.org 常直接連不上（逾時）、0x0.st 偶發 503 — 依連通性實測動態選床，telegra.ph 一般最穩但**不會自動刪除**（肖像公開常駐，隱私需告知用戶）。
