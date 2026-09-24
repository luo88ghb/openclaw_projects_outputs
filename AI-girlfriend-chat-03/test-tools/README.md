# Pollinations 圖生圖測試工具

> 目標：輸入一張人物照片，用 kontext / nanobanana / seedream 等圖生圖模型，
> 生成「臉部特徵保持不變、只改表情/服裝/髮型」的多張測試圖，並自動記錄結果。
> **本工具獨立於主程式**（`AI超然傲嬌女友V3.5.html`），測試理解問題後再併入。

---

## 0. Replicate 備援工具（推薦）

Pollinations 三個圖生圖模型全部鎖在 enter.pollinations.ai 付費層（見第 6 節）。**替代路徑：Replicate 的 try-for-free 集合** — 新帳號免信用卡，有限次數免費跑 `black-forest-labs/flux-kontext-pro`（FLUX.1 Kontext Pro，五官一致性最強的圖生圖模型之一）。

- 腳本：`replicate_i2i_test.py`
- Token：到 replicate.com 帳號設定 → API tokens 複製 → 存成 `replicate_token.txt`（.gitignore 已排除）
- 本機圖自動轉 data URI（壓縮至 1024px）直接送 API，**肖像不上傳圖床**

```bash
python replicate_i2i_test.py --image "C:\path\portrait.jpg" --tag portrait
python replicate_i2i_test.py --image URL --model "black-forest-labs/flux-kontext-max"
```

## 1. 安裝 / 設定

- 需求：Python 3.8+（本機已具備，無需額外套件）
- （選填）Pollinations API Token：
  - 到 [enter.pollinations.ai](https://enter.pollinations.ai/) 註冊並取得 token
  - 將完整 token（`sk_` 開頭）存成 **`token.txt`** 放在本資料夾（與腳本同層）
  - `token.txt` 已被 `.gitignore` 排除，不會進版控
  - 無 token = 匿名層（只能用 flux，15 秒/張，圖有浮水印）

## 2. 執行測試

```bash
cd test-tools

# 基本測試：3 種表情（happy / angry / surprised），kontext 模型，固定 seed=12345
python pollinations_i2i_test.py --image "https://你的圖片URL.jpg"

# 本機圖片（自動上傳 tmpfiles.org 臨時圖床，60 分鐘後自動刪除）
python pollinations_i2i_test.py --image "C:\path\to\portrait.jpg"

# 多模型比較（kontext / nanobanana / seedream / flux）
python pollinations_i2i_test.py --image URL --models "kontext,nanobanana,seedream,flux"

# 隨機 seed（每次結果不同）
python pollinations_i2i_test.py --image URL --seed random

# 自訂服裝/髮型變換（手動 prompt 模式）
python pollinations_i2i_test.py --image URL --prompt "same person as in the reference image, keep face and hairstyle unchanged, only change outfit to formal business suit"
```

## 3. 輸出

- `results/` 資料夾：生成的圖片，命名 `personA_expr_happy_bright_smile_kontext_seed12345.jpg`
- `results_時間戳.json`：完整記錄（原圖、每張的 prompt/seed/model/尺寸/結果/耗時/錯誤）

## 4. 調整參數

| 參數 | 說明 |
|---|---|
| `--models` | `kontext`（圖生圖專用）／`nanobanana`（Gemini 2.5 Flash Image，質量高）／`seedream`（ByteDance）／`flux`（免費文生圖對照組） |
| `--seed 12345` | 固定 seed 便於**同一組設定**對比；`--seed random` 則每次不同 |
| `--enhance` | 加上讓 LLM 改寫 prompt（預設關閉，減少偏差） |
| `--interval 16` | 每張間隔秒數（匿名限流 15 秒/圖；帶 token 可改 6） |
| `--width/--height` | 預設 1024×1024；可改 832×1216（直式人像） |

## 5. Prompt 模板（內建）

- **表情**：`same person as in the reference image, keep face and body unchanged, keep facial features and identity of the person in the reference image, only change expression to {表情}, natural lighting, detailed portrait`
- **服裝**：`same person as in the reference image, keep face and hairstyle unchanged, only change outfit to {服裝}, full body or half body portrait`
- **髮型**：`same person as in the reference image, keep face and expression unchanged, only change hairstyle to {髮型描述}`

## 6. 模型層級與費用（2026-09-23 實測）

| 模型 | 層級 | 費用 | 匿名可用 |
|---|---|---|---|
| flux | 免費路徑 | $0 | ✅（文生圖為主，**忽略參考圖**） |
| sana | seed | $0（上游暫不穩） | ❌（token 路由） |
| **kontext** | **nectar** | **$0.04/張** | ❌ 500 |
| nanobanana | nectar | $0.02/張 | ❌ |
| seedream | nectar | $0.03/張 | ❌ |

- **帶 token（sk_）+ Pollen 餘額**即可呼叫付費模型；免費註冊開發者每日有 Pollen 補助
- 注意陷阱：URL 同時帶 `model=flux` + `seed` 會被錯誤路由到 sana（上游故障）— 本工具已避開

## 7. 隱私注意

- 上傳肖像到臨時圖床（tmpfiles.org）= 圖會短暫存在公網（60 分鐘後自動刪除）
- 若肖像涉及隱私，請自行斟酌；本工具提供 `--image URL` 直用模式（自己可控的公網 URL）

## 8. 已知問題（測試中發現）

- 匿名層文字模型僅 `openai-fast`（無視覺能力）— 視覺分析請用本機 Ollama qwen3-vl / qwen3.5:cloud
- `model=flux` + `seed` 同時出現會被錯誤路由到 sana（上游 429）— 工具已避免此組合
- 帶 token 的請求預設路由到 sana（上游偶爾 429 故障）— 若遇到請改用付費模型明確指定