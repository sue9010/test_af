## Bug Log

### 2025년 8월 5일

**버그:** `AttributeError: 'NewCameraAPI' object has no attribute 'focus_out_start'` 발생.

**원인:** `project/control/autofocus_worker.py`에서 `NewCameraAPI` 객체의 `focus_out_start` 및 `focus_in_start` 메서드를 호출했으나, `NewCameraAPI`에는 해당 메서드가 없고 `focus_start` 메서드에 `direction` 인자를 사용하여 초점 방향을 제어해야 함.

**수정:** `project/control/autofocus_worker.py` 파일의 `run` 메서드에서 `self.camera_api.focus_out_start(speed=...)` 호출을 `self.camera_api.focus_start(direction='out', speed=...)`로, `self.camera_api.focus_in_start(speed=...)` 호출을 `self.camera_api.focus_start(direction='in', speed=...)`로 변경하여 `NewCameraAPI`의 올바른 API 사용법을 따르도록 수정함.

### 2025년 8월 5일 (추가 수정)

**버그:** `autofocus_worker.py`에서 `OldCameraAPI`의 `focus_start` 메서드를 호출할 때 `speed` 인자가 전달되어 `TypeError`가 발생할 수 있음. 또한 `direction` 인자(`'in'`, `'out'`)가 `OldCameraAPI`의 `focus_start`에서 기대하는 형식(`near`, `far`)과 다름.

**원인:** `OldCameraAPI.focus_start` 메서드가 `speed` 인자를 받지 않고, `direction` 인자의 매핑이 필요함.

**수정:** `project/control/api_gu.py` 파일의 `OldCameraAPI.focus_start` 메서드 시그니처에 `speed=None`을 추가하여 `speed` 인자를 받도록 하고, `direction` 인자(`'in'`, `'out'`)를 구형 카메라 API에 맞는 `near` 또는 `far`로 매핑하는 로직을 추가함.

### 2025년 8월 5일 (추가 수정)

**버그:** `AttributeError: 'AutoFocusWorker' object has no attribute 'calculate_laplacian_variance'` 발생.

**원인:** `AutoFocusWorker` 클래스 내의 선명도 측정 함수들이 인스턴스 메서드로 호출되었으나, 이들은 인스턴스 속성을 사용하지 않으므로 정적 메서드로 정의하는 것이 더 적절함. 잘못된 참조 방식이 오류를 유발함.

**수정:** `project/control/autofocus_worker.py` 파일의 `calculate_laplacian_variance`, `calculate_tenengrad`, `calculate_brenner`, `calculate_luminance_variance` 함수들을 `@staticmethod`로 변경하고, `run` 메서드 내에서 이 함수들을 `AutoFocusWorker.calculate_...` 형태로 호출하도록 수정함.

### 2025년 8월 5일 (추가 수정)

**버그:** `project/control/autofocus_worker.py` 파일의 `run` 메서드 내에 중복된 코드 블록이 존재하여 불필요한 코드 실행 및 혼란을 야기함.

**원인:** 코드 작성 중 복사-붙여넣기 오류로 인해 `run` 메서드 내의 특정 로직이 두 번 반복됨.

**수정:** `project/control/autofocus_worker.py` 파일에서 중복된 코드 블록을 제거함.

### 2025년 8월 5일 (추가 수정)

**버그:** `project/control/autofocus_worker.py`에서 `status_message_signal.emit`으로 전송되는 메시지가 UI에서 잘려 보임.

**원인:** `QLabel`의 공간 제약으로 인해 긴 텍스트가 한 줄에 표시될 때 잘림.

**수정:** `project/control/autofocus_worker.py` 파일의 `status_message_signal.emit` 호출 부분에 HTML `<br>` 태그를 사용하여 메시지를 두 줄로 나누어 표시하도록 수정함.

### 2025년 8월 6일

**버그:** `AttributeError: module 'numpy' has no attribute 'RankWarning'` 발생.

**원인:** `autofocus_worker.py`에서 `np.RankWarning`을 사용하려고 시도했으나, 최신 NumPy 버전에서는 해당 경고가 제거되어 속성 접근 시 오류가 발생함.

**수정:** `warnings` 모듈을 사용하여 특정 경고를 무시하려던 코드를 제거하고, `np.polyfit` 호출을 `try...except` 블록으로 감싸 `np.linalg.LinAlgError`와 `np.RankWarning`을 함께 처리하도록 수정함. 이로써 NumPy 버전에 상관없이 안정적으로 동작하도록 개선함.