"""
串口數據讀取器 - 讀取 MPU6050 的 IMU 數據
"""

import serial
import serial.tools.list_ports
import threading
import time
from typing import Callable, Optional, List, Tuple
import queue


class SerialReader:
    """串口數據讀取器"""

    def __init__(self, callback: Optional[Callable] = None):
        """
        初始化串口讀取器

        Args:
            callback: 數據回調函數 callback(acc_x, acc_y, acc_z, gyro_x, gyro_y, gyro_z)
        """
        self.serial_port: Optional[serial.Serial] = None
        self.is_connected = False
        self.is_running = False
        self.read_thread: Optional[threading.Thread] = None
        self.callback = callback

        # 數據佇列（用於非阻塞讀取）
        self.data_queue = queue.Queue(maxsize=100)

        # 統計資訊
        self.packet_count = 0
        self.error_count = 0
        self.last_data_time = 0

    @staticmethod
    def list_ports() -> List[str]:
        """列出所有可用的串口"""
        ports = serial.tools.list_ports.comports()
        return [port.device for port in ports]

    def connect(self, port: str, baudrate: int = 115200, timeout: float = 1.0) -> bool:
        """
        連接串口

        Args:
            port: 串口名稱（例如 "COM3" 或 "/dev/ttyUSB0"）
            baudrate: 波特率
            timeout: 讀取超時（秒）

        Returns:
            是否連接成功
        """
        try:
            if self.is_connected:
                self.disconnect()

            self.serial_port = serial.Serial(
                port=port,
                baudrate=baudrate,
                timeout=timeout,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )

            # 清空緩衝區
            self.serial_port.reset_input_buffer()
            self.serial_port.reset_output_buffer()

            # 等待 Arduino 初始化
            time.sleep(2.0)

            # 讀取初始化訊息（跳過前幾行）
            for _ in range(5):
                try:
                    line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    print(f"初始化訊息: {line}")
                except:
                    pass

            self.is_connected = True
            self.packet_count = 0
            self.error_count = 0

            # 啟動讀取執行緒
            self.is_running = True
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()

            print(f"成功連接到 {port} (波特率: {baudrate})")
            return True

        except serial.SerialException as e:
            print(f"串口連接失敗: {e}")
            self.is_connected = False
            return False
        except Exception as e:
            print(f"未知錯誤: {e}")
            self.is_connected = False
            return False

    def disconnect(self):
        """斷開串口連接"""
        self.is_running = False

        if self.read_thread and self.read_thread.is_alive():
            self.read_thread.join(timeout=2.0)

        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()

        self.is_connected = False
        print("串口已斷開")

    def _read_loop(self):
        """讀取執行緒主循環"""
        while self.is_running and self.serial_port and self.serial_port.is_open:
            try:
                # 讀取一行數據
                line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()

                if not line:
                    continue

                # 解析數據
                data = self._parse_line(line)

                if data:
                    self.packet_count += 1
                    self.last_data_time = time.time()

                    # 加入佇列
                    try:
                        self.data_queue.put_nowait(data)
                    except queue.Full:
                        # 佇列滿了，丟棄最舊的數據
                        try:
                            self.data_queue.get_nowait()
                            self.data_queue.put_nowait(data)
                        except:
                            pass

                    # 呼叫回調函數
                    if self.callback:
                        self.callback(*data)

            except serial.SerialException:
                print("串口讀取錯誤")
                self.error_count += 1
                break
            except Exception as e:
                self.error_count += 1
                if self.error_count < 10:  # 只顯示前 10 個錯誤
                    print(f"數據解析錯誤: {e}")

        self.is_running = False

    def _parse_line(self, line: str) -> Optional[Tuple[float, float, float, float, float, float]]:
        """
        解析一行數據

        格式：AccX,AccY,AccZ,GyroX,GyroY,GyroZ

        Returns:
            (acc_x, acc_y, acc_z, gyro_x, gyro_y, gyro_z) 或 None
        """
        try:
            # 跳過非數據行（標題行、調試訊息等）
            if any(keyword in line for keyword in ['MPU6050', 'Accel', 'Gyro', 'initialized', 'sampling']):
                return None

            # 分割 CSV
            parts = line.split(',')
            if len(parts) != 6:
                return None

            # 轉換為浮點數
            acc_x = float(parts[0])
            acc_y = float(parts[1])
            acc_z = float(parts[2])
            gyro_x = float(parts[3])
            gyro_y = float(parts[4])
            gyro_z = float(parts[5])

            return (acc_x, acc_y, acc_z, gyro_x, gyro_y, gyro_z)

        except (ValueError, IndexError):
            return None

    def get_data(self) -> Optional[Tuple[float, float, float, float, float, float]]:
        """
        非阻塞獲取最新數據

        Returns:
            (acc_x, acc_y, acc_z, gyro_x, gyro_y, gyro_z) 或 None
        """
        try:
            return self.data_queue.get_nowait()
        except queue.Empty:
            return None

    def get_stats(self) -> dict:
        """獲取統計資訊"""
        data_rate = 0.0
        if self.packet_count > 0 and self.last_data_time > 0:
            elapsed = time.time() - (self.last_data_time - self.packet_count * 0.001)
            if elapsed > 0:
                data_rate = self.packet_count / elapsed

        return {
            'connected': self.is_connected,
            'running': self.is_running,
            'packets': self.packet_count,
            'errors': self.error_count,
            'data_rate': data_rate,
            'queue_size': self.data_queue.qsize()
        }


# 測試程式
if __name__ == "__main__":
    def print_data(acc_x, acc_y, acc_z, gyro_x, gyro_y, gyro_z):
        print(f"Acc: [{acc_x:6.3f}, {acc_y:6.3f}, {acc_z:6.3f}]  "
              f"Gyro: [{gyro_x:7.2f}, {gyro_y:7.2f}, {gyro_z:7.2f}]")

    # 列出可用串口
    print("可用串口:")
    for port in SerialReader.list_ports():
        print(f"  - {port}")

    # 連接串口（請修改為你的串口）
    reader = SerialReader(callback=print_data)
    if reader.connect("COM3", baudrate=115200):
        try:
            print("讀取數據中... (按 Ctrl+C 停止)")
            while True:
                time.sleep(1)
                stats = reader.get_stats()
                print(f"統計: {stats['packets']} packets, {stats['errors']} errors, "
                      f"{stats['data_rate']:.1f} Hz")
        except KeyboardInterrupt:
            print("\n停止讀取")
        finally:
            reader.disconnect()
