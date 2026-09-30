# 🔍 確認生圖實際使用哪把 API Key（瀏覽器 Console 腳本）

## 金鑰存放位置（回答你的問題）

金鑰**不存在任何檔案裡** — 存在**瀏覽器的 localStorage**（核心設定按「儲存並應用」時寫入，同一台電腦同一瀏覽器有效）。

## 查核步驟（10 秒完成）

1. 在開著的網頁按 **F12** → 切到 **Console** 分頁
2. 貼上以下整段 → 按 Enter：

```js
(function(){
  const c = JSON.parse(localStorage.getItem('AI_GF_TSUNDERE_V3_CONFIG') || '{}');
  const mask = k => k ? k.slice(0,6) + '…' + k.slice(-4) : '(空)';
  console.log('─── 金鑰現況 ───');
  console.log('LLM 分頁金鑰 (geminiKey):', c.geminiKey ? mask(c.geminiKey) : '(空)');
  console.log('生圖金鑰 (geminiImageKey):', c.geminiImageKey ? mask(c.geminiImageKey) : '(空)');
  console.log('生圖模型:', c.geminiImageModel || '(預設)');
  console.log('生圖引擎:', c.imageEngine || '(預設)');
})();
```

3. Console 會顯示兩把金鑰的**開頭 6 碼 + 尾 4 碼**（中間遮蔽）— 你就能對照出：
   - 生圖金鑰 = **真的留空** → 生圖用的是 LLM 那把（Free tier key）
   - 生圖金鑰 = **Tier 2 那把還在** → 表示你改欄位後**沒按「儲存並應用」**（localStorage 還是舊值）

## 關於「Free key 居然能生圖」的判斷

如果你查核後確認生圖金鑰真的留空 → 生圖用的是 Free key，而有免費額度 — 可能是 **Google 10 月初的配額更新**（我們 09-27 測得 limit 0 是當時狀態，10 月 Google 可能調整了 image 模型免費層）— 這對你是好消息（免費就能生圖），但需觀察是否穩定。

## 順帶提醒

你的 server 是 09-26 18:01 啟動的 — **今天(09-30)新增的 Pollinations 代理端點需要重啟 bat** 才會生效（Pollinations 引擎選項才會通）。