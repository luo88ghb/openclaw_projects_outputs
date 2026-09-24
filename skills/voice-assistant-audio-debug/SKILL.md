---
name: "voice-assistant-audio-debug"
description: "Zeni voice assistant wake word fails, mic silent, device errors: diagnose audio pipeline. 喚醒沒反應/麥克風. Produces root cause + fix."
---

# Zeni Voice Assistant 音訊與喚醒診斷

## 適用時機
Zeni_Voice_Assistant（`C:\Users\danny\.openclaw\workspace\projects\Zeni_Voice_Assistant`）出現：喚醒詞沒反應、麥克風看似沒聲音、音訊裝置開不起來、log 異常。

## 步驟

1. **先讀喚醒視窗轉寫日誌。** 助手運行時每個偵測視窗的轉寫以 `Wake window heard: '...'` 記錄。若 `logs/zeni_voice.log` 為 0 bytes，改從助手背景行程的 stdout 讀（OpenClaw process log），並跳到步驟 6 修 log。完成條件：知道喚醒模型「聽到什麼」。
2. **辨識 Whisper 幻覺＝媒體聲飽和。** 連續視窗出現重複固定字串（如「字幕by…」「字幕製作人…」「訂閱」「謝謝觀看」）代表麥克風聽到的是喇叭播放的影片/音樂，不是人聲。請使用者暫停媒體後重測。完成條件：乾淨視窗不再出現幻覺字串。
3. **日誌安靜或無法取得時，探測裝置。** 在專案根目錄執行 `venv\Scripts\python.exe probe_all_devices.py`：對每個輸入裝置×取樣率錄 2 秒並回報 RMS。RMS 約 300-600＝活著；精確 0＝卡死或死端點；OPEN FAIL＝不可用。完成條件：找到可用的裝置+取樣率組合。
4. **解卡 USB 端點。** 強制 kill 持有串流的行程會讓 USB 音訊端點輸出全零；反覆開關裝置（探測腳本本身就是）可恢復。停止助手時優先用 Ctrl+C 優雅關閉而非 kill。完成條件：探測顯示非零 RMS。
5. **受控驗證端到端收音。** `capture_speech.py <秒數> out.wav` 錄原始音；`analyze_wav.py out.wav` 看能量包絡；`transcribe_wav.py out.wav` 用 small 模型轉寫。完成條件：選定裝置能收到並正確轉寫使用者說的話。
6. **修復 0-byte log 陷阱（若命中）。** src 模組在 import 時呼叫 `logging.basicConfig`（僅 stdout），使 main.py 的 basicConfig 變無效；main.py 已改為對 root logger 明確掛 FileHandler——編輯 logging 相關程式時保留此模式。完成條件：`logs/zeni_voice.log` 開始增長。
7. **喚醒模型與比對詞。** tiny 對中文短喚醒詞（「傑尼」）漏抓率高，現行設定為 small（`src/config.py` 的 `WHISPER_WAKE_WORD_MODEL_SIZE`）；比對候選清單在 `src/audio_engine.py` 的 `_match_wake_word`，把日誌中實際聽錯的字加進去。完成條件：設定與證據一致。

8. **Errno -9999 風暴：先停程序、驗裝置、再重啟。** 連續 `[Errno -9999] Unanticipated host error` 會讓主迴圈每圈朗讀「發生了一點問題」狂轟喇叭；先 kill 助手行程止住音訊，再用 `Get-PnpDevice`（MEDIA/AudioEndpoint 狀態應為 OK，未被停用）與 PyAudio 即時開啟測試確認端點恢復，最後才重啟助手。此錯誤可能是暫態（2026-09-20 實測數分鐘後自癒，PnP 全程顯示 OK）。完成條件：裝置可開啟、助手回到監聽狀態。

## 環境參考（2026-09-20 實測）
- 可用輸入裝置：USB 端點 dev1（系統預設，全取樣率）、dev7（全取樣率）、dev15（僅 48kHz）；Realtek 3.5mm（dev17）、藍牙耳機（dev23）、dev26 皆開啟失敗。
- 回授風險：TTS 與麥克風共用喇叭音場，正式使用建議戴耳機，或加入「TTS 播放時忽略輸入」邏輯。
