#!/bin/bash

echo "========================================"
echo " IMU 3D 姿態可視化系統"
echo "========================================"
echo ""

# 檢查 Python 是否安裝
if ! command -v python3 &> /dev/null; then
    echo "[錯誤] 找不到 Python！請先安裝 Python 3.8+"
    exit 1
fi

echo "[1/3] 檢查依賴套件..."
if ! python3 -c "import customtkinter" 2>/dev/null; then
    echo "[警告] 缺少依賴套件，正在安裝..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "[錯誤] 安裝失敗！"
        exit 1
    fi
fi

echo "[2/3] 啟動程式..."
echo ""
python3 main.py

echo ""
echo "[3/3] 程式已結束"
