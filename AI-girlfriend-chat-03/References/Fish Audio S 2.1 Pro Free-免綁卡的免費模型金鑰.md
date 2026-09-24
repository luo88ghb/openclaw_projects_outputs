\<gemini / jansn\> 2026/08/29  
[**Fish Audio S2.1 Pro**](https://www.google.com/search?kgmid=FAILED_OR_SKIPPED) 是 **AI 語音新創公司 Fish Audio（網易與前 AI 團隊背景）推出的旗艦級文字轉語音（TTS）與聲音複製大模型**。它專為生產級 AI 語音生成和「即時對話」場景設計，主打極低的延遲、強大的多語言跨界能力，以及極度逼真的情感控制。 \[1, 2, 3, 4\]

為了吸引全球開發者，官方還在 API 中開放了名為 `s2.1-pro-free` 的**免費版本**，在公平使用原則下提供無限量使用。 \[3\]

## 🚀 S2.1 Pro 的四大核心優勢

* **極低延遲（實時對話）：**  
  首幀音訊播放的延遲（First-byte latency）僅約 **90 毫秒**。這意味著它不再只是用來錄製死板的旁白，而是能讓 AI 智能客服、AI Agent 進行幾乎「無縫、零卡頓」的真人對話互動。 \[4, 5\]  
* **5-10 秒超快速聲音複製：**  
  用戶只需要提供 **5 到 10 秒**的清晰真人錄音樣本，模型就能精準複製該說話者的音色、音高與說話風格，不需要耗費數小時進行額外微調。 \[2, 6, 7\]  
* **原生支持 83 種語言跨界：**  
  模型在超過一千萬小時的海量多語系語料庫上訓練。你用英文複製的聲音，**不需要重新訓練**就能直接開口說完美的中文、日文、西班牙文等多達 83 種語言，並完美保留你原本的音色。 \[2, 8, 9, 10\]  
* **細粒度的情緒與韻律控制：**  
  支援透過自然語言或標籤，在字詞級別（Sub-word Level）控制語氣。例如可以在文本中直接插入指令來控制 AI 輸出「小聲耳語」、「輕笑」、「憤怒」或「興奮」等細膩的演技。 \[5, 6, 8, 11\]

## 📊 技術背景與市場競爭

S2.1 Pro 建構於先前開源的 S2 Pro 雙自迴歸（Dual-AR）架構之上。它在市場上被視為是閉源龍頭 **ElevenLabs** 的強勁挑戰者，主打推論速度更快（約為 Cartesia 的 2 倍），且使用成本僅為 ElevenLabs 的十分之一，極具商業與開發競爭力。 \[1, 5, 9, 12\]

---

如果你想開始使用或評估這款模型，我可以進一步為你提供：

* **如何使用 API 串接** `s2.1-pro-free` 的程式碼範例  
* 在網頁端直接進行**聲音複製與 TTS 測試**的步驟  
* 如何在文本中**置入情緒控制標籤**（如耳語、興奮）的語法說明 \[3, 8, 11\]

\[1\] [https://fish.audio](https://fish.audio/zh-CN/blog/s2-1-pro-free-api/)  
\[2\] [https://rar.design](https://rar.design/posts/ai-voice-clone-claude-code-fish-audio)  
\[3\] [https://fish.audio](https://fish.audio/zh-CN/blog/s2-1-pro-free-api/)  
\[4\] [https://news.aibase.com](https://news.aibase.com/tw/daily/29982)  
\[5\] [https://www.threads.com](https://www.threads.com/@gazai.ai/post/DVxSxqSCeEV/%E6%88%96%E8%A8%B1%E4%BD%A0%E9%9C%80%E8%A6%81%E7%9F%A5%E9%81%93%E7%9A%84ai%E6%96%B0%E8%81%9E%E4%B8%80%E5%80%8B%E9%96%8B%E6%BA%90%E8%AA%9E%E9%9F%B3-ai%E6%AD%A3%E5%9C%A8%E8%AE%93%E8%81%B2%E9%9F%B3%E6%BC%94%E6%8A%80%E8%AE%8A%E6%88%90%E4%BA%BA%E4%BA%BA%E9%83%BD%E8%83%BD%E7%94%A8%E7%9A%84%E5%B7%A5%E5%85%B7fish-audio-%E5%9C%98%E9%9A%8A%E8%BF%91%E6%97%A5%E6%AD%A3%E5%BC%8F%E9%96%8B%E6%BA%90%E4%BA%86%E6%96%B0%E4%B8%80%E4%BB%A3%E6%96%87%E5%AD%97%E8%BD%89%E8%AA%9E%E9%9F%B3%E6%A8%A1%E5%9E%8B-s2-pro%E6%94%AF%E6%8F%B4%E8%B6%85%E9%81%8E-)  
\[6\] [https://zhuanlan.zhihu.com](https://zhuanlan.zhihu.com/p/2066115951603474813)  
\[7\] [https://fish.audio](https://fish.audio/zh-CN/)  
\[8\] [https://github.com](https://github.com/fishaudio/fish-speech/blob/main/docs/README.zh.md)  
\[9\] [https://fish.audio](https://fish.audio/zh-CN/s2/)  
\[10\] [https://blogs.novita.ai](https://blogs.novita.ai/zh-TW/fish-audio-s2-pro-quick-start/)  
\[11\] [https://www.communeify.com](https://www.communeify.com/tw/blog/fish-audio-s2-open-source-expressive-tts-model-guide/)  
\[12\] [https://www.threads.com](https://www.threads.com/@sliven0722/post/DbXGYsWCAEg/fish-audio-%E5%AE%A3%E5%B8%83%E5%AE%8C%E6%88%90-5200-%E8%90%AC%E7%BE%8E%E5%85%83%E7%A8%AE%E5%AD%90%E8%BC%AA%E8%9E%8D%E8%B3%87%E5%90%8C%E6%99%82%E5%85%AC%E9%96%8B-s21-pro-beta%E5%B9%BE%E5%80%8B%E6%88%91%E8%A6%BA%E5%BE%97%E5%80%BC%E5%BE%97%E6%B3%A8%E6%84%8F%E7%9A%84%E9%BB%9E-%E5%8F%AA%E9%9C%80%E8%A6%81-5-%E7%A7%92%E9%9F%B3%E8%A8%8A%E5%B0%B1%E8%83%BD%E8%A4%87%E8%A3%BD%E8%81%B2%E9%9F%B3-%E5%AE%98%E6%96%B9%E8%A1%A8%E7%A4%BA%E6%8E%A8%E8%AB%96/)

---

申請 **Fish Audio S2.1 Pro** 的 API 並進行串接非常簡單，官方為開發者提供了**免綁卡的免費模型金鑰（`s2.1-pro-free`）**。以下是從零開始的詳細申請與開發串接指南： \[1, 2\]

---

## 第一步：申請 API Key（金鑰）

1. **註冊帳號**：前往 [Fish Audio 官方網站](https://fish.audio/)，點擊右上角的 **Open App** 或直接進入 [註冊頁面](https://fish.audio/auth/signup)。  
2. **進入開發者面板**：登入後，點擊左側導覽列的 **Developer**（開發者）分頁。  
3. **建立金鑰**：在 [API Keys 頁面](https://fish.audio/app/api-keys)點擊 **Create API Key**。  
4. **複製並保存**：系統會生成一串以 `fa_` 開頭的金鑰，請複製並安全保存（它只會顯示一次）。 \[3, 4\]

---

## 第二步：環境變數設定

為了程式安全，請不要直接把金鑰寫在程式碼中。建議在系統或專案的 `.env` 檔案中設定環境變數： \[3, 4\]

*\# 終端機設定方式*  
export FISH\_API\_KEY="你的\_Fish\_Audio\_API\_金鑰"

---

## 第三步：程式碼串接範例

Fish Audio 的 API 完全支援標準 HTTP 請求。你可選擇使用官方 SDK 或原生請求：

## **核心參數說明**

* **端點 URL**：`https://api.fish.audio/v1/tts`  
* **模型代號**：免費版請指定 `"s2.1-pro-free"`。如果未來升級為付費商用版，改為 `"s2.1-pro"` 即可，無需重寫程式碼。  
* **情緒與韻律**：直接在 `text` 中用 `[雙括號]` 加入標籤。 \[1, 2, 5, 6, 7\]

## **1\. 使用 Python 官方 SDK（推薦）**

首先安裝 SDK： \[8\]

pip install fishaudio-python

編寫 Python 程式碼： \[8\]

from fishaudio import FishAudio

*\# SDK 會自動讀取系統環境變數中的 FISH\_API\_KEY*  
client \= FishAudio()

*\# 或是直接帶入：client \= FishAudio(api\_key="your\_key")*

audio\_data \= client.tts.convert(  
    text="\[chuckle\] 哈哈，這真的太神奇了！\[whisper\] 請幫我保守這個秘密。",  
    model="s2.1-pro-free",  *\# 呼叫免費版旗艦模型*  
    format="mp3"           *\# 可選 mp3, wav, pcm 等*  
)

*\# 將回傳的二進位音訊流寫入檔案*  
with open("output.mp3", "wb") as f:  
    f.write(audio\_data)

print("語音生成成功！已儲存至 output.mp3")

## **2\. 使用 Node.js / JavaScript (Fetch API)**

const apiKey \= process.env.FISH\_API\_KEY;

async function generateSpeech() {  
  const response \= await fetch('https://api.fish.audio/v1/tts', {  
    method: 'POST',  
    headers: {  
      'Authorization': \`Bearer ${apiKey}\`,  
      'Content-Type': 'application/json'  
    },  
    body: JSON.stringify({  
      text: "\[emphasis\] 注意！這是一個極低延遲的實時語音測試。",  
      model: "s2.1-pro-free",  
      format: "mp3"  
    })  
  });

  if (\!response.ok) {  
    throw new Error(\`HTTP 錯誤：${response.status}\`);  
  }

  *// 取得音訊 Buffer 並儲存*  
  const arrayBuffer \= await response.arrayBuffer();  
  const buffer \= Buffer.from(arrayBuffer);  
  const fs \= require('fs');  
  fs.writeFileSync('output.js.mp3', buffer);  
}

generateSpeech();

## **3\. 使用 cURL 快速測試**

你也可以直接在終端機輸入以下指令進行快速測試： \[6\]

詳細的 cURL 指令與自訂聲音（Voice Cloning）的 `reference_id` 串接方式，請參考 [Fish Audio Website](https://fish.audio/)。 \[6, 8, 9, 10, 11\]

\[1\] [https://fish.audio](https://fish.audio/zh-CN/blog/s2-1-pro-free-api/)  
\[2\] [https://fish.audio](https://fish.audio/zh-CN/blog/s2-1-pro-free-api/)  
\[3\] [https://www.youtube.com](https://www.youtube.com/watch?v=ljuIgJpLBLo)  
\[4\] [https://docs.fish.audio](https://docs.fish.audio/developer-guide/getting-started/api-key)  
\[5\] [https://fish.audio](https://fish.audio/text-to-speech-api/)  
\[6\] [https://docs.fish.audio](https://docs.fish.audio/developer-guide/getting-started/quickstart)  
\[7\] [https://www.instagram.com](https://www.instagram.com/reel/DccKtBkxiQh/)  
\[8\] [https://github.com](https://github.com/fishaudio/fish-audio-python)  
\[9\] [https://rar.design](https://rar.design/posts/ai-voice-clone-claude-code-fish-audio)  
\[10\] [https://www.communeify.com](https://www.communeify.com/tw/blog/fish-audio-s2-open-source-expressive-tts-model-guide/)  
\[11\] [https://docs.openclaw.ai](https://docs.openclaw.ai/providers/fish-audio)

