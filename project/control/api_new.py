import requests
import time
from PyQt5.QtCore import QRunnable, QThreadPool
from config.camera_type import NEW_CAMERA

class ContinuousCommandWorker(QRunnable):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self._is_running = True

    def run(self):
        with requests.Session() as s:
            s.headers.update({'Connection': 'close'})
            while self._is_running:
                try:
                    s.get(self.url, timeout=0.5)
                except requests.exceptions.RequestException as e:
                    if self._is_running:
                        print(f"Error in continuous command worker: {e}")
                time.sleep(0.2)

    def stop(self):
        self._is_running = False

class SingleShotCommandWorker(QRunnable):
    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            with requests.Session() as s:
                s.headers.update({'Connection': 'close'})
                s.get(self.url, timeout=5)
        except requests.exceptions.RequestException as e:
            print(f"Error in single shot command worker: {e}")

class NewCameraAPI:
    def __init__(self, ip, user_id, password):
        self.ip = ip
        self.user_id = user_id
        self.password = password
        self.thread_pool = QThreadPool()
        self.continuous_worker = None

    def close(self):
        pass

    def _execute_single_command(self, url):
        worker = SingleShotCommandWorker(url)
        self.thread_pool.start(worker)

    def _start_continuous_command(self, url):
        if self.continuous_worker:
            self.continuous_worker.stop()
        
        self.continuous_worker = ContinuousCommandWorker(url)
        self.thread_pool.start(self.continuous_worker)

    def _stop_continuous_command(self, stop_url):
        if self.continuous_worker:
            self.continuous_worker.stop()
        
        self._execute_single_command(stop_url)

    def _send_sync_request(self, url):
        try:
            with requests.Session() as s:
                s.headers.update({'Connection': 'close'})
                response = s.get(url, timeout=5)
                response.raise_for_status()  # Raises HTTPError for bad responses (4xx or 5xx)
            return True
        except requests.exceptions.RequestException as e:
            print(f"API request failed for {url}: {e}")
            return False

    def nuc_at_once(self):
        url = NEW_CAMERA["nuc_url"].format(ip=self.ip, user_id=self.user_id, password=self.password)
        return self._send_sync_request(url)

    def focus_start(self, direction, speed=50):
        url = NEW_CAMERA["focus_start_url"].format(ip=self.ip, user_id=self.user_id, password=self.password, direction=direction, focusspeed=speed)
        self._start_continuous_command(url)

    def focus_stop(self):
        url = NEW_CAMERA["focus_stop_url"].format(ip=self.ip, user_id=self.user_id, password=self.password)
        self._stop_continuous_command(url)

    def zoom_start(self, direction, speed=50):
        url = NEW_CAMERA["zoom_start_url"].format(ip=self.ip, user_id=self.user_id, password=self.password, direction=direction, zoomspeed=speed)
        self._start_continuous_command(url)

    def zoom_stop(self):
        url = NEW_CAMERA["zoom_stop_url"].format(ip=self.ip, user_id=self.user_id, password=self.password)
        self._stop_continuous_command(url)

    def verify_credentials(self):
        print("Verifying credentials for NewCameraAPI...")
        # NUC 명령을 통해 API 통신이 정상적인지 확인
        # _send_request가 성공 시 True, 실패 시 False를 반환하므로 이를 활용
        success = self.nuc_at_once()
        if success:
            print("NewCameraAPI credentials verified successfully.")
            return True
        else:
            print("NewCameraAPI credentials verification failed: NUC command failed.")
            return False