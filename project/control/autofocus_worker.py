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
                 focus_algorithm, adaptive_params=None, parent=None):
        super().__init__(parent)
        self.camera_api = camera_api
        self.rtsp_streamer = rtsp_streamer
        self.focus_measure_method = focus_measure_method
        self.max_focus_steps = max_focus_steps
        self.focus_move_duration_ms = focus_move_duration_ms
        self.focus_scan_speed = focus_scan_speed
        self.focus_algorithm = focus_algorithm
        self._is_running = True
        
        # Common parameters
        self.frame_stabilize_delay_ms = 150
        self.stale_frame_max_age_ms = 1000

        # Fixed Step Scan parameters
        self.polyfit_degree = 2
        self.current_focus_step = 0

        # Adaptive Hill Climbing parameters
        self.iteration_count = 3
        self.initial_focus_scan_speed = 100
        self.initial_move_duration_ms = 200
        self.current_focus_position = 0

        if adaptive_params:
            self.iteration_count = adaptive_params.get('iteration_count', self.iteration_count)
            self.initial_focus_scan_speed = adaptive_params.get('initial_focus_scan_speed', self.initial_focus_scan_speed)
            self.initial_move_duration_ms = adaptive_params.get('initial_move_duration_ms', self.initial_move_duration_ms)

    def run(self):
        """자동 초점 알고리즘을 선택하고 실행합니다."""
        print(f"[AF_RUN] Autofocus started with algorithm: '{self.focus_algorithm}'")
        
        if not self.camera_api or not self.rtsp_streamer:
            self.status_message_signal.emit("Error: Camera or Streamer not available.")
            print("[AF_ERROR] Camera API or RTSP Streamer is not initialized.")
            self.finished.emit(False)
            return

        if self.focus_algorithm == 'Adaptive Hill Climbing':
            self._run_adaptive_focus()
        else: # Default to Fixed Step Scan
            self._run_fixed_step_focus()

    def _run_fixed_step_focus(self):
        """고정된 스텝으로 전체 범위를 스캔하여 최적 초점을 찾습니다."""
        sharpness_calculator = self._get_sharpness_calculator()
        if not sharpness_calculator: return

        self.current_focus_step = 0
        self._move_focus_to_initial_position()

        sharpness_values = self._scan_focus_range(sharpness_calculator)
        if not sharpness_values: return

        observed_best_step, best_sharpness = max(sharpness_values, key=lambda item: item[1])
        predicted_best_step = self._find_best_focus_by_curve_fitting(sharpness_values)
        final_best_step = int(round(predicted_best_step))

        self._move_to_best_focus_position(final_best_step)

        status_msg = (
            f"Fixed Scan Finished.<br>"
            f"- Observed Best: Step {observed_best_step + 1} (Sharpness: {best_sharpness:.2f})<br>"
            f"- Predicted Best: Step {predicted_best_step:.2f} (Final: {final_best_step + 1})"
        )
        self.status_message_signal.emit(status_msg)
        print(f"[AF_RUN] {status_msg.replace('<br>', '\n')}")
        self.finished.emit(True)

    def _run_adaptive_focus(self):
        """선명도 변화에 따라 방향과 정밀도를 조절하며 최적 초점을 찾습니다."""
        sharpness_calculator = self._get_sharpness_calculator()
        if not sharpness_calculator: return

        self.current_focus_position = 0
        best_overall_sharpness = -1
        best_overall_position = 0

        for iteration in range(self.iteration_count):
            if not self._is_running: break

            speed = self.initial_focus_scan_speed // (iteration + 1)
            duration = self.initial_move_duration_ms // (iteration + 1)
            
            print(f"[AF_ADAPTIVE] Iteration {iteration + 1}/{self.iteration_count} | Speed: {speed}, Duration: {duration}")
            self.status_message_signal.emit(f"Iteration {iteration + 1}: Speed={speed}, Duration={duration}")

            best_iteration_sharpness, best_iteration_position = self._hill_climbing_search(sharpness_calculator, speed, duration)

            if best_iteration_sharpness > best_overall_sharpness:
                best_overall_sharpness = best_iteration_sharpness
                best_overall_position = best_iteration_position

        print(f"[AF_ADAPTIVE] Moving to best overall position: {best_overall_position}")
        self._move_to_absolute_position(best_overall_position)

        final_msg = f"Adaptive Focus Complete.<br>Best Sharpness: {best_overall_sharpness:.2f} at position {best_overall_position}"
        self.status_message_signal.emit(final_msg)
        print(f"[AF_RUN] {final_msg.replace('<br>','\n')}")
        self.finished.emit(True)

    def _hill_climbing_search(self, sharpness_calculator, speed, duration):
        direction = 'in'
        decline_count = 0
        last_sharpness = -1
        best_sharpness = -1
        best_position = self.current_focus_position

        for _ in range(self.max_focus_steps):
            if not self._is_running or decline_count >= 2: break

            sharpness = self._measure_sharpness_at_step(direction, speed, duration, sharpness_calculator)
            if sharpness is None: continue

            if sharpness > best_sharpness:
                best_sharpness = sharpness
                best_position = self.current_focus_position

            if sharpness < last_sharpness:
                decline_count += 1
                direction = 'out' if direction == 'in' else 'in' # Reverse direction
            else:
                decline_count = 0 # Reset if sharpness improves
            
            last_sharpness = sharpness
        
        return best_sharpness, best_position

    def _measure_sharpness_at_step(self, direction, speed, duration, calculator):
        """한 스텝 이동하고 선명도를 측정하여 반환합니다."""
        self.camera_api.focus_start(direction=direction, speed=speed)
        self.msleep(duration)
        self.camera_api.focus_stop()
        self.msleep(self.frame_stabilize_delay_ms)

        frame, timestamp = self.rtsp_streamer.get_current_frame_with_timestamp()
        if frame is None or (time.perf_counter() - timestamp) * 1000 > self.stale_frame_max_age_ms:
            print("[AF_WARN] Invalid frame received. Skipping step.")
            return None
        
        self.current_focus_position += 1 if direction == 'in' else -1
        sharpness = calculator(frame)
        self.sharpness_value_signal.emit(sharpness)
        self.status_message_signal.emit(f"Pos: {self.current_focus_position}, Sharpness: {sharpness:.2f}")
        return sharpness

    def _move_to_absolute_position(self, target_position):
        """현재 위치에서 목표 위치로 초점을 이동시킵니다."""
        steps_to_move = target_position - self.current_focus_position
        direction = 'in' if steps_to_move > 0 else 'out'
        duration = abs(steps_to_move) * (self.initial_move_duration_ms // self.iteration_count) # Move with fine duration

        if duration > 0:
            print(f"[AF_MOVE] Moving from {self.current_focus_position} to {target_position}")
            self.camera_api.focus_start(direction=direction, speed=50) # Use a moderate speed
            self.msleep(duration)
            self.camera_api.focus_stop()
            self.msleep(500)
        self.current_focus_position = target_position

    # --- Methods for Fixed Step Scan ---
    def _get_sharpness_calculator(self):
        methods = {
            "Laplacian Variance": self.calculate_laplacian_variance,
            "Tenengrad": self.calculate_tenengrad,
            "Brenner": self.calculate_brenner,
            "Luminance Variance": self.calculate_luminance_variance,
        }
        calculator = methods.get(self.focus_measure_method)
        if not calculator: print(f"[AF_ERROR] Invalid focus measure method: {self.focus_measure_method}")
        return calculator

    def _move_focus_to_initial_position(self):
        print("[AF_MOVE] Moving focus to initial far end position.")
        self.camera_api.focus_start(direction='out', speed=100)
        self.msleep(self.max_focus_steps * self.focus_move_duration_ms)
        self.camera_api.focus_stop()
        self.msleep(500)

    def _scan_focus_range(self, sharpness_calculator):
        print("[AF_SCAN] Starting fixed focus range scan.")
        sharpness_values = []
        for i in range(self.max_focus_steps):
            if not self._is_running: return None
            self.camera_api.focus_start(direction='in', speed=self.focus_scan_speed)
            self.msleep(self.focus_move_duration_ms)
            self.camera_api.focus_stop()
            self.msleep(self.frame_stabilize_delay_ms)

            frame, timestamp = self.rtsp_streamer.get_current_frame_with_timestamp()
            if frame is None or (time.perf_counter() - timestamp) * 1000 > self.stale_frame_max_age_ms:
                continue

            current_sharpness = sharpness_calculator(frame)
            sharpness_values.append((self.current_focus_step, current_sharpness))
            self.status_message_signal.emit(f"Step {self.current_focus_step + 1}/{self.max_focus_steps}: Sharpness = {current_sharpness:.2f}")
            self.current_focus_step += 1
        return sharpness_values

    def _find_best_focus_by_curve_fitting(self, sharpness_values):
        if len(sharpness_values) < self.polyfit_degree + 1: return max(sharpness_values, key=lambda item: item[1])[0]
        steps = np.array([item[0] for item in sharpness_values])
        sharpness = np.array([item[1] for item in sharpness_values])
        try:
            coeffs = np.polyfit(steps, sharpness, self.polyfit_degree)
            if self.polyfit_degree == 2 and coeffs[0] < 0:
                predicted_step = -coeffs[1] / (2 * coeffs[0])
                if 0 <= predicted_step < self.max_focus_steps: return predicted_step
        except (np.linalg.LinAlgError, np.RankWarning): pass
        return max(sharpness_values, key=lambda item: item[1])[0]

    def _move_to_best_focus_position(self, best_step):
        steps_to_move = best_step - self.current_focus_step
        direction = 'in' if steps_to_move > 0 else 'out'
        move_duration = abs(steps_to_move) * self.focus_move_duration_ms
        if move_duration > 0:
            self.camera_api.focus_start(direction=direction, speed=10)
            self.msleep(int(move_duration))
            self.camera_api.focus_stop()
            self.msleep(500)

    def stop(self):
        self._is_running = False
        if self.camera_api: self.camera_api.focus_stop()
        print("[AF_RUN] Autofocus stop requested.")

    @staticmethod
    def calculate_laplacian_variance(frame): return cv2.Laplacian(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var() if frame is not None else 0

    @staticmethod
    def calculate_tenengrad(frame):
        if frame is None: return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        return np.mean(sobelx**2 + sobely**2)

    @staticmethod
    def calculate_brenner(frame): return np.sum((cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)[:-2, :] - cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)[2:, :])**2) if frame is not None else 0

    @staticmethod
    def calculate_luminance_variance(frame): return np.var(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)) if frame is not None else 0