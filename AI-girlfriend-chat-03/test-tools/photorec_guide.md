# 🛠️ PhotoRec GUI 操作步驟（磁碟救援）

> 目標：掃描 C 槽（Acer SSD），恢復已刪的 PNG/JPG 測試圖片到 E:\photorec_recovery\

## 步驟

1. 雙擊 `qphotorec_win.exe`（與 photorec_win.exe 同資料夾）
2. 接受 UAC（是）
3. 選磁碟：**PhysicalDrive1 - Acer SSD 2TB**（C: 所在）
4. File System type: **Other**
5. 點 **File Formats** → Reset → 只勾 **jpg** + **png** → OK
6. Destination → 瀏覽到 **E:\photorec_recovery**
7. 點 **File Formats** → 確認只勾 jpg + png → **Search**

掃描約 1~2 小時，完成後告訴我，我整理恢復的檔案。

## 備註

- qphotorec GUI 有限制檔案類型的選項（Formats 按鈕）— 只勾 jpg/png 減少雜訊
- 掃描過程可最小化，不影響其他使用