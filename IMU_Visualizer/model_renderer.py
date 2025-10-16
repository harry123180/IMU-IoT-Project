"""
3D 模型渲染器 - 使用 OpenGL 渲染 STL/OBJ 模型
支援載入模型並根據 IMU 姿態角實時旋轉
"""

import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import *
from typing import Tuple, Optional
import os


class ModelRenderer:
    """3D 模型渲染器"""

    def __init__(self):
        self.vertices = None
        self.faces = None
        self.normals = None
        self.model_loaded = False

        # 視角參數
        self.zoom = -5.0
        self.rotation_x = 0.0
        self.rotation_y = 0.0

        # IMU 姿態角（度）
        self.roll = 0.0
        self.pitch = 0.0
        self.yaw = 0.0

        # IMU 位移（m）
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.pos_z = 0.0

    def load_stl(self, filepath: str) -> bool:
        """
        載入 STL 檔案

        Args:
            filepath: STL 檔案路徑

        Returns:
            是否載入成功
        """
        try:
            from stl import mesh

            if not os.path.exists(filepath):
                print(f"錯誤：找不到檔案 {filepath}")
                return False

            # 讀取 STL
            stl_mesh = mesh.Mesh.from_file(filepath)

            # 提取頂點和法向量
            self.vertices = stl_mesh.vectors.reshape(-1, 3)
            self.normals = np.repeat(stl_mesh.normals, 3, axis=0)
            self.faces = np.arange(len(self.vertices)).reshape(-1, 3)

            # 正規化模型（縮放到合適大小）
            self._normalize_model()

            self.model_loaded = True
            print(f"成功載入 STL：{len(self.faces)} 個三角面")
            return True

        except ImportError:
            print("錯誤：請安裝 numpy-stl (pip install numpy-stl)")
            return False
        except Exception as e:
            print(f"載入 STL 失敗：{e}")
            return False

    def load_obj(self, filepath: str) -> bool:
        """
        載入 OBJ 檔案（簡化版本，只支援基本格式）

        Args:
            filepath: OBJ 檔案路徑

        Returns:
            是否載入成功
        """
        try:
            if not os.path.exists(filepath):
                print(f"錯誤：找不到檔案 {filepath}")
                return False

            vertices = []
            faces = []
            normals = []

            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue

                    parts = line.split()
                    if not parts:
                        continue

                    # 頂點
                    if parts[0] == 'v':
                        vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])

                    # 法向量
                    elif parts[0] == 'vn':
                        normals.append([float(parts[1]), float(parts[2]), float(parts[3])])

                    # 面（只處理三角形）
                    elif parts[0] == 'f':
                        face_vertices = []
                        for vertex_str in parts[1:4]:  # 只取前 3 個頂點
                            # 處理 "v/vt/vn" 或 "v//vn" 或 "v" 格式
                            vertex_index = int(vertex_str.split('/')[0]) - 1
                            face_vertices.append(vertex_index)
                        if len(face_vertices) == 3:
                            faces.append(face_vertices)

            if not vertices or not faces:
                print("錯誤：OBJ 檔案格式不正確")
                return False

            self.vertices = np.array(vertices, dtype=np.float32)
            self.faces = np.array(faces, dtype=np.int32)

            # 如果沒有法向量，自動計算
            if not normals:
                self._calculate_normals()
            else:
                self.normals = np.array(normals, dtype=np.float32)

            # 正規化模型
            self._normalize_model()

            self.model_loaded = True
            print(f"成功載入 OBJ：{len(self.faces)} 個三角面")
            return True

        except Exception as e:
            print(f"載入 OBJ 失敗：{e}")
            return False

    def _normalize_model(self):
        """將模型縮放到合適大小並居中"""
        if self.vertices is None or len(self.vertices) == 0:
            return

        # 計算邊界框
        min_coords = np.min(self.vertices, axis=0)
        max_coords = np.max(self.vertices, axis=0)
        center = (min_coords + max_coords) / 2
        size = np.max(max_coords - min_coords)

        # 居中並縮放到 [-1, 1] 範圍
        self.vertices = (self.vertices - center) / (size / 2)

    def _calculate_normals(self):
        """計算每個面的法向量"""
        if self.vertices is None or self.faces is None:
            return

        normals = []
        for face in self.faces:
            v0 = self.vertices[face[0]]
            v1 = self.vertices[face[1]]
            v2 = self.vertices[face[2]]

            # 計算法向量（叉積）
            edge1 = v1 - v0
            edge2 = v2 - v0
            normal = np.cross(edge1, edge2)
            norm = np.linalg.norm(normal)
            if norm > 0:
                normal = normal / norm
            normals.append(normal)

        self.normals = np.array(normals, dtype=np.float32)

    def update_attitude(self, roll: float, pitch: float, yaw: float,
                        pos_x: float = 0.0, pos_y: float = 0.0, pos_z: float = 0.0):
        """
        更新 IMU 姿態角和位移

        Args:
            roll: 橫滾角（度）
            pitch: 俯仰角（度）
            yaw: 偏航角（度）
            pos_x: X 軸位移（m）
            pos_y: Y 軸位移（m）
            pos_z: Z 軸位移（m）
        """
        self.roll = roll
        self.pitch = pitch
        self.yaw = yaw
        self.pos_x = pos_x
        self.pos_y = pos_y
        self.pos_z = pos_z

    def render(self):
        """渲染 3D 模型"""
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()

        # 設定相機位置
        glTranslatef(0.0, 0.0, self.zoom)

        # 應用手動旋轉（滑鼠控制）
        glRotatef(self.rotation_x, 1, 0, 0)
        glRotatef(self.rotation_y, 0, 1, 0)

        # 應用 IMU 位移（先位移再旋轉）
        glTranslatef(self.pos_x, self.pos_z, -self.pos_y)  # 座標系轉換：Y↔Z

        # 應用 IMU 姿態角（注意旋轉順序：ZYX）
        glRotatef(-self.yaw, 0, 0, 1)    # 偏航（繞 Z 軸）
        glRotatef(-self.pitch, 1, 0, 0)  # 俯仰（繞 X 軸）
        glRotatef(-self.roll, 0, 1, 0)   # 橫滾（繞 Y 軸）

        if self.model_loaded and self.vertices is not None and self.faces is not None:
            self._render_model()
        else:
            self._render_default_cube()

    def _render_model(self):
        """渲染載入的模型"""
        glBegin(GL_TRIANGLES)
        for i, face in enumerate(self.faces):
            # 設定法向量（如果有）
            if self.normals is not None and i < len(self.normals):
                glNormal3fv(self.normals[i])

            # 設定顏色（根據法向量 Z 分量調整亮度）
            if self.normals is not None and i < len(self.normals):
                brightness = abs(self.normals[i][2]) * 0.5 + 0.5
                glColor3f(0.3 * brightness, 0.6 * brightness, 0.9 * brightness)
            else:
                glColor3f(0.3, 0.6, 0.9)

            # 繪製三角形
            for vertex_index in face:
                glVertex3fv(self.vertices[vertex_index])
        glEnd()

    def _render_default_cube(self):
        """渲染預設立方體（當沒有載入模型時）"""
        # 定義立方體的頂點
        vertices = [
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],  # 後面
            [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]       # 前面
        ]

        # 定義立方體的面（每個面 2 個三角形）
        faces = [
            [0, 1, 2], [0, 2, 3],  # 後
            [4, 5, 6], [4, 6, 7],  # 前
            [0, 1, 5], [0, 5, 4],  # 下
            [2, 3, 7], [2, 7, 6],  # 上
            [0, 3, 7], [0, 7, 4],  # 左
            [1, 2, 6], [1, 6, 5]   # 右
        ]

        colors = [
            (1, 0, 0), (0, 1, 0), (0, 0, 1),
            (1, 1, 0), (1, 0, 1), (0, 1, 1)
        ]

        glBegin(GL_TRIANGLES)
        for i, face in enumerate(faces):
            glColor3f(*colors[i // 2])
            for vertex_index in face:
                glVertex3fv(vertices[vertex_index])
        glEnd()

    def init_gl(self, width: int, height: int):
        """初始化 OpenGL 設定"""
        glClearColor(0.1, 0.1, 0.1, 1.0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)

        # 設定光源
        glLightfv(GL_LIGHT0, GL_POSITION, [1.0, 1.0, 1.0, 0.0])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.2, 0.2, 0.2, 1.0])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.8, 0.8, 0.8, 1.0])

        # 設定投影矩陣
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, width / height, 0.1, 50.0)
        glMatrixMode(GL_MODELVIEW)
