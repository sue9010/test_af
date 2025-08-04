프로그래밍 태스크 상세 계획서: IP 카메라 영상 및 제어 프로그램
1. 프로젝트 목표
Windows용 IP 카메라 제어 프로그램을 개발합니다. 이 프로그램은 구형 및 신형 두 종류의 IP 카메라에 연결하여 실시간 영상을 표시하고, NUC, Focus, Zoom 기능을 HTTP API를 통해 제어하는 것을 목표로 합니다.
pip 설치 및 프로그램 실행은 반드시 venv 환경에서 해야 한다.
각 task가 완료되면 task.md 파일에 완료 여부 및 어떻게 작성했는지를 표시해야 한다.

2. 환경 설정 및 파일 구조
2.1. 개발 환경 설정
Task 1.1: Python 3.13.2가 설치되어 있는지 확인합니다. - 완료

Task 1.2: 프로젝트에 필요한 라이브러리를 설치합니다. - 완료 (venv 환경에 PyQt5, opencv-python, requests 설치)

PyQt5 설치: pip install PyQt5

OpenCV 설치 (FFmpeg 포함): pip install opencv-python

Requests 설치: pip install requests

2.2. 파일 및 디렉토리 구조 생성
Task 2.1: 프로젝트의 최상위 디렉토리 project/를 생성합니다. - 완료

Task 2.2: 다음 구조에 따라 하위 디렉토리와 파일을 생성합니다. - 완료

3. UI 개발 (ui/window_main.py) - 완료
3.1. 메인 윈도우 및 레이아웃 - 완료
Task 3.1.1: QMainWindow를 상속받는 MainWindow 클래스를 생성했습니다.

Task 3.1.2: 메인 윈도우의 제목을 "IP Camera Control Program"으로 설정했습니다.

Task 3.1.3: 윈도우 크기를 고정(resizable=False)하고, 최소화/닫기 버튼만 있도록 설정했습니다.
    **[수정 및 시행착오]**
    *   **문제:** 초기에는 `setFixedSize`로 창 크기를 고정했으나, 사용자 요청에 따라 최대화 상태로 시작하도록 변경했습니다.
    *   **수정:** `window_main.py`에서 `setFixedSize`를 제거하고, `main.py`에서 `main_window.showMaximized()`를 호출하도록 변경했습니다.
    *   **문제:** `QWindowsWindow::setGeometry` 경고 메시지가 출력되었습니다.
    *   **원인:** 이는 Qt가 요청한 크기와 운영체제가 실제로 할당한 크기 간의 미세한 차이로 인한 정보성 경고이며, 기능상 문제는 아닙니다.

Task 3.1.4: QHBoxLayout을 사용하여 좌측 영상 패널과 우측 제어 패널을 배치했습니다.

Task 3.1.5: 왼쪽 패널에 QLabel을 배치하여 영상이 표시되도록 하고, 유연한 크기 조정을 설정했습니다.

Task 3.1.6: 오른쪽 패널은 QVBoxLayout을 사용하고 너비를 200px로 고정했습니다.

3.2. 오른쪽 패널 위젯 구현 - 완료
Task 3.2.1: IP, ID, PW 입력을 위한 QLineEdit와 QLabel을 생성했습니다.

Task 3.2.2: 구형/신형 선택을 위한 QRadioButton을 QButtonGroup으로 묶고, 신형을 기본값으로 설정했습니다.

Task 3.2.3: "연결" 버튼을 생성하고 connect_camera 메서드에 연결했습니다.

Task 3.2.4: "연결 해제" 버튼을 생성하고 disconnect_camera 메서드에 연결했습니다. 연결 상태에 따라 "연결" 버튼과 "연결 해제" 버튼의 활성화/비활성화 상태를 토글하도록 구현했습니다.

Task 3.2.5: "NUC" 버튼을 생성하고 nuc_at_once 메서드에 연결했습니다.

Task 3.2.6: "Focus In/Out" 버튼을 생성하고 pressed/released 시그널을 각각 focus_start/focus_stop 메서드에 연결했습니다.

Task 3.2.7: "Zoom In/Out" 버튼을 생성하고 pressed/released 시그널을 각각 zoom_start/zoom_stop 메서드에 연결했습니다.

Task 3.2.8: mousePressed와 mouseReleased 이벤트를 사용하여 시작/정지 명령을 구현했습니다.

Task 3.2.9: `credentials.json` 파일을 사용하여 IP, ID, 비밀번호 및 카메라 유형을 저장하고 불러오는 기능을 구현했습니다. 애플리케이션 시작 시 저장된 정보를 자동으로 로드하고, 연결 성공 시 현재 정보를 저장합니다.

Task 3.2.10: 현재 연결된 IP, ID, 비밀번호 및 카메라 유형을 UI에 표시하는 기능을 추가했습니다. "현재 연결 정보" 그룹 박스를 추가하고, 그 안에 IP, ID, PW, 카메라 유형을 표시할 `QLabel` 위젯들을 추가했습니다. `load_credentials`, `connect_camera`, `disconnect_camera` 메서드에서 이 라벨들을 업데이트하도록 수정했습니다. 비밀번호는 보안을 위해 `*`로 표시됩니다.

Task 3.2.11: Focus 및 Zoom 속도 조절을 위한 `QSlider` 위젯과 해당 라벨을 추가했습니다. `focus_in_start`, `focus_out_start`, `zoom_in_start`, `zoom_out_start` 메서드가 슬라이더의 속도 값을 사용하도록 수정했습니다. `control/api_gu.py`와 `control/api_new.py`의 `focus_start` 및 `zoom_start` 메서드가 `speed` 매개변수를 받도록 수정했습니다. `config/camera_type.py`의 `NEW_CAMERA` 딕셔너리에 `focusspeed`와 `zoomspeed` 매개변수를 추가했습니다.

4. 핵심 로직 및 통합 (main.py) - 완료
4.1. 애플리케이션 시작 - 완료
Task 4.1.1: QApplication 인스턴스를 생성했습니다.

Task 4.1.2: MainWindow 인스턴스를 생성하고 표시했습니다.

Task 4.1.3: sys.exit(app.exec_())를 호출하여 이벤트 루프를 시작했습니다.
    **[수정 및 시행착오]**
    *   **문제:** `qt.qpa.plugin: Could not find the Qt platform plugin "windows"` 오류 발생.
    *   **원인:** PyQt가 플랫폼 플러그인을 찾지 못하는 문제.
    *   **수정:** `main.py`에 `QT_QPA_PLATFORM_PLUGIN_PATH` 환경 변수를 설정하여 PyQt 플러그인 경로를 명시했습니다.

Task 4.1.4: `main.py` 파일에 `project` 디렉토리를 `sys.path`에 추가하여 `ModuleNotFoundError`를 해결했습니다.

4.2. UI-기능 연결 - 완료
Task 4.2.1: MainWindow 클래스에 버튼 이벤트를 처리할 메서드들을 모두 정의했습니다.

Task 4.2.2: connect_camera 메서드에서 입력된 정보를 가져오도록 구현했습니다.

Task 4.2.3: 선택된 카메라 종류에 따라 RTSPStreamer와 해당 API 객체를 초기화하도록 구현했습니다.

Task 4.2.4: connect_camera 메서드에 IP, ID, 비밀번호 유효성 검사 로직을 추가하여, 입력되지 않았을 경우 경고창을 띄우도록 구현했습니다.

Task 4.2.5: `OldCameraAPI`와 `NewCameraAPI` 클래스에 `_send_sync_request` 메서드를 추가하고, `nuc_at_once` 메서드가 이를 사용하여 API 통신 성공 여부를 반환하도록 수정했습니다. `verify_credentials` 메서드는 `nuc_at_once`의 반환값을 직접 사용하여 HTTP 요청을 통해 ID/PW가 올바른지 확인하도록 구현했습니다. 유효성 검사 실패 시 경고창을 띄우고 연결을 중단합니다.

5. RTSP 스트리밍 (rtsp/rtsp_streamer.py) - 완료
5.1. RTSPStreamer 클래스 구현 - 완료
Task 5.1.1: QThread를 상속받는 RTSPStreamer 클래스를 정의했습니다.

Task 5.1.2: run 메서드 내에서 cv2.VideoCapture를 사용하여 RTSP 스트림을 읽는 루프를 구현했습니다.

Task 5.1.3: self.stop_flag를 사용하여 스레드를 안전하게 종료하는 로직을 추가했습니다.

Task 5.1.4: cv2.VideoCapture()를 사용하여 비디오 스트림을 열었습니다.
    **[수정 및 시행착오]**
    *   **문제:** 신형 카메라 영상이 출력되지 않고 `Error: Could not open RTSP stream` 메시지가 출력되었습니다.
    *   **원인:** OpenCV `VideoCapture`의 RTSP 스트림 처리 방식 문제 또는 버퍼 부족. `cv2.CAP_PROP_RTMP_LIVE` 등 특정 속성이 설치된 OpenCV 버전과 호환되지 않는 문제도 있었습니다.
    *   **수정:**
        *   `rtsp_streamer.py`에서 `cv2.VideoCapture`에 직접 옵션을 전달하는 방식을 제거했습니다.
        *   `main.py`에서 `OPENCV_FFMPEG_CAPTURE_OPTIONS` 환경 변수를 `rtsp_transport;tcp|buffer_size;4096000`으로 설정하여 RTSP 스트림을 TCP로 강제하고 버퍼 크기를 늘렸습니다.

Task 5.1.5: 프레임 읽기 실패 시 재시도 로직을 추가했습니다.

Task 5.1.6: 읽어온 프레임을 QImage로 변환하고, pyqtSignal(QPixmap)을 사용하여 UI로 전달하도록 구현했습니다.

Task 5.1.7: UI의 QLabel 크기에 맞춰 영상 비율을 유지하며 크기를 조정하는 로직을 추가했습니다.

Task 5.1.8: 남는 공간에 검은색 여백(padding)을 추가하는 로직을 구현했습니다.

Task 5.1.9: start_stream()과 stop_stream() 메서드를 구현하여 외부에서 스레드를 제어할 수 있도록 했습니다.

6. 카메라 API 제어 (control/api_gu.py, control/api_new.py) - 완료
6.1. 공통 기능 (config/camera_type.py 포함) - 완료
Task 6.1.1: config/camera_type.py에 카메라 종류별 URL 상수를 정의했습니다.
    **[수정 및 시행착오]**
    *   **문제:** `readme.md`에 신형 카메라의 제어 포트가 60110으로 잘못 명시되어 있었습니다. 실제 API 문서를 확인한 결과 80번 포트를 사용했습니다.
    *   **수정:** `config/camera_type.py`에서 신형 카메라의 모든 HTTP API URL에서 포트 번호 `60110`을 제거했습니다. `readme.md`의 해당 정보도 `(port 80)`으로 수정했습니다.

Task 6.1.2: requests 라이브러리를 사용하여 HTTP GET 요청을 보내는 내부 함수(_send_request)를 각 API 클래스에 정의했습니다.
    **[수정 및 시행착오]**
    *   **문제:** Focus/Zoom 버튼 클릭 시 프로그램이 멈추는 현상 발생.
    *   **원인:** 초기에는 `QThread`를 사용했으나, 스레드 종료를 기다리는 `self.worker.wait()` 호출이 UI 스레드를 블로킹했습니다. 또한, 카메라가 연속적인 명령을 요구하는데 단일 명령만 전송했습니다.
    *   **수정:**
        *   `_send_request`에서 `self.worker.wait()` 호출을 제거하여 UI 블로킹을 방지했습니다.
        *   `ContinuousCommandWorker` (QRunnable 기반)를 도입하여 버튼이 눌려있는 동안 주기적으로 명령을 전송하도록 했습니다. `SingleShotCommandWorker`는 단일 명령 전송에 사용합니다.
        *   `requests.Session()`을 사용하여 연결 오버헤드를 줄이고, 각 요청 후 `Connection: close` 헤더를 설정하여 연결을 즉시 닫도록 했습니다. 이는 카메라의 제한된 동시 연결 처리 능력에 대응하기 위함입니다.

6.2. 구형 카메라 API (control/api_gu.py) - 완료
Task 6.2.1: OldCameraAPI 클래스를 정의하고, 생성자에서 IP, ID, PW를 받도록 했습니다.

Task 6.2.2 ~ 6.2.6: NUC, Focus, Zoom 시작/정지 메서드를 각각의 API URL을 호출하도록 구현했습니다.

6.3. 신형 카메라 API (control/api_new.py) - 완료
Task 6.3.1: NewCameraAPI 클래스를 정의하고, 생성자에서 IP, ID, PW를 받도록 했습니다.

Task 6.3.2 ~ 6.3.6: NUC, Focus, Zoom 시작/정지 메서드를 각각의 API URL을 호출하도록 구현했습니다.
    **[수정 및 시행착오]**
    *   **문제:** `NameError: name 'NEW_CAMERA' is not defined` 오류 발생.
    *   **원인:** `api_new.py` 및 `api_gu.py` 파일에서 `config.camera_type`의 `NEW_CAMERA` 및 `OLD_CAMERA` 상수를 임포트하지 않았습니다.
    *   **수정:** 누락된 임포트 구문을 추가했습니다.
    *   **문제:** "API 로그인이 실패했습니다. 제어 기능이 비활성화됩니다." 메시지 출력 및 제어 기능 비활성화.
    *   **원인:** 신형 카메라의 API 문서(`HTTP_API_Network_Ver1.23.pdf`)에는 명시적인 `login` API가 없으며, 각 API 호출 시 `id`와 `passwd`를 URL 파라미터로 함께 보내는 방식이었습니다. 이전에 추가했던 `login()` 메서드는 존재하지 않는 API를 호출하여 404 오류를 발생시켰습니다.
    *   **수정:**
        *   `config/camera_type.py`에서 `login_url`을 제거했습니다.
        *   `api_new.py`에서 `login()` 메서드를 제거하고, 각 API 호출 URL에 `id`와 `passwd`를 직접 포함하도록 수정했습니다.
        *   `ui/window_main.py`에서 `NewCameraAPI`의 `login()` 호출 부분을 제거하고, `NewCameraAPI` 객체 생성 시 제어 그룹을 바로 활성화하도록 변경했습니다.

7. 제외 기능 - 완료
Task 7.1: 온도 데이터 TCP 수신 기능은 구현에서 제외되었습니다.

8. 전체 통합 및 에러 처리 - 완료
Task 8.1: main.py와 ui/window_main.py에서 모든 클래스를 import하여 통합했습니다.

Task 8.2: IP 주소 미입력 시 QMessageBox를 통해 에러 메시지를 표시하도록 구현했습니다. API 통신 오류는 콘솔에 출력됩니다.

Task 8.3: 프로그램 종료 시 closeEvent를 오버라이드하여 RTSPStreamer 스레드가 안전하게 종료되도록 로직을 추가했습니다.
    **[수정 및 시행착오]**
    *   **문제:** `QThread: Destroyed while thread is still running` 경고 메시지가 프로그램 종료 시 발생했습니다.
    *   **원인:** `QThread`가 완전히 종료되기 전에 프로그램이 종료되거나, `SingleShotCommandWorker`와 같은 스레드가 완료되지 않은 상태에서 종료될 수 있기 때문입니다.
    *   **수정:** `api_new.py` 및 `api_gu.py`에서 `QThread` 대신 `QRunnable`과 `QThreadPool`을 사용하여 스레드를 관리하도록 변경했습니다. `window_main.py`의 `closeEvent`에서는 `camera_api`의 `continuous_worker`만 명시적으로 중지하도록 간소화했습니다.

9. 버그 수정 및 개선 - 완료
Task 9.1: `ui/window_main.py` 파일의 `CREDENTIALS_FILE` 경로에서 `SyntaxWarning`이 발생하지 않도록 백슬래시를 슬래시로 변경했습니다.

Task 9.2: `control/api_gu.py`와 `control/api_new.py` 파일의 `zoom_stop` 메서드에서 존재하지 않는 `_send_request` 대신 올바른 `_send_sync_request` 메서드를 호출하도록 수정했습니다.

Task 9.3: `control/api_gu.py`와 `control/api_new.py` 파일의 `zoom_stop` 메서드가 `_stop_continuous_command`를 호출하도록 수정하여, Focus/Zoom 버튼에서 손을 떼면 모터가 멈추도록 했습니다.
