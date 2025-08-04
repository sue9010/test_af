# Task: AutoFocus 기능 구현

## 개요 (Overview)
사용자가 "AutoFocus" 버튼을 클릭하면, 프로그램이 자동으로 최적의 초점을 맞추는 기능을 추가합니다. 이 기능은 OpenCV를 사용하여 실시간 비디오 프레임의 선명도(Edge 값)를 측정하고, 이 값이 가장 높은 지점을 찾아 카메라의 초점을 고정시키는 방식으로 동작합니다.

## 세부 구현 계획 (Detailed Implementation Plan)

### 1. UI 변경 (`project/ui/window_main.py`)
- "Control" 그룹 박스 내부에 "AutoFocus" QPushButton을 추가합니다.
- 이 버튼을 클릭하면 `start_autofocus` 메서드가 호출되도록 연결합니다.
- AutoFocus가 진행되는 동안에는 다른 제어 버튼들(Focus, Zoom, NUC, AutoFocus)을 비활성화하여 사용자 입력을 막고, 완료되면 다시 활성화합니다.

### 2. 초점 측정 로직 추가
- 비디오 프레임의 선명도를 계산하는 함수를 구현합니다.
- **알고리즘:** `cv2.Laplacian`을 사용하여 이미지의 라플라시안 분산(Laplacian variance)을 계산합니다. 이 값은 이미지에 Edge가 얼마나 많은지를 나타내는 척도로, 선명도를 판단하는 데 효과적입니다. 값이 높을수록 이미지가 선명하다는 의미입니다.

### 3. AutoFocus 실행 로직 구현 (`AutoFocusWorker`)
- UI가 멈추는 것을 방지하기 위해, AutoFocus 프로세스는 별도의 `QThread` 또는 `QRunnable`에서 비동기적으로 실행되어야 합니다. (`AutoFocusWorker` 클래스 신규 생성)
- **작동 순서:**
    1. **초기화:** `max_sharpness` (최대 선명도) 변수를 0으로, `best_focus_position` (최적 위치) 변수를 초기값으로 설정합니다.
    2. **스캔 시작:** 카메라의 초점을 한쪽 끝(예: 'out')으로 이동시킨 후, 반대 방향('in')으로 일정 간격(step)으로 이동을 시작합니다.
    3. **측정 및 비교:** 각 스텝마다 다음을 반복합니다.
        - `rtsp_streamer`로부터 현재 비디오 프레임을 가져옵니다.
        - 가져온 프레임의 선명도를 계산합니다.
        - 계산된 선명도가 `max_sharpness`보다 높으면, `max_sharpness` 값을 업데이트하고 현재 위치를 `best_focus_position`으로 저장합니다.
    4. **스캔 종료:** 정해진 범위의 스캔이 끝나면 초점 이동을 멈춥니다.
    5. **최적 위치로 복귀:** 저장된 `best_focus_position`으로 초점을 다시 이동시킵니다.
    6. **완료 신호:** 작업이 완료되면 UI 스레드에 신호(signal)를 보내 종료되었음을 알립니다.

### 4. `RTSPStreamer` 수정 (`project/rtsp/rtsp_streamer.py`)
- `AutoFocusWorker`가 현재 프레임에 접근할 수 있도록, `RTSPStreamer`에 현재 프레임을 반환하는 메서드(예: `get_current_frame()`)를 추가합니다. 스레드 간의 안전한 데이터 접근을 위해 `QMutex`를 사용하여 프레임 데이터 접근을 보호해야 합니다.

### 5. `MainWindow`와 연동 (`project/ui/window_main.py`)
- `start_autofocus` 메서드에서 `AutoFocusWorker`를 생성하고 시작합니다.
- `AutoFocusWorker`로부터 완료 신호를 받으면, 비활성화했던 컨트롤 버튼들을 다시 활성화하고 사용자에게 AutoFocus가 완료되었음을 알립니다(예: `QMessageBox` 또는 상태 표시줄 메시지).

## 수정/추가될 파일 (Files to be Modified/Added)

- **`project/ui/window_main.py` (수정):**
    - "AutoFocus" 버튼 추가 및 관련 메서드(`start_autofocus`, `on_autofocus_finished`) 구현.
- **`project/control/autofocus_worker.py` (신규):**
    - `QThread`를 상속받아 실제 AutoFocus 로직을 수행하는 워커 클래스 작성.
- **`project/rtsp/rtsp_streamer.py` (수정):**
    - 외부에서 현재 프레임을 안전하게 가져갈 수 있는 `get_current_frame()` 메서드 추가.

## 예상되는 어려움 (Potential Challenges)
- **타이밍 문제:** 카메라 하드웨어의 초점 이동 속도와 프레임 수신 속도 간의 동기화가 필요합니다. 초점 이동 후 프레임이 안정화될 때까지 잠시 대기하는 시간이 필요할 수 있습니다.
- **최적 위치 복귀의 정확성:** 카메라 API가 현재 초점 위치를 값으로 반환하지 않기 때문에, 스캔을 통해 찾은 최적의 위치로 정확히 돌아가는 데 약간의 오차가 발생할 수 있습니다. 스텝 수와 이동 시간으로 위치를 추정해야 합니다.
- **조명 조건:** 조명이 어두운 환경에서는 전반적인 선명도 값이 낮아 최적점을 찾는 것이 어려울 수 있습니다.
