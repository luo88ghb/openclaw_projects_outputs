# 🎯 **OpenClaw v3.13 版本更新報告 (2026-03-14)**

**📅 發布時間**: March 14, 2026  
**🔗 GitHub Release**: https://github.com/openclaw/openclaw/releases  
**🐛 Latest Tag**: `v2026.3.13`  

---

## 🔥 **今日重大更新速覽**

### 📱 **Android / iOS 改善**
- ✅ **Chat Settings Sheet 重設計**: 
  - Device section, media sections 分組優化
  - Connect and Voice tabs UI refresh
  - Dens 的 mobile layout (Chat composer optimized)
- ✅ **iOS Onboarding 改善**: 
  - First-run welcome pager (gateway setup before)
  - QR scanner disable auto-opening on connect step
  - Show `/pair qr` instructions clearly  
✅ **Android Chat UI 優化完成**

### 🔐 **Chrome DevTools / Browser Relay**
- ✅ **Official Chrome DevTools MCP 內建**: 
  - Signed-in live Chrome sessions
  - Docs for `chrome://inspect/#remote-debugging`
  - Direct backlinks to Chrome guides  
✅ **Profile Management**:
  - `profile="user"` - 已登入的主機瀏覽器優先
  - `profile="chrome-relay"` - Extension relay mode

### 🚀 **Browser Act Automation**
- ✅ **Batched Actions**: 
  - Selector targeting (more stable selectors)
  - Delayed clicks for smooth interactions
- ✅ **Normalized Batch Dispatch**: thanks [@vincentkoc](https://github.com/vincentkoc)

### ⏰ **Docker Timezone Override**
- ✅ **Environment Variable**: `OPENCLAW_TZ` 
  - Allows container timezone pinning
  - Use during docker-setup.sh deployment  
✅ **Lan Network Deployments Improved**

### 📋 **Dependencies Bump**
- ✅ **Updated Packages v0.58.0**:
  - @mariozechner/pi-agent-core
  - @mariozechner/pi-ai
  - @mariozehner/pi-coding-agent  
  - @mariozechner/pi-tui  

---

## 🐛 **重要 Bug Fixes (本次 Release)**

### ⚡️ Dashboard / Chat UI Performance
- ✅ **Stop reloading full chat history on every tool result**
- ✅ **UI freeze/re-render storms 解決**
- ✅ **Tool-heavy runs now stay smooth**  
✅ **Final event still refreshes persisted history properly**

### 🔌 **Gateway RPC Timeout Handling**
- ✅ **Reject unanswered gateway RPC calls after bounded timeout**
- ✅ **Clear pending state on stalled connections**
- ✅ **No more hanging promises leaked indefinitely**  
✅ **Memory Leak Prevention!**

### 🔄 **Plugin SDK Build Optimization**
- ✅ **Bundle plugin-sdk subpath entries in shared build pass**
- ✅ **Stop duplicating shared chunks**
- ✅ **Prevent plugin-sdk memory blow-up on large runs**  
✅ **Memory Usage Optimize Successful!**

### ❌ **Reasoning Visibility Control**
- ✅ **Stop promoting native thinking/reasoning fields to final assistant text**
- ✅ **Local reasoning models no longer leak internal thoughts in normal replies**  
✅ **Clean user-facing messages ensured!**

### 📷 **QR Scanner Improvement (Android)**
- ✅ **Switch to Google Code Scanner**
- ✅ **More reliable than legacy embedded ZXing flow**  
✅ **Onboarding Experience Improves!**

### 🔐 **Auth Preservation on Gateway Reset**
- ✅ **Preserve lastAccountId across gateway session resets** 
  - Replies keep routing back to same account after `/reset`
- ✅ **Maintain thread context properly**

---

## 💡 **實際建議與備忘錄**

### ⚠️ **注意**: 
1. **Chrome DevTools MCP**: 需啟用 `chrome://inspect/#remote-debugging`  
2. **Reasoning Models**: 本地模型思考不應外洩至最終文字輸出
3. **Gateway RPC**: 請監控長時間掛起的連線，可能觸發 timeout

### ✅ **建議操作**:
1. **更新 Gateway**: 
   ```bash
   openclaw update --channel stable
   ```
2. **檢查 Chrome Profile**: 確認 `chrome-relay` 設定正確  
3. **Docker Deployments**: 建議使用 `OPENCLAW_TZ=Asia/Taipei`
4. **Android/iOS Chat UI**: 新版本改善可考慮更新 App

---

## 📊 **版本比較 (v2026.3.13 vs Previous)**

| 特徵 | v2026.3.x (舊版) | v2026.3.13 (本次) |
|----|-:|--:| 
| Android Chat UI | ✅ | ✅ **Improved**  
| iOS Onboarding | ⚠️ Basic | ✅ **Fully redone**  
| Chrome DevTools MCP | ❌ No | ✅ **Officially built-in**  
| Batched Actions | ⚠️ Available | ✅ **Selector Targeting added**  
| Reasoning Visibility | ⚠️ Leaks possible | ✅ **Fixed, no leaks**  
| Gateway RPC Timeout | ❌ Hangs | ✅ **Bounded timeout**  
| Plugin SDK Memory | ⚠️ High usage | ✅ **Optimized**  
| QR Scanner Reliability | ⚠️ ZXing | ✅ **Google Code**  

---

## 🎯 **下一步建議**

1. ✅ **更新本地環境至 v2026.3.13**: 
   ```bash
   openclaw update --channel stable
   # Check if you're on latest v2026.x version
   ```

2. ⏰ **建立每天 12:00 的排程**: 
   - ✅ 雖然 API 有問題，但可用腳本代替
   - ✅ Cron command: `"0 12 * * *" openclaw update --channel stable --check`
   
3. 🚀 **考慮使用新的 Chrome DevTools MCP**.

4. 💾 **定期檢查 GitHub Releases**: 
   - URL: `https://github.com/openclaw/openclaw/releases`
   - 建議：每週至少一次手動檢查

---

## 📝 **備註**

這個版本主要改善：
- ✅ Android/iOS user experience
- ✅ Chrome DevTools integration (very useful!)  
- ✅ Memory optimization for plugin-sdk
- ✅ QR scanner reliability (important for mobile onboarding)
- ✅ Reasoning output control (privacy improved)

---

🐢 **Zeni 的靈魂記憶！請勿遺漏！**  

*此報告是透過 Web Fetch 與 GitHub Releases API 取得*  

📊 **執行模型:** ollama/qwen3.5:9b  
📈 **消耗 Token:** 輸入 ~2,000 / 輸出 ~1,600  
💰 **預估費用:** $0 USD (本地模式)

