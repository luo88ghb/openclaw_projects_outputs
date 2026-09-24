---
name: "webapp-surgical-edit"
description: "改大型單檔 HTML/JS、edit 遇 *** 遮蔽字元失敗、bat 中文亂碼時使用；產出 marker 式 PowerShell 手術腳本與驗證流程。"
---

# Webapp Surgical Edit (大型單檔網頁應用手術編輯)

對單檔 HTML/JS 網頁應用（SPA）做大範圍結構修改：整段移除/替換服務函式、UI 區塊、設定物件與事件監聽器，並完成驗證。適用 Windows + PowerShell 環境。

## Steps

1. **通讀並建立操作清單**。用 `read` 分段讀完目標檔案，列出每個要改的區域（UI 區塊、config 物件、service 函式、監聽器），並為每個操作記下唯一錨點字串（註解、id、const 名稱）。
   - 完成準則：有一份「刪除/替換/插入」操作清單，每項帶唯一 marker。

2. **辨識遮蔽字元與模糊行**。若 `read` 輸出在要編輯的行出現 `***`（OpenClaw 對金鑰樣式字串的遮蔽，如 `Bearer ${...}`、`?key=...`），或區塊內有無法確認內容的空白行，該區域禁止用 `edit` 的 oldText 精準替換，標記為手術區。
   - 完成準則：每個區域標註 `edit`（乾淨文本）或 `surgery`（遮蔽/大區塊）。

3. **寫一個 marker 式 PowerShell 手術腳本**處理所有手術區塊：
   - 用 `List[string]` 載入檔案行；`Find` 函式以字串 Contains 搜尋 marker（動態定位，不依賴固定行號）。
   - 替換區塊：`Find(start)` 到 `Find(endMarker, start+1)` 刪除後插入新內容；單純刪除：`RemoveRange($s, ($e-1) - $s)` 保留 marker 前的單一空行。
   - 腳本以 `write` 存成 .ps1，執行前先補 UTF-8 BOM：`[IO.File]::WriteAllText($s, [IO.File]::ReadAllText($s,[Text.Encoding]::UTF8), (New-Object Text.UTF8Encoding $true))`（PowerShell 5.1 讀無 BOM UTF-8 會把中文當 ANSI，marker 永遠找不到）。
   - 檔案寫回放在腳本最後一步；任何 marker 找不到就 throw，不會產生部分寫入。
   - 每個操作後輸出 OK 行；執行後逐一核對，並掃描被移除識別字的殘留數。
   - 完成準則：腳本執行輸出全部 OK 且殘留掃描為零。

4. **驗證後才回報**：
   - 掃描所有被移除的識別字，預期 0 處（刻意保留的說明註解除外）。
   - 抽出主 `<script>...</script>` 內容存暫存檔，跑 `node --check` 驗證語法。
   - 對照每個 `getElementById('x')` 是否都有對應 `id="x"` 元素，防止刪除後留下壞引用。
   - 有本地伺服器的專案：啟動後驗證靜態頁 200、資源檔 200、代理端點轉發（未帶金鑰時收到上游 401 即代表通路完整）。
   - 測試伺服器連接埠衛生（每次冒煙測試必做，勿靠事後診斷）：測前先 `netstat -ano | Select-String ":PORT.*LISTENING"` 確認無殘留監聽，有則 `Stop-Process -Id <pid> -Force` 清除；測試腳本 terminate() 後必須 `proc.wait()`（Windows 非同步，殘留舊程序會讓新代碼的請求誤判 404/500，2026-09-23 曾連續兩次復發）。
   - 完成準則：全部檢查輸出 OK。

5. **啟動腳本編碼規範**：.bat 檔用純 ASCII（英文訊息）。實測證明：含中文的 bat 在 cp950 (Big5) 系統即使 UTF-8+BOM+chcp 65001 仍會解析錯位（中文 echo 文字被當命令執行、行被切斷成碎片）；中文橫幅交由 python 腳本印（console 輸出不受 cmd 編碼影響）。bat 開頭必加 `cd /d "%~dp0"`（以系統管理員執行時 cwd 是 System32，否則找不到專案檔）；bat 內字面 `%` 要寫 `%%`，URL 中中文檔名用百分號編碼（如 `AI%%E8%%B6%%85...`）。bat 驗證：全檔非 ASCII 位元組數為 0、網址展開後解碼等於目標檔名，並做 dry-run（把 start/python/npx 行換成 echo、輸入導向 NUL）確認控制流程與 `goto` 標籤存在。新增 .py 檔用 `ast.parse` 驗證語法，且驗證輸出只用 ASCII，避免 cp950 console 印出 emoji/中文失敗。
   - 完成準則：bat 純 ASCII 且 dry-run 流程輸出乾淨，server 語法檢查通過。

## Reference

- 腳本骨架：marker `Find` + `RemoveRange` + `InsertRange`；here-string 用單引號版 `@'...'@` 保持 `${...}` 與反引號為字面值；插入區塊結尾補一行空字串，維持與下一個 marker 的空行分隔。
- 涉及 localStorage 設定結構的修改：加設定版本號（如 configVersion），載入時偵測舊版自動遷移，並保留使用者已填寫的金鑰欄位。
- 未來在腳本或工具結果中看到 `***`：視為遮蔽，勿當成原始碼內容使用。

- 涉及 localStorage 設定結構的修改：加設定版本號（如 configVersion），載入時偵測舊版自動遷移，並保留使用者已填寫的金鑰欄位。
- 本地伺服器冒煙測試的殘留程序陷阱：測試腳本 `proc.terminate()` 在 Windows 是非同步，必須補 `proc.wait()`，否則舊測試 server 可能殘留佔住連接埠；之後新代碼的請求會撞上殘留舊程序，得到莫名 404/500 誤判。診斷：`netstat -ano | Select-String ":PORT.*LISTENING"` 找 PID，`Get-Process -Id <pid>` 確認是殘留測試程序後 `Stop-Process -Id <pid> -Force` 清除再重測（2026-09-23 實例：殘留約 10 小時的舊 server 讓新代理端點誤判 404，浪費兩輪測試才定位）。
- 批次替換多檔後的 BOM 回歸：用 PowerShell 迴圈批次寫回 bat（如 `UTF8Encoding ($file -like '*.bat')`）會誤把 BOM 加回純 ASCII bat，cmd 亂碼風險重現。純 ASCII bat 一律 `UTF8Encoding $false` 寫回，寫回後重驗非 ASCII 位元組數為 0。
- 批次 edit 是原子性：多筆 edits 中任何一個 oldText 不匹配 → 整批全部不套用（status error）。撰寫前先用 grep/Select-String 核對每個 oldText 在檔案中的實際內容（勿憑記憶拼寫，如把 `APP_CONFIG.pollinationsToken` 誤寫成 read 輸出中的遮蔽樣式）；失敗後先掃描目標識別字確認沒有部分套用，再用正確文本整批重跑。
- 上游 API 不透明錯誤診斷協定：代理轉發的第三方 API 回 500/403 等不透明狀態碼時，勿只憑狀態碼猜測。① 繞過代理直連上游重現同一請求，逐項隔離變因：token 有效性（換無效/空白 token 對照——部分服務根本不驗 token，如 Pollinations 圖片端對無效 token 一律 200）、prompt 內容與長度；② 上游皆正常 → 問題在特定內容或暫時性錯誤；③ 客戶端必須讀取並顯示上游錯誤內文（代理端已轉發 body，前端 catch 中 `resp.text()` 拼進 Error），並加匿名直連備援保功能不中斷（2026-09-23 實例：影像代理 500 靠三組重現測試排除 token/長度因素，錯誤內文為定位根因的關鍵）。
- 順序式 Insert($i+k) 手術的兩個結構陷阱：① 被替換行（如函式內的 return 行）後面原本的結構收尾 `    },` 在插入完成後會殘留成孤兒重複，把函式斷成兩半——收尾行必須納入插入序列或明確刪除；② 「在 anchor 前插入」用固定位移（Insert($s-2, block)）會落進 anchor 上一個函式體內——區塊含 await 而宿主非 async 即語法錯誤（await is only valid in async functions）。預防：插入點一律用 anchor 行本身定位（Insert($s, block)），位移定位後必跑 node --check；抓到錯後勿手改行號，用 marker 重定位修復（GetRange 取出誤插區塊 → RemoveRange → 找宿主收尾 `};` 後 InsertRange），再重驗（2026-09-24 實例：callGemini 插入產生孤兒 `},`、Gemini 生圖分支誤入 finishImg 箭頭函式內部，兩者皆由 node --check 即時抓到、marker 重定位一次搬正）。
- 大區塊整函式重寫（如把 finishImg 改成左右佈局加按鈕）在 CRLF 檔案上 edit 工具的長段 oldText 可能匹配失敗（錯誤訊息傾印全檔並顯示 \r\n）→ 改 marker 腳本，且收尾 `};` 的搜尋用**逐行 `-eq` 全等比對**（FindExact）：區塊內縮排更深的內層收尾（12 空白的 `            };`）以 Contains 會被誤當 8 空白的 `        };` 子串先命中，全等比對才能精準定位外層函式收尾（2026-09-24 實例：finishImg 重寫 edit 失敗，marker 腳本 FindExact 一次到位）。
- **遮蔽字元「寫回陷阱」**：重建含金鑰樣式的程式行（如 API key 拼接）時，若把 read 輸出中的 `***` 直接複製進 newText（如寫成 `?key=*** + encodeURIComponent(gKey)`），會把遮蔽符號寫進真實代碼，node --check 報 Unexpected identifier/模板未閉合。正確修復：marker 腳本對含 `***` 的目標行做 `.Replace()`，以模板反引號先閉合、再單引號字串拼接 key 的方式重建真實語法（如 `` 'generateContent' + $bt + " + '?key=' + encodeURIComponent(gKey)" ``，`$bt = [char]96`），寫回後必跑 node --check 並 grep 檔內 `***` 殘留確認歸零。**修復腳本勿重跑第二輪**：第二輪會命中下一個同型行造成二次誤傷（2026-09-24 實例：修復腳本誤跑兩輪，把 ImageService 的 gResp fetch 行也改壞，需二次還原）。
