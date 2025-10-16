@echo off
chcp 65001 >nul
echo ========================================
echo  IMU 3D 姿態可視化系統
echo ========================================
echo.

REM 檢查 Python 是否安裝
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [錯誤] 找不到 Python！請先安裝 Python 3.8+
    pause
    exit /b 1
)

echo [1/3] 檢查依賴套件...
python -c "import customtkinter" 2>nul
if %errorlevel% neq 0 (
    echo [警告] 缺少依賴套件，正在安裝...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [錯誤] 安裝失敗！
        pause
        exit /b 1
    )
)

echo [2/3] 啟動程式...
echo.
python main.py

echo.
echo [3/3] 程式已結束
pause
