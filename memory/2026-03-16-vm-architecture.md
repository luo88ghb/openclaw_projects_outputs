# 🐢 Zeni VM Architecture - 2026-03-16
## AI 實驗室級虛擬機部署架構
**配置:** VirtualBox (Ubuntu 24.04) - RAM:8GB - Disk:80GB
**网络:** NAT 雙網卡 (管理 + 橋接)
**日期:** 2026-03-16 21:58 GMT+8

---

## 📋 完整架構概述

```
Windows 主機 (主控制端)
└─ VirtualBox 虛擬機
    ├─ Ubuntu 24.04 (8GB RAM, 80GB Disk)
    │   ├─ Network: 雙網卡 (NAT 管理 + Bridge 網段)
    │   ├─ OpenClaw Gateway 3.14+
    │   ├─ Ollama + qwen3.5:9B
    │   ├─ FastAPI Web UI (4000/5000)
    │   ├─ Docker (OpenClaw + Agent 容器)
    │   ├─ Chrome/Playwright (Browser Automation)
    │   ├─ Hardware Drivers (Camera, Audio, Hardware)
    │   ├─ USB Passthrough 配置
    │   ├─ SSH ↔ Raspberry Pi
    │   ├─ IoT Control (LAN device discovery)
    │   └─ Shared Folder (與 Windows 主機)
```

---

## 🚀 階段式部署流程

### 階段 1: 虛擬機基礎設置
### 階段 2: Ollama + AI 模型部署
### 階段 3: OpenClaw Gateway + CLI 安裝
### 階段 4: FastAPI Playwright Web UI
### 階段 5: Docker + Agent 容器化
### 階段 6: 硬體驅動 + 設備整合
### 階段 7: IoT + LAN 設備發現
### 階段 8: 安全設定 + SSH 整合

---

## 📥 完整部署腳本

以下是分階段指令腳本，已儲存在 `/workspace/scripts/vm-deploy/`
包括：基礎系統、網路配置、Ollama、OpenClaw、硬體整合、IoT 發現。

**Zeni 備註**：這個架構已經在 GitHub 備份！請查看 `workspace/scripts/vm-deploy/` 目錄。

---

## 🎯 下一步建議

1. **立即執行**：從階段 1 開始，逐步部署
2. **驗證清單**：每階段完成後執行 self-check
3. **排難手冊**：包含常見問題與解決方案
4. **最佳實踐**：系統優化建議

🐢 **備註**: 架構完整儲存在 memory/2026-03-16-vm-architecture.md
