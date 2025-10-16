# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 專案概述

這是一個 **Raspberry Pi Pico 2 W + MPU6050 IMU 的 AIoT 教學專案**，使用 1 kHz 取樣速度蒐集三軸加速度資料，透過 Edge Impulse 訓練 TinyML 模型，並在裝置端即時推論後透過 Wi-Fi/MQTT 上傳結果。

**硬體平台**：Raspberry Pi Pico 2 W (RP2350)
**感測器**：MPU6050 三軸加速度計 + 陀螺儀
**開發工具**：Arduino IDE 2.x 或 arduino-cli

## 編譯與上傳指令

### 使用 Arduino CLI

```bash
# 編譯草稿碼
arduino-cli compile --fqbn rp2040:rp2040:pico_w WifiConnector/WifiConnector.ino
arduino-cli compile --fqbn rp2040:rp2040:pico_w MPU6050Code/MPU6050Code.ino

# 上傳到開發板（替換 <COMx> 為實際序列埠）
arduino-cli upload --fqbn rp2040:rp2040:pico_w --port <COMx> WifiConnector/WifiConnector.ino
arduino-cli upload --fqbn rp2040:rp2040:pico_w --port <COMx> MPU6050Code/MPU6050Code.ino

# 安裝必要函式庫
arduino-cli lib install Button2 PubSubClient ArduinoJson
```

### 使用 Arduino IDE
1. 選擇開發板：`Raspberry Pi Pico W`
2. CPU 速度：`150 MHz`
3. Flash：`4 MB (default)`
4. 開啟對應的 `.ino` 草稿碼並點選上傳

## 程式碼架構

### 韌體模組規劃（依 README.md）

目前專案有三個主要韌體模組的規劃，但僅有測試程式碼：

1. **CollectData/** - 資料蒐集模組（尚未實作）
   - 按鈕選擇動作類別 (case0~case3)
   - 錄製 1 秒 IMU 資料到 SD 卡
   - 檔名格式：`caseX.sampleY.csv`
   - 需整合：MPU6050 讀取 + SD 卡寫入 + 按鈕控制 + RGB LED 狀態

2. **Inferencing/** - 推論模組（尚未實作）
   - 載入 Edge Impulse 匯出的推論函式
   - 即時分類並於序列埠顯示結果
   - 需整合：Edge Impulse Arduino 函式庫

3. **MQTTwithAI/** - AIoT 整合模組（尚未實作）
   - Wi-Fi 熱點配網功能
   - MQTT 發布推論結果
   - 即時推論與上傳
   - 需整合：Wi-Fi 管理 + MQTT 客戶端 + Edge Impulse 推論

### 現有測試程式碼

**WifiConnector/WifiConnector.ino** - Wi-Fi 配網管理器
- 功能：AP 模式配網 + STA 模式連線 + EEPROM 持久化 + Web 介面設定
- 熱點 SSID：`Pico2W-Config`（密碼：`12345678`）
- 配網 IP：`192.168.4.1`
- 重置方式：GP2 按鈕長按 3 秒
- 關鍵邏輯：
  - `loadConfig()` / `saveConfig()` - EEPROM 憑證管理
  - `connectWiFi()` - 自動重連（失敗 3 次回到配網模式）
  - `startConfigMode()` - 啟動 AP 熱點
  - `handleConnect()` - Web 表單處理

**MPU6050Code/MPU6050Code.ino** - MPU6050 感測器測試
- 功能：1 kHz 取樣讀取三軸加速度並輸出 CSV 格式
- I2C 介面：I2C1（GP14=SDA, GP15=SCL, 400kHz）
- 加速度範圍：±2g (16384 LSB/g)
- 輸出格式：`AccelX,AccelY,AccelZ`（適合 Arduino IDE 序列埠繪圖器）
- 關鍵邏輯：
  - `initMPU6050()` - 寫入暫存器初始化
  - `readAcceleration()` - 讀取 6 bytes 原始資料並轉換

## 硬體 GPIO 配置

依據 `docs/zh-TW/hardware-layout.md`：

| 模組 | 腳位 | 說明 |
|------|------|------|
| RGB LED | GP0/GP1/GP2 | 紅/綠/藍，需 330Ω 電阻 |
| 按鈕 | GP4/GP5 | BTN1 錄製 / BTN2 模式 |
| SD 卡 (SPI1) | GP9/10/11/12 | CS/SCK/MOSI/MISO |
| MPU6050 (I2C1) | GP14/GP15 | SDA/SCL，需 4.7kΩ 上拉 |

## Edge Impulse 整合流程

依據 `docs/zh-TW/edge-impulse-guide.md`：

1. **資料格式**（`docs/zh-TW/dataset-format.md`）
   - 檔名：`case<id>.sample<index>.csv`
   - 欄位：`time_ms,acc_x_g,acc_y_g,acc_z_g`
   - 要求：1000 筆/檔（1 秒），時間戳差值 <3ms

2. **訓練步驟**
   - 上傳 CSV → 設定 Impulse (1000ms window, 1000Hz)
   - 新增 Spectral Analysis 處理模組
   - 訓練 Classification (Keras) 模型
   - 建議準確率 >85%

3. **部署步驟**
   - 選擇 Arduino library 匯出
   - 啟用 Quantized (int8) 減少記憶體
   - 解壓並複製到 `lib/EdgeAI_inferencing/`
   - 重新編譯韌體

## 開發注意事項

### 硬體限制
- SD 卡連線長度 ≤20cm（確保 SPI 訊號品質）
- MPU6050 與 Wi-Fi 天線保持距離（避免干擾）
- 所有感測器共地（降低參考電位飄移）

### 軟體限制
- Wi-Fi 密碼限制：8-31 字元（EEPROM 緩衝區大小）
- EEPROM 配置：`struct WiFiConfig` 佔用 512 bytes
- I2C 速度：400kHz（平衡讀取速度與穩定性）
- 取樣時序：使用 `millis()` 間隔 1ms 達成 1kHz

### 資料品質要求
- 時間戳連續性：差值 >3ms 需重新錄製
- 標籤平衡：每個動作類別至少 20 個樣本
- 多樣性：不同受測者、不同時間點錄製

## 函式庫依賴

- **WiFi.h** - Pico W 內建 Wi-Fi 支援
- **WebServer.h** - HTTP 伺服器（配網介面）
- **EEPROM.h** - 非揮發性儲存
- **Wire.h** - I2C 通訊（MPU6050）
- **Button2** - 按鈕處理（需安裝）
- **PubSubClient** - MQTT 客戶端（需安裝）
- **ArduinoJson** - JSON 解析（需安裝）
- **Edge Impulse Arduino Library** - TinyML 推論（從 Edge Impulse 匯出）

## 文件索引

- 繁體中文文件：`docs/zh-TW/`
  - `pico2w-wifi-guide.md` - Wi-Fi 模組詳細說明
  - `hardware-layout.md` - GPIO 對應表
  - `dataset-format.md` - CSV 格式規範
  - `edge-impulse-guide.md` - 模型訓練流程

- 英文文件：`docs/en/`（對應的英文版本）

- Edge Impulse 課程：`docs/EdgeImpulseCourse/`（四個模組的教材）
