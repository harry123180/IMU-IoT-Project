# IMU 3D 姿態可視化系統

使用 MPU6050 IMU 傳感器數據驅動 3D 模型姿態的即時可視化系統。

## 功能特色

- ✅ **6 自由度控制**：3 軸旋轉（Roll, Pitch, Yaw）+ 3 軸位移（X, Y, Z）
- ✅ **即時姿態融合**：互補濾波 / Madgwick 算法融合加速度計和陀螺儀數據
- ✅ **智慧位移計算**：去重力加速度、死區過濾、速度衰減，避免漂移
- ✅ **3D 模型渲染**：支援 STL 和 OBJ 格式
- ✅ **串口通訊**：自動讀取 MPU6050 數據（波特率 115200，1kHz 採樣）
- ✅ **互動介面**：customtkinter 現代化 GUI，滑鼠控制視角
- ✅ **即時統計**：顯示數據速率、封包數、姿態角、位移

## 系統需求

- Python 3.8+
- Windows / Linux / macOS
- MPU6050 連接到 Arduino/Pico（串口輸出）

## 安裝步驟

### 1. 安裝 Python 依賴套件

```bash
cd IMU_Visualizer
pip install -r requirements.txt
```

### 2. 驗證安裝

```bash
python -c "import customtkinter; import OpenGL; print('安裝成功')"
```

## 使用方法

### 1. 啟動程式

```bash
python main.py
```

### 2. 連接 IMU

1. 將 MPU6050 連接到電腦（透過 Arduino/Pico）
2. 在 GUI 中選擇正確的串口（例如 COM3）
3. 點擊「連接」按鈕
4. 觀察姿態角數據和 3D 視圖

### 3. 載入 3D 模型（可選）

1. 點擊「載入模型 (STL/OBJ)」
2. 選擇你的 3D 模型檔案
3. 模型會根據 IMU 姿態即時旋轉

### 4. 控制操作

- **滑鼠左鍵拖曳**：手動旋轉視角
- **滑鼠滾輪**：縮放視圖
- **暫停按鈕**：凍結姿態與位移更新
- **重置姿態**：歸零姿態角（保留位移）
- **重置位移**：歸零位移（保留姿態）
- **重置視角**：回到預設相機位置

### 5. 移動 3D 模型

**左右移動（X 軸）**：沿 X 軸方向搖動 IMU
**前後移動（Y 軸）**：沿 Y 軸方向搖動 IMU
**上下移動（Z 軸）**：沿 Z 軸方向搖動 IMU

位移是透過對加速度進行積分計算得出，內建防漂移機制（死區 + 速度衰減）。

## 檔案結構

```
IMU_Visualizer/
├── main.py              # 主程式（GUI）
├── imu_filter.py        # IMU 姿態融合算法
├── model_renderer.py    # 3D 模型渲染器
├── serial_reader.py     # 串口數據讀取
├── requirements.txt     # Python 依賴
└── README.md            # 本說明文件
```

## MPU6050 數據格式

程式預期的串口數據格式（CSV）：

```
AccelX,AccelY,AccelZ,GyroX,GyroY,GyroZ
0.012,-0.034,0.998,1.23,-0.45,0.12
0.015,-0.032,0.999,1.25,-0.43,0.15
...
```

- 加速度單位：g（重力加速度）
- 陀螺儀單位：°/s（角速度）
- 採樣率：1000 Hz（每 1ms 一筆）

## 姿態融合算法

### 互補濾波器（預設）

```python
filter = ComplementaryFilter(alpha=0.98, dt=0.001)
```

- **alpha**: 0.95-0.99（越大越信任陀螺儀）
- **dt**: 採樣週期（秒）

### Madgwick 濾波器（進階）

```python
from imu_filter import MadgwickFilter
filter = MadgwickFilter(beta=0.1, sample_freq=1000.0)
```

- **beta**: 0.01-0.5（濾波器增益）
- **sample_freq**: 採樣頻率（Hz）

修改 `main.py` 第 129 行切換算法。

## 座標系說明

### MPU6050 座標系

```
     Z↑
     |
     |___Y
    /
   X
```

### 歐拉角定義

- **Roll (橫滾)**：繞 X 軸旋轉
- **Pitch (俯仰)**：繞 Y 軸旋轉
- **Yaw (偏航)**：繞 Z 軸旋轉

## 疑難排解

### 1. 找不到串口

**解決方法**：
- 確認 Arduino/Pico 已連接
- Windows：檢查「裝置管理員」
- Linux：執行 `ls /dev/ttyUSB*` 或 `ls /dev/ttyACM*`
- 點擊 GUI 的「🔄」按鈕重新掃描

### 2. 數據速率不穩定

**解決方法**：
- 確認 MPU6050 韌體設定為 1kHz 採樣
- 檢查串口緩衝區是否溢位
- 降低輸出頻率（修改 Arduino 代碼）

### 3. OpenGL 錯誤

**解決方法**：
```bash
# 重新安裝 OpenGL
pip uninstall PyOpenGL PyOpenGL-accelerate
pip install PyOpenGL PyOpenGL-accelerate
```

### 4. customtkinter 主題問題

**解決方法**：
```python
# 在 main.py 中修改主題
ctk.set_appearance_mode("light")  # 或 "dark" / "system"
```

### 5. 姿態漂移

**解決方法**：
- 校準 MPU6050（靜止狀態）
- 調整互補濾波器 alpha 值
- 使用 Madgwick 濾波器

### 6. 位移漂移嚴重

**解決方法**：
- 增加死區：`deadzone=0.10`（過濾小噪音）
- 增加衰減：`decay=0.90`（更快停止）
- 點擊「重置位移」按鈕歸零
- 確保 IMU 靜止時輸出穩定

**原因說明**：
位移是透過加速度二次積分計算，任何微小誤差都會累積。內建的死區和衰減機制可以緩解，但無法完全消除。若需要精確位移追蹤，建議搭配視覺定位或其他傳感器。

## 效能優化

### 高採樣率設定

```python
# imu_filter.py
filter = ComplementaryFilter(alpha=0.98, dt=0.001)  # 1kHz

# main.py 第 337 行
time.sleep(0.001)  # 1ms 更新週期
```

### 低延遲模式

```python
# serial_reader.py 第 29 行
self.data_queue = queue.Queue(maxsize=10)  # 減少佇列大小
```

## 進階功能

### 1. 調整位移靈敏度

修改 `main.py` 第 79 行：

```python
# 參數說明
self.filter = ComplementaryFilter(
    alpha=0.98,          # 姿態濾波係數（0.95-0.99）
    dt=0.001,            # 採樣週期（1kHz = 0.001s）
    enable_translation=True,  # 啟用位移計算
    deadzone=0.05,       # 加速度死區（g），調小更靈敏，調大更穩定
    decay=0.95           # 速度衰減（0-1），調小減速更快，減少漂移
)
```

**建議設定**：
- 靈敏模式：`deadzone=0.03, decay=0.90`（快速反應，但容易漂移）
- 穩定模式：`deadzone=0.10, decay=0.98`（穩定但反應慢）
- 預設模式：`deadzone=0.05, decay=0.95`（平衡）

### 2. 停用位移功能

修改 `main.py` 第 79 行：

```python
self.filter = ComplementaryFilter(
    alpha=0.98,
    dt=0.001,
    enable_translation=False  # 停用位移，只有旋轉
)
```

### 3. 切換濾波器

修改 `main.py` 第 79 行：

```python
# 使用 Madgwick 濾波器
self.filter = MadgwickFilter(beta=0.1, sample_freq=1000.0)
```

### 4. 調整顯示更新頻率

修改 `main.py` 第 453 行：

```python
time.sleep(0.05)  # 20 Hz（降低可減少 CPU 使用率）
```

### 5. 記錄數據

在 `serial_reader.py` 的 `_read_loop()` 中加入：

```python
with open('imu_data.csv', 'a') as f:
    f.write(f"{acc_x},{acc_y},{acc_z},{gyro_x},{gyro_y},{gyro_z}\n")
```

## 授權

本專案為教學用途，基於 MIT License。

## 相關資源

- [MPU6050 數據手冊](https://invensense.tdk.com/products/motion-tracking/6-axis/mpu-6050/)
- [OpenGL 教學](https://www.opengl.org/)
- [customtkinter 文件](https://github.com/TomSchimansky/CustomTkinter)
- [互補濾波器原理](https://en.wikipedia.org/wiki/Complementary_filter)
- [Madgwick 濾波器論文](https://x-io.co.uk/open-source-imu-and-ahrs-algorithms/)

## 貢獻

歡迎提交 Issue 或 Pull Request！

## 支援

如有問題請提交 Issue 或聯繫專案維護者。
