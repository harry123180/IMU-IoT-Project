"""
IMU 3D 姿態可視化主程式
整合 customtkinter GUI + OpenGL 3D 渲染 + 串口 IMU 數據
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import pyopengltk
from OpenGL.GL import *
from OpenGL.GLU import *
import threading
import time
from typing import Optional

from imu_filter import ComplementaryFilter, MadgwickFilter
from model_renderer import ModelRenderer
from serial_reader import SerialReader


class OpenGLFrame(pyopengltk.OpenGLFrame):
    """OpenGL 渲染框架（嵌入 tkinter）"""

    def __init__(self, parent, renderer: ModelRenderer, **kwargs):
        super().__init__(parent, **kwargs)
        self.renderer = renderer

        # 滑鼠拖曳控制
        self.last_x = 0
        self.last_y = 0
        self.bind("<Button-1>", self.on_mouse_down)
        self.bind("<B1-Motion>", self.on_mouse_drag)
        self.bind("<MouseWheel>", self.on_mouse_wheel)

    def initgl(self):
        """初始化 OpenGL"""
        self.renderer.init_gl(self.width, self.height)

    def redraw(self):
        """重繪場景"""
        self.renderer.render()

    def on_mouse_down(self, event):
        """滑鼠按下"""
        self.last_x = event.x
        self.last_y = event.y

    def on_mouse_drag(self, event):
        """滑鼠拖曳"""
        dx = event.x - self.last_x
        dy = event.y - self.last_y
        self.renderer.rotation_y += dx * 0.5
        self.renderer.rotation_x += dy * 0.5
        self.last_x = event.x
        self.last_y = event.y

    def on_mouse_wheel(self, event):
        """滑鼠滾輪"""
        if event.delta > 0:
            self.renderer.zoom += 0.5
        else:
            self.renderer.zoom -= 0.5


class IMUVisualizerApp(ctk.CTk):
    """IMU 3D 姿態可視化應用程式"""

    def __init__(self):
        super().__init__()

        # 視窗設定
        self.title("MPU6050 IMU 3D 姿態可視化")
        self.geometry("1200x800")

        # 設定主題
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # 核心組件
        self.renderer = ModelRenderer()
        self.serial_reader = SerialReader(callback=self.on_imu_data)
        self.filter = ComplementaryFilter(alpha=0.98, dt=0.001)  # 1kHz 採樣

        # GUI 變數
        self.selected_port = ctk.StringVar(value="")
        self.is_connected = False
        self.is_paused = False

        # 姿態角顯示
        self.roll_var = ctk.StringVar(value="0.0°")
        self.pitch_var = ctk.StringVar(value="0.0°")
        self.yaw_var = ctk.StringVar(value="0.0°")

        # 位移顯示
        self.pos_x_var = ctk.StringVar(value="0.00 m")
        self.pos_y_var = ctk.StringVar(value="0.00 m")
        self.pos_z_var = ctk.StringVar(value="0.00 m")

        # 統計資訊
        self.data_rate_var = ctk.StringVar(value="0 Hz")
        self.packet_count_var = ctk.StringVar(value="0")

        # 建立 GUI
        self.create_widgets()

        # 更新執行緒
        self.update_thread = threading.Thread(target=self.update_loop, daemon=True)
        self.update_thread.start()

        # 關閉視窗時斷開連接
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        """建立 GUI 組件"""
        # 主容器
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 左側：3D 視圖
        self.create_3d_view()

        # 右側：控制面板
        self.create_control_panel()

    def create_3d_view(self):
        """建立 3D 視圖"""
        frame = ctk.CTkFrame(self, corner_radius=0)
        frame.grid(row=0, column=0, sticky="nsew", padx=(10, 5), pady=10)

        # 標題
        title = ctk.CTkLabel(frame, text="3D 姿態視圖", font=("Arial", 18, "bold"))
        title.pack(pady=10)

        # OpenGL 視窗
        self.gl_frame = OpenGLFrame(frame, self.renderer, width=800, height=600)
        self.gl_frame.pack(expand=True, fill="both", padx=10, pady=10)
        self.gl_frame.animate = 1  # 啟用動畫

    def create_control_panel(self):
        """建立控制面板"""
        panel = ctk.CTkFrame(self)
        panel.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)

        # 標題
        title = ctk.CTkLabel(panel, text="控制面板", font=("Arial", 18, "bold"))
        title.pack(pady=10)

        # 串口設定區域
        self.create_serial_section(panel)

        # 模型載入區域
        self.create_model_section(panel)

        # 姿態角顯示區域
        self.create_attitude_section(panel)

        # 位移顯示區域
        self.create_position_section(panel)

        # 統計資訊區域
        self.create_stats_section(panel)

        # 控制按鈕區域
        self.create_control_buttons(panel)

    def create_serial_section(self, parent):
        """建立串口設定區域"""
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(frame, text="串口設定", font=("Arial", 14, "bold")).pack(pady=5)

        # 串口選擇
        port_frame = ctk.CTkFrame(frame, fg_color="transparent")
        port_frame.pack(fill="x", padx=5, pady=5)

        ports = SerialReader.list_ports()
        if not ports:
            ports = ["無可用串口"]

        self.port_menu = ctk.CTkOptionMenu(
            port_frame,
            variable=self.selected_port,
            values=ports,
            width=150
        )
        self.port_menu.pack(side="left", padx=5)
        if ports and ports[0] != "無可用串口":
            self.selected_port.set(ports[0])

        refresh_btn = ctk.CTkButton(
            port_frame,
            text="🔄",
            width=40,
            command=self.refresh_ports
        )
        refresh_btn.pack(side="left", padx=5)

        # 連接/斷開按鈕
        self.connect_btn = ctk.CTkButton(
            frame,
            text="連接",
            command=self.toggle_connection,
            fg_color="green",
            hover_color="darkgreen"
        )
        self.connect_btn.pack(pady=5)

    def create_model_section(self, parent):
        """建立模型載入區域"""
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(frame, text="3D 模型", font=("Arial", 14, "bold")).pack(pady=5)

        load_btn = ctk.CTkButton(
            frame,
            text="載入模型 (STL/OBJ)",
            command=self.load_model
        )
        load_btn.pack(pady=5)

        reset_btn = ctk.CTkButton(
            frame,
            text="重置視角",
            command=self.reset_view
        )
        reset_btn.pack(pady=5)

    def create_attitude_section(self, parent):
        """建立姿態角顯示區域"""
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(frame, text="姿態角", font=("Arial", 14, "bold")).pack(pady=5)

        # Roll
        roll_frame = ctk.CTkFrame(frame, fg_color="transparent")
        roll_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(roll_frame, text="橫滾 (Roll):", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(roll_frame, textvariable=self.roll_var, width=80, anchor="e").pack(side="right")

        # Pitch
        pitch_frame = ctk.CTkFrame(frame, fg_color="transparent")
        pitch_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(pitch_frame, text="俯仰 (Pitch):", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(pitch_frame, textvariable=self.pitch_var, width=80, anchor="e").pack(side="right")

        # Yaw
        yaw_frame = ctk.CTkFrame(frame, fg_color="transparent")
        yaw_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(yaw_frame, text="偏航 (Yaw):", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(yaw_frame, textvariable=self.yaw_var, width=80, anchor="e").pack(side="right")

    def create_position_section(self, parent):
        """建立位移顯示區域"""
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(frame, text="位移", font=("Arial", 14, "bold")).pack(pady=5)

        # X 軸
        x_frame = ctk.CTkFrame(frame, fg_color="transparent")
        x_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(x_frame, text="X 軸（左右）:", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(x_frame, textvariable=self.pos_x_var, width=80, anchor="e").pack(side="right")

        # Y 軸
        y_frame = ctk.CTkFrame(frame, fg_color="transparent")
        y_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(y_frame, text="Y 軸（前後）:", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(y_frame, textvariable=self.pos_y_var, width=80, anchor="e").pack(side="right")

        # Z 軸
        z_frame = ctk.CTkFrame(frame, fg_color="transparent")
        z_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(z_frame, text="Z 軸（上下）:", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(z_frame, textvariable=self.pos_z_var, width=80, anchor="e").pack(side="right")

    def create_stats_section(self, parent):
        """建立統計資訊區域"""
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(frame, text="統計資訊", font=("Arial", 14, "bold")).pack(pady=5)

        # 數據速率
        rate_frame = ctk.CTkFrame(frame, fg_color="transparent")
        rate_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(rate_frame, text="數據速率:", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(rate_frame, textvariable=self.data_rate_var, width=80, anchor="e").pack(side="right")

        # 封包數量
        packet_frame = ctk.CTkFrame(frame, fg_color="transparent")
        packet_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(packet_frame, text="封包數:", width=100, anchor="w").pack(side="left")
        ctk.CTkLabel(packet_frame, textvariable=self.packet_count_var, width=80, anchor="e").pack(side="right")

    def create_control_buttons(self, parent):
        """建立控制按鈕區域"""
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", padx=10, pady=5, side="bottom")

        # 暫停/繼續
        self.pause_btn = ctk.CTkButton(
            frame,
            text="暫停",
            command=self.toggle_pause
        )
        self.pause_btn.pack(pady=5)

        # 重置姿態
        reset_btn = ctk.CTkButton(
            frame,
            text="重置姿態",
            command=self.reset_attitude
        )
        reset_btn.pack(pady=5)

        # 重置位移
        reset_pos_btn = ctk.CTkButton(
            frame,
            text="重置位移",
            command=self.reset_position,
            fg_color="orange",
            hover_color="darkorange"
        )
        reset_pos_btn.pack(pady=5)

    def refresh_ports(self):
        """重新掃描串口"""
        ports = SerialReader.list_ports()
        if not ports:
            ports = ["無可用串口"]

        self.port_menu.configure(values=ports)
        if ports and ports[0] != "無可用串口":
            self.selected_port.set(ports[0])

    def toggle_connection(self):
        """切換串口連接狀態"""
        if self.is_connected:
            # 斷開連接
            self.serial_reader.disconnect()
            self.is_connected = False
            self.connect_btn.configure(
                text="連接",
                fg_color="green",
                hover_color="darkgreen"
            )
        else:
            # 連接
            port = self.selected_port.get()
            if port == "無可用串口" or not port:
                messagebox.showerror("錯誤", "請選擇有效的串口")
                return

            if self.serial_reader.connect(port, baudrate=115200):
                self.is_connected = True
                self.connect_btn.configure(
                    text="斷開",
                    fg_color="red",
                    hover_color="darkred"
                )
                self.filter.reset()  # 重置濾波器
            else:
                messagebox.showerror("錯誤", f"無法連接到 {port}")

    def load_model(self):
        """載入 3D 模型"""
        filepath = filedialog.askopenfilename(
            title="選擇 3D 模型",
            filetypes=[
                ("STL files", "*.stl"),
                ("OBJ files", "*.obj"),
                ("All files", "*.*")
            ]
        )

        if filepath:
            if filepath.lower().endswith('.stl'):
                success = self.renderer.load_stl(filepath)
            elif filepath.lower().endswith('.obj'):
                success = self.renderer.load_obj(filepath)
            else:
                messagebox.showerror("錯誤", "不支援的檔案格式")
                return

            if success:
                messagebox.showinfo("成功", "模型載入成功")
            else:
                messagebox.showerror("錯誤", "模型載入失敗")

    def reset_view(self):
        """重置視角"""
        self.renderer.rotation_x = 0.0
        self.renderer.rotation_y = 0.0
        self.renderer.zoom = -5.0

    def toggle_pause(self):
        """切換暫停狀態"""
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.pause_btn.configure(text="繼續")
        else:
            self.pause_btn.configure(text="暫停")

    def reset_attitude(self):
        """重置姿態"""
        self.filter.reset()
        self.renderer.update_attitude(0, 0, 0, 0, 0, 0)

    def reset_position(self):
        """重置位移"""
        self.filter.reset_translation()
        self.renderer.pos_x = 0.0
        self.renderer.pos_y = 0.0
        self.renderer.pos_z = 0.0

    def on_imu_data(self, acc_x, acc_y, acc_z, gyro_x, gyro_y, gyro_z):
        """IMU 數據回調"""
        if self.is_paused:
            return

        # 姿態融合（包含位移計算）
        roll, pitch, yaw, pos_x, pos_y, pos_z = self.filter.update(
            acc_x, acc_y, acc_z, gyro_x, gyro_y, gyro_z
        )

        # 更新渲染器
        self.renderer.update_attitude(roll, pitch, yaw, pos_x, pos_y, pos_z)

    def update_loop(self):
        """更新執行緒（更新 GUI 顯示）"""
        while True:
            try:
                # 更新姿態角顯示
                self.roll_var.set(f"{self.renderer.roll:.1f}°")
                self.pitch_var.set(f"{self.renderer.pitch:.1f}°")
                self.yaw_var.set(f"{self.renderer.yaw:.1f}°")

                # 更新位移顯示
                self.pos_x_var.set(f"{self.renderer.pos_x:.2f} m")
                self.pos_y_var.set(f"{self.renderer.pos_y:.2f} m")
                self.pos_z_var.set(f"{self.renderer.pos_z:.2f} m")

                # 更新統計資訊
                if self.is_connected:
                    stats = self.serial_reader.get_stats()
                    self.data_rate_var.set(f"{stats['data_rate']:.0f} Hz")
                    self.packet_count_var.set(f"{stats['packets']}")

                time.sleep(0.05)  # 20 Hz 更新頻率

            except Exception as e:
                print(f"更新錯誤: {e}")

    def on_closing(self):
        """關閉視窗"""
        if self.is_connected:
            self.serial_reader.disconnect()
        self.destroy()


def main():
    """主程式入口"""
    app = IMUVisualizerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
