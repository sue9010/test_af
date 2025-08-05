import time

import cv2
import numpy as np
from PyQt5.QtCore import QMutex, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QImage, QPainter, QPixmap


class RTSPStreamer(QThread):
    frame_signal = pyqtSignal(QPixmap)

    def __init__(self, rtsp_url, parent=None):
        super().__init__(parent)
        self.rtsp_url = rtsp_url
        self.stop_flag = False
        self.video_label_size = None
        self.current_frame = None
        self.frame_mutex = QMutex()

    def set_video_label_size(self, size):
        self.video_label_size = size

    def run(self):
        # 환경 변수를 통해 rtsp_transport를 설정하므로, 여기서는 URL만 전달
        cap = cv2.VideoCapture(self.rtsp_url)

        if not cap.isOpened():
            print(f"Error: Could not open RTSP stream at {self.rtsp_url}")
            return

        while not self.stop_flag:
            ret, frame = cap.read()
            if not ret:
                print("Warning: Could not read frame. Retrying...")
                # 스트림이 끊겼을 경우, 다시 열어보도록 시도
                cap.release()
                cap = cv2.VideoCapture(self.rtsp_url)
                if not cap.isOpened():
                    print(f"Error: Failed to re-open RTSP stream at {self.rtsp_url}")
                    break # 재시도 실패 시 루프 종료
                continue
            
            timestamp = time.perf_counter()

            self.frame_mutex.lock()
            self.current_frame = frame.copy()
            self.frame_timestamp = timestamp
            self.frame_mutex.unlock()

            if self.video_label_size:
                rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_image.shape
                bytes_per_line = ch * w
                qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)

                pixmap = QPixmap.fromImage(qt_image)
                scaled_pixmap = pixmap.scaled(self.video_label_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

                padded_pixmap = QPixmap(self.video_label_size)
                padded_pixmap.fill(QColor('black'))
                painter = QPainter(padded_pixmap)
                x = (padded_pixmap.width() - scaled_pixmap.width()) / 2
                y = (padded_pixmap.height() - scaled_pixmap.height()) / 2
                painter.drawPixmap(int(x), int(y), scaled_pixmap)
                painter.end()

                self.frame_signal.emit(padded_pixmap)

        cap.release()
        print("RTSP stream stopped.")

    def get_current_frame(self):
        self.frame_mutex.lock()
        frame = self.current_frame.copy() if self.current_frame is not None else None
        self.frame_mutex.unlock()
        return frame

    def get_current_frame_with_timestamp(self):
        self.frame_mutex.lock()
        frame = self.current_frame.copy() if self.current_frame is not None else None
        timestamp = self.frame_timestamp
        self.frame_mutex.unlock()
        return frame, timestamp

    def start_stream(self):
        self.stop_flag = False
        self.start()

    def stop_stream(self):
        self.stop_flag = True
        self.wait()