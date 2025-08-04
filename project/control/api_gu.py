import requests
import time
from PyQt5.QtCore import QRunnable, QThreadPool
from config.camera_type import OLD_CAMERA

class ContinuousCommandWorker(QRunnable):
    def __init__(self, url, auth):
        super().__init__()
        self.url = url
        self.auth = auth
        self._is_running = True

    def run(self):
        # 세션을 한 번만 생성하여 연결 오버헤드를 줄입니다.
        with requests.Session() as s:
            s.auth = self.auth
            s.headers.update({'Connection': 'close'}) # 세션이 끝나면 연결을 닫도록 설정
            while self._is_running:
                try:
                    s.get(self.url, timeout=0.5)
                except requests.exceptions.RequestException as e:
                    # 루프가 중지되면 에러가 발생할 수 있으므로, 실행 중일 때만 출력
                    if self._is_running:
                        print(f"Error in continuous command worker: {e}")
                time.sleep(0.2)

    def stop(self):
        self._is_running = False

class SingleShotCommandWorker(QRunnable):
    def __init__(self, url, auth):
        super().__init__()
        self.url = url
        self.auth = auth

    def run(self):
        try:
            # 매번 새로운 연결을 생성하고 사용 후 즉시 닫도록 설정
            with requests.Session() as s:
                s.headers.update({'Connection': 'close'})
                s.get(self.url, auth=self.auth, timeout=5)
        except requests.exceptions.RequestException as e:
            print(f"Error in single shot command worker: {e}")

class OldCameraAPI:
    def __init__(self, ip, user_id, password):
        self.ip = ip
        self.user_id = user_id
        self.password = password
        self.auth = (user_id, password)
        self.thread_pool = QThreadPool()
        self.continuous_worker = None

    def _execute_single_command(self, url):
        worker = SingleShotCommandWorker(url, self.auth)
        self.thread_pool.start(worker)

    def _start_continuous_command(self, url):
        if self.continuous_worker:
            self.continuous_worker.stop()
        
        self.continuous_worker = ContinuousCommandWorker(url, self.auth)
        self.thread_pool.start(self.continuous_worker)

    def _stop_continuous_command(self, stop_url):
        if self.continuous_worker:
            self.continuous_worker.stop()
        
        self._execute_single_command(stop_url)

    def nuc_at_once(self):
        url = OLD_CAMERA["nuc_url"].format(ip=self.ip)
        self._execute_single_command(url)

    def focus_start(self, direction):
        url = OLD_CAMERA["focus_start_url"].format(ip=self.ip, direction=direction)
        self._start_continuous_command(url)

    def focus_stop(self):
        url = OLD_CAMERA["focus_stop_url"].format(ip=self.ip)
        self._stop_continuous_command(url)

    def zoom_start(self, direction):
        url = OLD_CAMERA["zoom_start_url"].format(ip=self.ip, direction=direction)
        self._start_continuous_command(url)

    def zoom_stop(self):
        url = OLD_CAMERA["zoom_stop_url"].format(ip=self.ip)
        self._stop_continuous_command(url)