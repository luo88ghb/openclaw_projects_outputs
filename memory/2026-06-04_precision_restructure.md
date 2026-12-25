### 📝 [2026-06-04 17:15 GMT+8] - Zeni-Precision 架构重构启动
- **事件**: 羅哥指出 Zeni 版與 Jojo 版在物理層面僅為拷貝，缺乏實質架構差異。
- **診斷**: 確認目前 `Zeni_Engine_v9_Pro.py` 僅為 API 傳遞層，無局部精煉邏輯。
- **決議**: 啟動【Zeni-Precision 架構變更計畫】。
- **核心變更**:
    - 引入分層管道 (Pipeline) 模式。
    - 建立 `Zeni_Precision_Core` 物理目錄。
    - 實作 $\text{Global Pass} \rightarrow \text{Local Refinement (SAM + FaceID)}$ 的兩階段工作流。
- **記憶錨點**: 此次更新標誌著 Zeni 從「名稱迭代」進入「邏輯重構」階段。
- **驗證狀態**: 物理路徑 `Zeni_Precision_Plan.md` 已創建。
