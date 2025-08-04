import time

import cv2
import numpy as np
from control.api_new import NewCameraAPI
from PyQt5.QtCore import QThread, pyqtSignal

# --- Constants for AutoFocus --- #
# 프레임 안정화 관련
STABILIZATION_THRESHOLD = 1.0  # 프레임 간 차이 임계값 (값이 작을수록 엄격)
STABILIZATION_TIMEOUT = 1.0    # 안정화 대기 최대 시간 (초)

# 초점 스캔 관련
FOCUS_SCAN_STEPS = 30          # 전체 스캔을 몇 단계로 나눌 것인가
FOCUS_STEP_INTERVAL = 0.1      # 각 스텝 사이의 시간 간격 (초)
FOCUS_TOTAL_SCAN_TIME = 3.0    # 초점 모터가 한쪽 끝에서 다른 쪽 끝까지 가는 데 걸리는 추정 시간

class AutoFocusWorker(QThread):
    finished = pyqtSignal(bool)
    progress = pyqtSignal(str)

    def __init__(self, camera_api, rtsp_streamer, parent=None):
        super().__init__(parent)
        self.camera_api = camera_api
        self.rtsp_streamer = rtsp_streamer
        self.stop_flag = False

    def _focus_in(self):
        if isinstance(self.camera_api, NewCameraAPI):
            self.camera_api.focus_start('in', speed=1)
        else:
            self.camera_api.focus_start(50)

    def _focus_out(self):
        if isinstance(self.camera_api, NewCameraAPI):
            self.camera_api.focus_start('out', speed=1)
        else:
            self.camera_api.focus_start(-50)

    def _wait_for_frame_stabilization(self):
        start_time = time.time()
        while time.time() - start_time < STABILIZATION_TIMEOUT:
            frame1 = self.rtsp_streamer.get_current_frame()
            if frame1 is None:
                time.sleep(0.05)
                continue

            time.sleep(0.05) # Give time for the next frame to be different

            frame2 = self.rtsp_streamer.get_current_frame()
            if frame2 is None:
                continue

            # Compare frames
            gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
            diff = cv2.absdiff(gray1, gray2)
            mean_diff = np.mean(diff)

            if mean_diff < STABILIZATION_THRESHOLD:
                return frame2 # Return the stable frame
        
        # Timeout
        return self.rtsp_streamer.get_current_frame()

    def run(self):
        self.progress.emit("자동 초점: 초기화 중...")
        sharpness_data = []

        # 1. 초점을 한쪽 끝(out)으로 완전히 이동
        self._focus_out()
        time.sleep(FOCUS_TOTAL_SCAN_TIME)
        self.camera_api.focus_stop()
        self._wait_for_frame_stabilization()

        if self.stop_flag: return

        # 2. 반대 방향(in)으로 스캔하며 데이터 수집
        self.progress.emit("자동 초점: 스캔 시작...")
        self._focus_in()
        for i in range(FOCUS_SCAN_STEPS):
            if self.stop_flag: break
            
            time.sleep(FOCUS_STEP_INTERVAL)
            stable_frame = self._wait_for_frame_stabilization()

            if stable_frame is not None:
                sharpness = self.calculate_sharpness(stable_frame)
                sharpness_data.append((i, sharpness))
                self.progress.emit(f"스캔 중... {i+1}/{FOCUS_SCAN_STEPS} (선명도: {sharpness:.2f})")
        
        self.camera_api.focus_stop()

        if self.stop_flag or not sharpness_data:
            self.progress.emit("자동 초점이 중단되었습니다.")
            self.finished.emit(False)
            return

        # 3. 최적의 초점 위치 분석
        self.progress.emit("자동 초점: 데이터 분석 중...")
        best_step = max(sharpness_data, key=lambda item: item[1])[0]
        max_sharpness_value = max(sharpness_data, key=lambda item: item[1])[1]

        # 4. 최적 위치로 복귀
        self.progress.emit(f"최적점으로 이동 중 (최고 선명도: {max_sharpness_value:.2f})")
        self._focus_out()
        time.sleep(FOCUS_TOTAL_SCAN_TIME)
        self.camera_api.focus_stop()
        self._wait_for_frame_stabilization()

        if self.stop_flag: return

        self._focus_in()
        time.sleep(best_step * FOCUS_STEP_INTERVAL)
        self.camera_api.focus_stop()

        self.progress.emit("자동 초점 완료")
        self.finished.emit(True)

    def calculate_sharpness(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.Laplacian(gray, cv2.CV_64F).var()

    def stop(self):
        self.stop_flag = True
