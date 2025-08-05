## Task: 열화상 카메라 자동 초점 (Autofocus) 기능 구현

**목표:**
열화상 카메라 영상 분석을 기반으로 자동 초점 기능을 구현하고, UI를 통해 초점 선명도 측정 방식을 선택하고 관련 파라미터를 제어할 수 있도록 한다.

**세부 계획:**

1.  **UI 수정 (`project/ui/window_main.py`)**:
    *   "Control" 그룹 내에 "Autofocus" 섹션 추가. **[완료]**
    *   "Autofocus" 섹션 내에 "Auto Focus" 버튼 추가. **[완료]**
    *   "Autofocus" 섹션 내에 초점 선명도 측정 방식 선택을 위한 라디오 버튼 4개 추가: **[완료]**
        *   라플라시안 분산 (Laplacian Variance)
        *   테네그라드 (Tenengrad)
        *   브레너 (Brenner)
        *   밝기 분산 (Variance of Luminance)
    *   각 방식별 파라미터 제어를 위한 UI 요소 추가 (예: `QLineEdit` 또는 `QSlider`).
        *   **라플라시안 분산**: 특별한 파라미터 없음 (커널 크기 등은 고정).
        *   **테네그라드**: 특별한 파라미터 없음 (Sobel 커널 크기 등은 고정).
        *   **브레너**: 특별한 파라미터 없음.
        *   **밝기 분산**: 특별한 파라미터 없음.
        *   `max_focus_steps` 및 `focus_move_duration_ms` 제어 UI 추가. **[완료]**
        *   `focus_scan_speed` 제어 UI 추가. **[완료]**
    *   자동 초점 진행 상태를 표시할 `QStatusBar` 또는 `QLabel` 추가. **[완료]**

2.  **자동 초점 로직 구현**:
    *   **`AutoFocusWorker` 클래스 생성 (`project/control/autofocus_worker.py`)**: **[완료]**
        *   `QThread` 또는 `QRunnable`을 상속받아 백그라운드에서 실행.
        *   `rtsp_streamer`에서 비디오 프레임을 받아옴.
        *   선택된 초점 선명도 측정 방식에 따라 프레임의 선명도 값 계산.
        *   계산된 선명도 값을 기반으로 `camera_api`의 `focus_in_start`, `focus_out_start`, `focus_stop` 메서드를 호출하여 초점 모터 제어.
        *   자동 초점 진행 상황 및 결과(`sharpness_value`, `status_message`)를 UI로 전달하기 위한 시그널 정의.
    *   **초점 선명도 측정 함수 구현**:
        *   `calculate_laplacian_variance(frame)` **[완료]**
        *   `calculate_tenengrad(frame)` **[완료]**
        *   `calculate_brenner(frame)` **[완료]**
        *   `calculate_luminance_variance(frame)` **[완료]**
        *   이 함수들은 `cv2`를 사용하여 이미지 처리 수행.

3.  **`MainWindow`와 `AutoFocusWorker` 연동**:
    *   `MainWindow`에서 "Auto Focus" 버튼 클릭 시 `AutoFocusWorker` 인스턴스 생성 및 시작. **[완료]**
    *   `AutoFocusWorker`의 시그널을 `MainWindow`의 슬롯에 연결하여 UI 업데이트. **[완료]**
    *   카메라 연결/해제 시 `AutoFocusWorker`의 생명 주기 관리. **[완료]**

4.  **테스트 및 검증**:
    *   실제 열화상 카메라 또는 시뮬레이션 환경에서 자동 초점 기능 테스트.
    *   각 초점 선명도 측정 방식의 성능 비교 및 최적화.

**예상되는 변경 파일:**
*   `task.md` (현재 파일)
*   `project/ui/window_main.py` (UI 변경 및 자동 초점 로직 연동)
*   `project/control/autofocus_worker.py` (새로운 파일, 자동 초점 로직 구현)
*   `project/rtsp/rtsp_streamer.py` (필요시 프레임 접근 방식 수정)
*   `buglog.md` (버그 발생 시 기록)
