"""
測試安裝環境是否正確
"""

import sys

def test_imports():
    """測試所有必要的套件是否已安裝"""
    print("=" * 50)
    print("  IMU 3D 姿態可視化系統 - 環境測試")
    print("=" * 50)
    print()

    packages = [
        ("customtkinter", "customtkinter"),
        ("pyserial", "serial"),
        ("numpy", "numpy"),
        ("PyOpenGL", "OpenGL.GL"),
        ("PyOpenGL-accelerate", "OpenGL.accelerate"),
        ("pyopengltk", "pyopengltk"),
        ("numpy-stl", "stl"),
        ("scipy", "scipy")
    ]

    all_ok = True
    failed_packages = []

    for package_name, import_name in packages:
        try:
            __import__(import_name)
            print(f"✓ {package_name:25} 已安裝")
        except ImportError:
            print(f"✗ {package_name:25} 未安裝")
            all_ok = False
            failed_packages.append(package_name)

    print()
    print("-" * 50)

    if all_ok:
        print("✓ 所有套件已正確安裝！")
        print()
        print("你可以執行以下指令啟動程式：")
        print("  python main.py")
        print()
        print("或使用快捷腳本：")
        print("  Windows: run.bat")
        print("  Linux/Mac: ./run.sh")
        return 0
    else:
        print("✗ 有套件未安裝，請執行以下指令：")
        print()
        print("  pip install -r requirements.txt")
        print()
        print("缺少的套件：")
        for pkg in failed_packages:
            print(f"  - {pkg}")
        return 1


def test_serial_ports():
    """測試串口功能"""
    print()
    print("=" * 50)
    print("  串口測試")
    print("=" * 50)
    print()

    try:
        import serial.tools.list_ports
        ports = list(serial.tools.list_ports.comports())

        if ports:
            print(f"找到 {len(ports)} 個串口：")
            for port in ports:
                print(f"  - {port.device}")
                print(f"    描述: {port.description}")
                print(f"    硬體 ID: {port.hwid}")
                print()
        else:
            print("未找到可用的串口")
            print("請確認：")
            print("  1. Arduino/Pico 已連接到電腦")
            print("  2. 驅動程式已正確安裝")
            print()

    except ImportError:
        print("✗ pyserial 未安裝，無法測試串口")
        return 1

    return 0


def test_opengl():
    """測試 OpenGL 功能"""
    print("=" * 50)
    print("  OpenGL 測試")
    print("=" * 50)
    print()

    try:
        from OpenGL.GL import glGetString, GL_VERSION, GL_VENDOR, GL_RENDERER

        # 注意：這需要 OpenGL 上下文，所以可能會失敗
        print("OpenGL 已安裝")
        print("注意：完整的 OpenGL 測試需要圖形介面")
        print()

    except ImportError:
        print("✗ PyOpenGL 未安裝")
        return 1
    except Exception as e:
        print("OpenGL 已安裝（無法取得版本資訊，這是正常的）")
        print()

    return 0


def main():
    """主測試函數"""
    result = test_imports()

    if result == 0:
        test_serial_ports()
        test_opengl()

    print("=" * 50)
    print()

    return result


if __name__ == "__main__":
    sys.exit(main())
