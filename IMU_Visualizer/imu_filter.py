"""
IMU 數據融合算法 - 互補濾波器
用於將 MPU6050 的加速度計和陀螺儀數據融合成姿態角和位移
"""

import numpy as np
from typing import Tuple


class ComplementaryFilter:
    """
    互補濾波器 - 融合加速度計和陀螺儀數據

    加速度計：提供長期穩定的傾斜角度（受振動干擾）
    陀螺儀：提供短期準確的角速度（會累積漂移）
    融合：取兩者優點，濾除各自缺點
    """

    def __init__(self, alpha: float = 0.98, dt: float = 0.01,
                 enable_translation: bool = True, deadzone: float = 0.05, decay: float = 0.95):
        """
        初始化濾波器

        Args:
            alpha: 互補濾波係數 (0.95-0.99，越大越信任陀螺儀)
            dt: 採樣週期（秒），1kHz = 0.001s
            enable_translation: 是否啟用位移計算
            deadzone: 加速度死區（g），小於此值視為 0
            decay: 速度衰減係數（0-1），避免漂移
        """
        self.alpha = alpha
        self.dt = dt
        self.enable_translation = enable_translation
        self.deadzone = deadzone
        self.decay = decay

        # 當前姿態角（歐拉角，單位：度）
        self.roll = 0.0   # 橫滾角（繞 X 軸）
        self.pitch = 0.0  # 俯仰角（繞 Y 軸）
        self.yaw = 0.0    # 偏航角（繞 Z 軸）

        # 當前速度（單位：m/s）
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.vel_z = 0.0

        # 當前位移（單位：m）
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.pos_z = 0.0

        # 重力向量（用於去除重力加速度）
        self.gravity_x = 0.0
        self.gravity_y = 0.0
        self.gravity_z = 1.0  # 初始假設 Z 軸向上

        # 初始化標誌
        self.is_initialized = False

    def update(
        self,
        acc_x: float, acc_y: float, acc_z: float,
        gyro_x: float, gyro_y: float, gyro_z: float
    ) -> Tuple[float, float, float, float, float, float]:
        """
        更新姿態角和位移

        Args:
            acc_x, acc_y, acc_z: 加速度（g）
            gyro_x, gyro_y, gyro_z: 角速度（°/s）

        Returns:
            (roll, pitch, yaw, pos_x, pos_y, pos_z)
            歐拉角（度）+ 位移（m）
        """

        # 第一次運行：用加速度計初始化姿態
        if not self.is_initialized:
            self.roll = np.arctan2(acc_y, acc_z) * 180 / np.pi
            self.pitch = np.arctan2(-acc_x, np.sqrt(acc_y**2 + acc_z**2)) * 180 / np.pi
            self.yaw = 0.0
            # 初始化重力向量
            self.gravity_x = acc_x
            self.gravity_y = acc_y
            self.gravity_z = acc_z
            self.is_initialized = True
            return self.roll, self.pitch, self.yaw, self.pos_x, self.pos_y, self.pos_z

        # 步驟 1：用陀螺儀積分計算姿態變化
        gyro_roll = self.roll + gyro_x * self.dt
        gyro_pitch = self.pitch + gyro_y * self.dt
        gyro_yaw = self.yaw + gyro_z * self.dt

        # 步驟 2：用加速度計計算傾斜角
        acc_roll = np.arctan2(acc_y, acc_z) * 180 / np.pi
        acc_pitch = np.arctan2(-acc_x, np.sqrt(acc_y**2 + acc_z**2)) * 180 / np.pi

        # 步驟 3：互補濾波融合
        self.roll = self.alpha * gyro_roll + (1 - self.alpha) * acc_roll
        self.pitch = self.alpha * gyro_pitch + (1 - self.alpha) * acc_pitch
        self.yaw = gyro_yaw  # 偏航角只能靠陀螺儀（加速度計無法測量）

        # 步驟 4：計算位移（如果啟用）
        if self.enable_translation:
            self._update_translation(acc_x, acc_y, acc_z)

        return self.roll, self.pitch, self.yaw, self.pos_x, self.pos_y, self.pos_z

    def _update_translation(self, acc_x: float, acc_y: float, acc_z: float):
        """
        計算位移（去除重力加速度後積分）

        Args:
            acc_x, acc_y, acc_z: 原始加速度（g）
        """
        # 更新重力向量（低通濾波，慢慢適應當前姿態）
        gravity_alpha = 0.98
        self.gravity_x = gravity_alpha * self.gravity_x + (1 - gravity_alpha) * acc_x
        self.gravity_y = gravity_alpha * self.gravity_y + (1 - gravity_alpha) * acc_y
        self.gravity_z = gravity_alpha * self.gravity_z + (1 - gravity_alpha) * acc_z

        # 去除重力加速度
        linear_acc_x = acc_x - self.gravity_x
        linear_acc_y = acc_y - self.gravity_y
        linear_acc_z = acc_z - self.gravity_z

        # 應用死區（避免小噪音累積）
        if abs(linear_acc_x) < self.deadzone:
            linear_acc_x = 0.0
        if abs(linear_acc_y) < self.deadzone:
            linear_acc_y = 0.0
        if abs(linear_acc_z) < self.deadzone:
            linear_acc_z = 0.0

        # 轉換單位：g → m/s²（1g = 9.81 m/s²）
        linear_acc_x *= 9.81
        linear_acc_y *= 9.81
        linear_acc_z *= 9.81

        # 積分得到速度（一次積分）
        self.vel_x += linear_acc_x * self.dt
        self.vel_y += linear_acc_y * self.dt
        self.vel_z += linear_acc_z * self.dt

        # 應用速度衰減（避免無限漂移）
        self.vel_x *= self.decay
        self.vel_y *= self.decay
        self.vel_z *= self.decay

        # 積分得到位移（二次積分）
        self.pos_x += self.vel_x * self.dt
        self.pos_y += self.vel_y * self.dt
        self.pos_z += self.vel_z * self.dt

    def reset(self):
        """重置濾波器"""
        self.roll = 0.0
        self.pitch = 0.0
        self.yaw = 0.0
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.vel_z = 0.0
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.pos_z = 0.0
        self.gravity_x = 0.0
        self.gravity_y = 0.0
        self.gravity_z = 1.0
        self.is_initialized = False

    def reset_translation(self):
        """僅重置位移（保留姿態）"""
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.vel_z = 0.0
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.pos_z = 0.0


class MadgwickFilter:
    """
    Madgwick 濾波器 - 使用四元數的高級姿態融合算法
    比互補濾波更準確，但計算量稍大
    """

    def __init__(self, beta: float = 0.1, sample_freq: float = 100.0):
        """
        初始化 Madgwick 濾波器

        Args:
            beta: 濾波器增益（0.01-0.5，越大收斂越快但越敏感）
            sample_freq: 採樣頻率（Hz）
        """
        self.beta = beta
        self.sample_period = 1.0 / sample_freq

        # 四元數 [w, x, y, z]（初始為無旋轉）
        self.q = np.array([1.0, 0.0, 0.0, 0.0])

    def update(
        self,
        acc_x: float, acc_y: float, acc_z: float,
        gyro_x: float, gyro_y: float, gyro_z: float
    ) -> Tuple[float, float, float]:
        """
        更新姿態

        Returns:
            (roll, pitch, yaw) 歐拉角（度）
        """

        # 將陀螺儀從 °/s 轉為 rad/s
        gx = np.radians(gyro_x)
        gy = np.radians(gyro_y)
        gz = np.radians(gyro_z)

        # 加速度計歸一化
        acc_norm = np.sqrt(acc_x**2 + acc_y**2 + acc_z**2)
        if acc_norm == 0:
            return self.quaternion_to_euler()

        ax = acc_x / acc_norm
        ay = acc_y / acc_norm
        az = acc_z / acc_norm

        # 四元數解包
        q0, q1, q2, q3 = self.q

        # 梯度下降算法步驟
        f = np.array([
            2*(q1*q3 - q0*q2) - ax,
            2*(q0*q1 + q2*q3) - ay,
            2*(0.5 - q1**2 - q2**2) - az
        ])

        J = np.array([
            [-2*q2, 2*q3, -2*q0, 2*q1],
            [2*q1, 2*q0, 2*q3, 2*q2],
            [0, -4*q1, -4*q2, 0]
        ])

        step = J.T @ f
        step = step / np.linalg.norm(step)

        # 四元數導數
        q_dot = 0.5 * np.array([
            -q1*gx - q2*gy - q3*gz,
            q0*gx + q2*gz - q3*gy,
            q0*gy - q1*gz + q3*gx,
            q0*gz + q1*gy - q2*gx
        ])

        # 應用反饋
        q_dot -= self.beta * step

        # 積分四元數
        self.q += q_dot * self.sample_period

        # 歸一化四元數
        self.q = self.q / np.linalg.norm(self.q)

        return self.quaternion_to_euler()

    def quaternion_to_euler(self) -> Tuple[float, float, float]:
        """將四元數轉換為歐拉角（度）"""
        q0, q1, q2, q3 = self.q

        # Roll (X 軸)
        roll = np.arctan2(2*(q0*q1 + q2*q3), 1 - 2*(q1**2 + q2**2))

        # Pitch (Y 軸)
        pitch = np.arcsin(2*(q0*q2 - q3*q1))

        # Yaw (Z 軸)
        yaw = np.arctan2(2*(q0*q3 + q1*q2), 1 - 2*(q2**2 + q3**2))

        return (
            np.degrees(roll),
            np.degrees(pitch),
            np.degrees(yaw)
        )

    def reset(self):
        """重置濾波器"""
        self.q = np.array([1.0, 0.0, 0.0, 0.0])
