# 🚀 需要執行的命令

## 📍 當前狀態
您在 Ubuntu VirtualBox VM 中：`zeniclaw@zeniclaw-VirtualBox`

## ✅ 已完成
- 目錄結構已建立：`/workspace/scripts/vm-deploy`, `/workspace/docker`, `/workspace/models`
- 設置腳本已建立：`01-base-system-setup.sh`

## 🎯 執行步驟

### 步驟 1: 設定腳本執行權限
```bash
chmod +x /workspace/scripts/vm-deploy/01-base-system-setup.sh
```

### 步驟 2: 執行基礎系統設置
```bash
bash /workspace/scripts/vm-deploy/01-base-system-setup.sh
```

### 步驟 3: 等待腳本執行完畢

腳本會執行以下項目：
- ✅ 系統更新與優化
- ✅ Docker 安裝與配置
- ✅ Nginx Web Server 設置
- ✅ UFW 防火牆配置
- ✅ Python 3.10+ 環境
- ✅ FastAPI + Playwright
- ✅ Docker Compose 主文件

### 步驟 4: 檢查狀態
```bash
docker ps
/workspace/scripts/check-status.sh
```

### 步驟 5: 啟動所有容器
```bash
cd /workspace/docker
docker compose up -d
```

### 步驟 6: 驗證服務
- 訪問 Web UI: `http://localhost:80`
- 訪問 Gateway: `http://localhost:50123`
- 檢查 Ollama: `ollama pull qwen3.5:9b`

## ⏱️ 預計執行時間
大約需要 10-20 分鐘（包括下載套件和 Docker 影像）

## 💡 提示
- 請使用 `sudo` 權限執行腳本
- 建議連接網路讓腳本自動下載所有必需的套件
- 執行期間請不要關閉終端機
