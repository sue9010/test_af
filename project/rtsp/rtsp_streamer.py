import time
import cv2
import numpy as np
import threading

class RTSPStreamer(threading.Thread):
    def __init__(self, rtsp_url):
        super().__init__()
        self.rtsp_url = rtsp_url
        self.stop_flag = False
        self.current_frame = None
        self.frame_timestamp = None
        self.frame_lock = threading.Lock()
        self.cap = None

    def run(self):
        print(f"Attempting to open RTSP stream at {self.rtsp_url}")
        self.cap = cv2.VideoCapture(self.rtsp_url)

        if not self.cap.isOpened():
            print(f"Error: Could not open RTSP stream at {self.rtsp_url}. Please check URL and camera connection.")
            self.stop_flag = True # Stop the thread if stream cannot be opened
            return
        else:
            print(f"RTSP stream opened successfully: {self.rtsp_url}")

        while not self.stop_flag:
            ret, frame = self.cap.read()
            if not ret:
                print("Warning: Could not read frame. Attempting to re-open stream...")
                self.cap.release()
                time.sleep(1) # Wait before retrying
                self.cap = cv2.VideoCapture(self.rtsp_url)
                if not self.cap.isOpened():
                    print(f"Error: Failed to re-open RTSP stream at {self.rtsp_url}. Stopping stream thread.")
                    break # Exit loop if re-opening fails
                continue
            
            timestamp = time.perf_counter() * 1000 # Convert to milliseconds

            with self.frame_lock:
                self.current_frame = frame.copy()
                self.frame_timestamp = timestamp

        if self.cap:
            self.cap.release()
        print("RTSP stream stopped.")

    def get_current_frame_with_timestamp(self):
        with self.frame_lock:
            frame = self.current_frame.copy() if self.current_frame is not None else None
            timestamp = self.frame_timestamp
        return frame, timestamp

    def start_stream(self):
        self.stop_flag = False
        self.start()

    def stop_stream(self):
        self.stop_flag = True
        self.join() # Wait for the thread to finish
