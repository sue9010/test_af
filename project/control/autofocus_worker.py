import time
import warnings
import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal

class AutoFocusWorker(QThread):
    sharpness_value_signal = pyqtSignal(float)
    status_message_signal = pyqtSignal(str)
    finished = pyqtSignal(bool)

    def __init__(self, camera_api, rtsp_streamer, focus_measure_method, 
                 max_focus_steps, focus_move_duration_ms, focus_scan_speed, 
                 parent=None):
        super().__init__(parent)
        self.camera_api = camera_api
        self.rtsp_streamer = rtsp_streamer
        self.focus_measure_method = focus_measure_method
        self.max_focus_steps = max_focus_steps
        self.focus_move_duration_ms = focus_move_duration_ms
        self.focus_scan_speed = focus_scan_speed
        self._is_running = True
        
        self.frame_stabilize_delay_ms = 150
        self.stale_frame_max_age_ms = 1000
        self.polyfit_degree = 2
        self.current_focus_step = 0

    def run(self):
        """자동 초점 프로세스를 시작하고 전체 흐름을 제어합니다."""
        self.status_message_signal.emit(f"Autofocus started: {self.focus_measure_method}")
        print(f"[AF_RUN] Autofocus started with {self.focus_measure_method}")
        
        if not self.camera_api or not self.rtsp_streamer:
            self.status_message_signal.emit("Error: Camera or Streamer not available.")
            print("[AF_ERROR] Camera API or RTSP Streamer is not initialized.")
            self.finished.emit(False)
            return

        sharpness_calculator = self._get_sharpness_calculator()
        if not sharpness_calculator:
            self.finished.emit(False)
            return

        self.current_focus_step = 0
        self._move_focus_to_initial_position()

        sharpness_values = self._scan_focus_range(sharpness_calculator)
        if not sharpness_values:
            self.status_message_signal.emit("Autofocus failed during scan.")
            print("[AF_ERROR] Focus scan did not return any sharpness values.")
            self.finished.emit(False)
            return

        observed_best_step, best_sharpness = max(sharpness_values, key=lambda item: item[1])
        predicted_best_step = self._find_best_focus_by_curve_fitting(sharpness_values)
        final_best_step = int(round(predicted_best_step))

        self._move_to_best_focus_position(final_best_step)

        status_msg = (
            f"Autofocus Finished.<br>"
            f"- Observed Best: Step {observed_best_step + 1} (Sharpness: {best_sharpness:.2f})<br>"
            f"- Predicted Best: Step {predicted_best_step:.2f} (Final: {final_best_step + 1})"
        )
        self.status_message_signal.emit(status_msg)
        print(f"[AF_RUN] {status_msg.replace('<br>', '\n')}")
        self.finished.emit(True)

    def _get_sharpness_calculator(self):
        """선택된 선명도 측정 방법에 따라 적절한 계산 함수를 반환합니다."""
        methods = {
            "Laplacian Variance": self.calculate_laplacian_variance,
            "Tenengrad": self.calculate_tenengrad,
            "Brenner": self.calculate_brenner,
            "Luminance Variance": self.calculate_luminance_variance,
        }
        calculator = methods.get(self.focus_measure_method)
        if not calculator:
            error_msg = f"Error: Invalid focus measure method: {self.focus_measure_method}"
            self.status_message_signal.emit(error_msg)
            print(f"[AF_ERROR] {error_msg}")
        return calculator

    def _move_focus_to_initial_position(self):
        """카메라 초점을 가장 먼 위치로 이동하여 스캔 기준 위치를 잡습니다."""
        print("[AF_MOVE] Moving focus to initial far end position.")
        self.camera_api.focus_start(direction='out', speed=100)
        self.msleep(self.max_focus_steps * self.focus_move_duration_ms)
        self.camera_api.focus_stop()
        self.msleep(500) 

    def _scan_focus_range(self, sharpness_calculator):
        """초점 범위를 스캔하며 각 스텝의 선명도 값을 측정하고 기록합니다."""
        print("[AF_SCAN] Starting focus range scan.")
        sharpness_values = []

        for i in range(self.max_focus_steps):
            if not self._is_running:
                print("[AF_SCAN] Autofocus stopped by user.")
                return None

            self.camera_api.focus_start(direction='in', speed=self.focus_scan_speed)
            self.msleep(self.focus_move_duration_ms)
            self.camera_api.focus_stop()
            self.msleep(self.frame_stabilize_delay_ms)

            frame, timestamp = self.rtsp_streamer.get_current_frame_with_timestamp()
            
            if frame is None:
                print(f"[AF_WARN] Step {i+1}: Could not get frame. Skipping.")
                continue

            current_time = time.perf_counter()
            if (current_time - timestamp) * 1000 > self.stale_frame_max_age_ms:
                print(f"[AF_WARN] Step {i+1}: Stale frame detected (age: {current_time - timestamp:.2f}s). Skipping.")
                continue

            current_sharpness = sharpness_calculator(frame)
            self.sharpness_value_signal.emit(current_sharpness)
            
            sharpness_values.append((self.current_focus_step, current_sharpness))
            self.status_message_signal.emit(f"Step {self.current_focus_step + 1}/{self.max_focus_steps}: Sharpness = {current_sharpness:.2f}")
            
            self.current_focus_step += 1

        return sharpness_values

    def _find_best_focus_by_curve_fitting(self, sharpness_values):
        """측정된 선명도 값들을 곡선 피팅하여 가장 선명한 초점 위치를 예측합니다."""
        if len(sharpness_values) < self.polyfit_degree + 1:
            print("[AF_FIT] Not enough data for curve fitting. Using observed maximum.")
            return max(sharpness_values, key=lambda item: item[1])[0] if sharpness_values else 0

        steps = np.array([item[0] for item in sharpness_values])
        sharpness = np.array([item[1] for item in sharpness_values])

        try:
            coeffs = np.polyfit(steps, sharpness, self.polyfit_degree)
            if self.polyfit_degree == 2 and coeffs[0] < 0:
                predicted_step = -coeffs[1] / (2 * coeffs[0])
                if 0 <= predicted_step < self.max_focus_steps:
                    print(f"[AF_FIT] Curve fitting successful. Predicted step: {predicted_step:.2f}")
                    return predicted_step
        except (np.linalg.LinAlgError, np.RankWarning):
            print("[AF_WARN] Polyfit failed. Using observed maximum.")
        
        print("[AF_FIT] Curve fitting failed or result is invalid. Using observed maximum.")
        return max(sharpness_values, key=lambda item: item[1])[0]

    def _move_to_best_focus_position(self, best_step):
        """계산된 최적의 초점 위치로 카메라를 정밀하게 이동시킵니다."""
        steps_to_move = best_step - self.current_focus_step
        direction = 'in' if steps_to_move > 0 else 'out'
        move_duration = abs(steps_to_move) * self.focus_move_duration_ms

        if move_duration > 0:
            print(f"[AF_MOVE] Moving to final position: Step {best_step}. Moving {abs(steps_to_move)} steps {direction} for {move_duration} ms.")
            self.camera_api.focus_start(direction=direction, speed=10)
            self.msleep(int(move_duration))
            self.camera_api.focus_stop()
            self.msleep(500)

    def stop(self):
        """자동 초점 프로세스를 중단합니다."""
        self._is_running = False
        if self.camera_api:
            self.camera_api.focus_stop()
        print("[AF_RUN] Autofocus stop requested.")

    @staticmethod
    def calculate_laplacian_variance(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.Laplacian(gray, cv2.CV_64F).var()

    @staticmethod
    def calculate_tenengrad(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        return np.mean(sobelx**2 + sobely**2)

    @staticmethod
    def calculate_brenner(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return np.sum((gray[:-2, :] - gray[2:, :])**2)

    @staticmethod
    def calculate_luminance_variance(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return np.var(gray)
