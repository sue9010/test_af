import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal


class AutoFocusWorker(QThread):
    # 초점 선명도 값과 상태 메시지를 UI로 전달하기 위한 시그널
    sharpness_value_signal = pyqtSignal(float)
    status_message_signal = pyqtSignal(str)
    finished = pyqtSignal(bool)

    def __init__(self, camera_api, rtsp_streamer, focus_measure_method, max_focus_steps, focus_move_duration_ms, parent=None):
        super().__init__(parent)
        self.camera_api = camera_api
        self.rtsp_streamer = rtsp_streamer
        self.focus_measure_method = focus_measure_method
        self.max_focus_steps = max_focus_steps
        self.focus_move_duration_ms = focus_move_duration_ms
        self._is_running = True

    def __init__(self, camera_api, rtsp_streamer, focus_measure_method, max_focus_steps, focus_move_duration_ms, focus_scan_speed, parent=None):
        super().__init__(parent)
        self.camera_api = camera_api
        self.rtsp_streamer = rtsp_streamer
        self.focus_measure_method = focus_measure_method
        self.max_focus_steps = max_focus_steps
        self.focus_move_duration_ms = focus_move_duration_ms
        self.focus_scan_speed = focus_scan_speed
        self._is_running = True

    def run(self):
        self.status_message_signal.emit(f"Autofocus started using {self.focus_measure_method} method.")

        if not self.camera_api or not self.rtsp_streamer:
            self.status_message_signal.emit("Error: Camera API or RTSP Streamer not available.")
            self.finished.emit(False)
            return

        # Determine which sharpness calculation method to use
        sharpness_calculator = None
        if self.focus_measure_method == "Laplacian Variance":
            sharpness_calculator = AutoFocusWorker.calculate_laplacian_variance
        elif self.focus_measure_method == "Tenengrad":
            sharpness_calculator = AutoFocusWorker.calculate_tenengrad
        elif self.focus_measure_method == "Brenner":
            sharpness_calculator = AutoFocusWorker.calculate_brenner
        elif self.focus_measure_method == "Luminance Variance":
            sharpness_calculator = AutoFocusWorker.calculate_luminance_variance
        else:
            self.status_message_signal.emit("Error: Invalid focus measure method selected.")
            self.finished.emit(False)
            return

        best_sharpness = -1.0
        best_focus_step = 0

        # 1단계: 초점을 한쪽 끝으로 이동 (예: 가장 먼 곳)
        self.status_message_signal.emit("Moving focus to far end...")
        self.camera_api.focus_start(direction='out', speed=50) 
        self.msleep(self.max_focus_steps * self.focus_move_duration_ms) 
        self.camera_api.focus_stop()
        self.msleep(500) 

        # 2단계: 초점 범위 스캔
        self.status_message_signal.emit("Scanning focus range...")
        for i in range(self.max_focus_steps):
            if not self._is_running:
                self.status_message_signal.emit("Autofocus stopped by user.")
                self.finished.emit(False)
                return

            # 초점을 약간 'in'으로 이동
            self.camera_api.focus_start(direction='in', speed=self.focus_scan_speed) 
            self.msleep(self.focus_move_duration_ms)
            self.camera_api.focus_stop()
            self.msleep(100) 

            frame = self.rtsp_streamer.get_current_frame()
            if frame is None:
                self.status_message_signal.emit("Warning: Could not get frame. <br>Skipping step.")
                continue

            current_sharpness = sharpness_calculator(frame)
            self.sharpness_value_signal.emit(current_sharpness)
            self.status_message_signal.emit(f"Step {i+1}/{self.max_focus_steps}:<br>Sharpness = {current_sharpness:.2f}")

            if current_sharpness > best_sharpness:
                best_sharpness = current_sharpness
                best_focus_step = i
            
        # 3단계: 가장 선명한 초점 위치로 이동
        self.status_message_signal.emit(f"Moving to best focus position:<br>(step {best_focus_step+1})...")
        steps_to_move_back = self.max_focus_steps - (best_focus_step + 1)
        
        if steps_to_move_back > 0:
            self.camera_api.focus_start(direction='out', speed=10) 
            self.msleep(steps_to_move_back * self.focus_move_duration_ms)
            self.camera_api.focus_stop()
        elif steps_to_move_back < 0: 
            self.camera_api.focus_start(direction='in', speed=10) 
            self.msleep(abs(steps_to_move_back) * self.focus_move_duration_ms)
            self.camera_api.focus_stop()
        
        self.msleep(500) 

        self.status_message_signal.emit(f"Autofocus finished.<br>Best Sharpness: {best_sharpness:.2f}")
        self.finished.emit(True)

    def stop(self):
        self._is_running = False
        # 자동 초점 중단 시 초점 모터 정지 확인
        if self.camera_api:
            self.camera_api.focus_stop()

    @staticmethod # staticmethod 데코레이터 추가
    def calculate_laplacian_variance(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.Laplacian(gray, cv2.CV_64F).var()

    @staticmethod # staticmethod 데코레이터 추가
    def calculate_tenengrad(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        return np.mean(sobelx**2 + sobely**2)

    @staticmethod # staticmethod 데코레이터 추가
    def calculate_brenner(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Brenner는 픽셀 간의 차이를 사용하므로, 2픽셀 떨어진 픽셀과의 차이를 계산
        # 간단한 구현을 위해 2픽셀 떨어진 픽셀과의 차이 제곱의 합을 사용
        return np.sum((gray[:-2, :] - gray[2:, :])**2)

    @staticmethod # staticmethod 데코레이터 추가
    def calculate_luminance_variance(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return np.var(gray)
            
        # 3단계: 가장 선명한 초점 위치로 이동
        self.status_message_signal.emit(f"Moving to best focus position:<br>(step {best_focus_step+1})...")
        steps_to_move_back = self.max_focus_steps - (best_focus_step + 1)
        
        if steps_to_move_back > 0:
            self.camera_api.focus_start(direction='out', speed=10) 
            self.msleep(steps_to_move_back * self.focus_move_duration_ms)
            self.camera_api.focus_stop()
        elif steps_to_move_back < 0: 
            self.camera_api.focus_start(direction='in', speed=10) 
            self.msleep(abs(steps_to_move_back) * self.focus_move_duration_ms)
            self.camera_api.focus_stop()
        
        self.msleep(500) 

        self.status_message_signal.emit(f"Autofocus finished.<br>Best Sharpness: {best_sharpness:.2f}")
        self.finished.emit(True)
