## Task: 열화상 카메라 자동 초점 (Autofocus) 기능 구현

### ✅ UI 및 자동 초점 로직 통합 [완료]
* `1_test_autofocus.py`의 적응형 초점 탐색 알고리즘 및 로깅/저장 로직을 `autofocus_ui_tk.py`로 통합하고, `1_test_autofocus.py` 파일을 삭제함.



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

# Autofocus 기능 개선을 위한 작업 목록

## 목표
기존 autofocus_worker.py의 초점 정확도를 향상시키기 위해 다음 항목을 순차적으로 개선한다. RTSP 영상 지연 보정, 프레임 안정화 시간 확보, 그리고 선명도 변화 패턴 분석을 통한 최적 초점 위치 추정 기능을 추가한다.

---

## 📌 Task 1. 영상 프레임 안정화 대기 시간 추가 [완료]

### 설명:
초점 모터를 정지한 직후 바로 프레임을 가져오지 않고, **100~200ms 정도 대기한 후** 안정된 프레임을 가져오도록 수정.

### 작업 지시:
- focus_stop() 호출 이후 `msleep(100)` 코드 추가
- 기존 100ms가 있다면, 이를 명시적으로 `frame_stabilize_delay_ms` 변수로 설정하고 조절 가능하도록 변경
- `frame = rtsp_streamer.get_current_frame()` 호출 전에 `msleep(frame_stabilize_delay_ms)` 적용

---

## 📌 Task 2. 프레임 타임스탬프 검사 및 스킵 기능 추가 [완료]

### 설명:
`get_current_frame()` 결과가 너무 오래된 프레임일 경우 스킵하도록 구현. 영상 딜레이가 있는 경우 잘못된 초점 평가로 이어지는 것을 방지함.

### 작업 지시:
- RTSP 스트리머의 `get_current_frame()` 함수가 `frame, timestamp` 형태로 리턴되도록 수정 (또는 래퍼 함수 작성)
- 현재 시각 기준으로 1초 이상 지난 프레임이면 무시 (`if now - timestamp > 1000ms`)
- 프레임 무효 시 `continue`하고 상태 메시지 출력

---

## 📌 Task 3. Sharpness 기록 배열화 및 추세 분석 기능 추가 [완료]

### 설명:
스캔 중 측정된 sharpness 값들을 배열에 저장하고, 모든 스캔이 끝난 후 **최댓값 위치 뿐만 아니라 곡선 형태(예: 2차 함수 피팅)**를 통해 최적 초점 위치를 더 정밀하게 계산함.

### 작업 지시:
- `sharpness_values = []` 배열 생성
- 각 step에서 `sharpness_values.append((i, sharpness))` 저장
- 스캔 종료 후 `numpy.polyfit()` 등을 이용하여 2차 함수로 모델링
  - 예: `coeffs = np.polyfit(steps, sharpness_values, deg=2)`
- `-b/2a` 공식을 사용하여 피크 위치 계산
- 피크 위치가 정수 step이 아닌 경우, 보간하거나 가까운 정수로 반올림

---

## 📌 Task 4. 예측된 최적 위치로 정밀 초점 복귀 [완료]

### 설명:
곡선 피팅으로 예측된 위치를 기준으로 초점을 다시 이동함. 단순히 가장 높았던 step으로 가는 방식보다 정확도를 높임.

### 작업 지시:
- 예측된 step이 현재 위치보다 뒤에 있다면 `direction='in'`, 앞이라면 `'out'`
- 예측된 step까지 이동 시간 = `(차이 step 수) * focus_move_duration_ms`
- 동일하게 `focus_start()`, `msleep()`, `focus_stop()` 순서로 구현

---

## 📌 Task 5. 파라미터화된 설정값 정리 [완료]

### 설명:
다양한 지연 시간 및 속도를 코드 상단에서 설정값으로 분리하여 쉽게 조정 가능하도록 구성

### 작업 지시:
- 다음 항목들을 `__init__()` 매개변수 또는 클래스 상단에 기본값으로 선언
  - `frame_stabilize_delay_ms = 150`
  - `stale_frame_max_age_ms = 1000`
  - `polyfit_degree = 2` (향후 조정 가능성 고려)

---

## 📌 Task 6. UI 메시지 개선 [완료]

### 설명:
기존 메시지에 실시간 sharpness 수치만 보여주던 방식에서, 최종적으로는 다음 정보를 보여주도록 개선
- 최적 step (예측 기반 vs 관측 기반)
- 선명도 최고점 수치
- 초점 이동 거리/방향

### 작업 지시:
- `status_message_signal.emit()`에 HTML `<br>` 등을 활용하여 가독성 개선
- 곡선 피팅 결과와 실제 sharpness 비교 결과 요약

---

## 📌 Task 7. 예외 상황 처리 및 로그 강화 [완료]

### 설명:
카메라 API 또는 스트리머가 None이거나 실패할 경우 디버깅 가능한 로그를 출력

### 작업 지시:
- 각 주요 단계마다 `print()` 또는 `logging.debug()` 형태로 로그 출력
- 실패 원인을 메시지에 명확히 표기 (예: "RTSP 프레임 수신 실패 - frame=None", "초점 이동 실패")

---


# AutoFocusWorker.py - 개선사항 적용을 위한 작업 목록2

## 개요

기존 AutoFocusWorker 개선 코드에서 발견된 구조적/논리적 취약점을 해결하여, 프레임 유효성, 현재 초점 위치 추적, 시간 동기화 등을 정밀하게 처리하도록 보완한다.

---

## ✅ Task 1. 현재 초점 위치 상태 추적 기능 추가 [완료]

### 목적:

프레임이 skip되거나 유효하지 않은 경우에도 실제 초점 위치를 정확히 추적하기 위함

### 구현 지시:

* `self.current_focus_step = 0` 을 `__init__` 또는 `run()` 초반에 초기화
* `scan_focus_range()` 루프 내에서 프레임이 유효할 경우에만 `self.current_focus_step += 1` 증가
* `move_to_best_focus_position()` 함수에서 `steps_to_move = best_step - self.current_focus_step`로 변경

---

## ✅ Task 2. 불필요한 QMutex 선언 제거 [완료]

### 목적:

현재 코드에서는 QMutex가 사용되지 않으므로 혼란을 방지하기 위해 제거

### 구현 지시:

* `from PyQt5.QtCore import QMutex` 삭제
* 코드 전반에서 QMutex 관련 코드가 없다면 삭제로 충분

---

## ✅ Task 3. 타임스탬프 기준 통일 [완료]

### 목적:

프레임 유효성 검사를 정확히 수행하기 위해 `perf_counter()`와 `timestamp`를 동일 기준으로 통일

### 구현 지시:

* `rtsp_streamer.get_current_frame_with_timestamp()` 내부에서 프레임 수신 시점에 `time.perf_counter()`를 사용하여 timestamp 생성
* `AutoFocusWorker` 쪽에서는 `current_time = time.perf_counter()`로 비교 유지
* `time.time()`과 혼용하지 않도록 주의

---

## ✅ Task 4. np.polyfit 경고 처리 보완 [완료]

### 목적:

`RankWarning` 발생 시 로그가 콘솔에 노출되지 않도록 경고를 무시하며 안정적인 곡선 피팅을 수행

### 구현 지시:

* `find_best_focus_by_curve_fitting()` 함수 내 polyfit 부분을 다음과 같이 감쌈:

```python
import warnings
with warnings.catch_warnings():
    warnings.simplefilter('ignore', np.RankWarning)
    coeffs = np.polyfit(steps, sharpness, self.polyfit_degree)
```

---

## ✅ Task 5. 로그 출력과 UI 메시지 분리 [완료]

### 목적:

`print()` 로그와 UI 메시지 출력이 명확하게 역할 분리되어 유지보수성 향상

### 구현 지시:

* `status_message_signal.emit()`는 사용자 인터페이스를 위한 핵심 메시지만 전달
* `print()` 또는 추후 `logging.debug()`는 디버깅용 메시지로 유지하되, 출력 내용 정리
* 동일 메시지를 두 번 출력하지 않도록 역할 분담

---

## ✅ Task 6. 정리된 주석 및 함수 간격 조정 [완료]

### 목적:

가독성 향상 및 구조 정리를 위해 함수 간격 및 주석을 정리

### 구현 지시:

* 함수 간 한 줄 이상 간격 확보
* 각 함수 앞에 목적을 설명하는 간단한 docstring 또는 한 줄 주석 추가

예:

```python
def move_focus_to_initial_position(self):
    """
    카메라 초점을 가장 먼 위치로 이동하여 기준 위치를 잡는다.
    """
```

---

## 참고 사항

* 본 개선 작업은 성능 향상보다 **정확도와 안정성 확보**를 목표로 함
* 향후 리팩토링 시 `current_focus_step`을 기반으로 **예측 정확도 개선 알고리즘** 연동 가능

# Adaptive Bidirectional Hill Climbing Autofocus 구현 작업 목록 [완료]

## 목표

기존 고정 스텝 탐색 방식에서 벗어나, sharpness의 변화 양상을 기반으로 **방향성과 정밀도**를 동적으로 조절하는 autofocus 알고리즘을 구현한다.

---

## ✅ Task 1. 초기화 및 반복 구조 설정 [완료]

### 설명:

초점을 탐색할 전체 반복 횟수 (`iteration_count`)를 설정하고, 반복할 때마다 move duration과 scan speed를 점진적으로 줄여 정밀도를 높인다.

### 구현 지시:

* 클래스 변수 추가:

  * `self.iteration_count = 3`
  * `self.initial_focus_scan_speed = 100`
  * `self.initial_move_duration_ms = 200`
* 각 반복마다 다음처럼 감소:

  ```python
  focus_scan_speed = self.initial_focus_scan_speed // (iteration + 1)
  move_duration_ms = self.initial_move_duration_ms // (iteration + 1)
  ```

---

## ✅ Task 2. 방향성 기반 sharpness 변화 추적 루프 구현 [완료]

### 설명:

한 방향으로 이동하면서 sharpness가 상승하면 계속 진행, 하락하면 방향을 바꾸고 다시 측정

### 구현 지시:

* 루프 구조 설계:

  * 현재 sharpness > 이전 sharpness → 같은 방향 유지
  * 현재 sharpness < 이전 sharpness → 방향 반전 후 한 번 더 진행

* 방향 전환 로직:

  ```python
  direction = 'in' if direction == 'out' else 'out'
  ```

* 최대 sharpness와 해당 위치 기억:

  ```python
  if sharpness > best_sharpness:
      best_sharpness = sharpness
      best_step_focus_position = current_step
  ```

---

## ✅ Task 3. sharpness 값이 하락한 뒤 반대 방향에서도 하락하면 정지 조건 처리 [완료]

### 설명:

두 방향 모두 sharpness가 감소하는 경우 "정점에 도달"했다고 판단하고 현재 위치에 멈춤

### 구현 지시:

* `decline_count` 변수로 하락 여부 추적 (최대 2)
* 두 번 연속 하락 시 탐색 종료:

  ```python
  if decline_count >= 2:
      break
  ```

---

## ✅ Task 4. 현재 위치 추적 변수 추가 및 이동 추적 로직 구성 [완료]

### 설명:

step 기반이 아닌 상대적 위치를 추적하여 현재 위치를 인식함

### 구현 지시:

* `self.current_focus_position = 0` 선언
* 모터 이동 시 방향에 따라 증가/감소

  ```python
  self.current_focus_position += 1 if direction == 'in' else -1
  ```

---

## ✅ Task 5. 반복 정밀도 향상을 위한 speed/duration 점진적 감소 구현 [완료]

### 설명:

각 반복마다 scan 속도 및 duration을 줄여가며 미세 초점 조정

### 구현 지시:

* `for iteration in range(self.iteration_count):` 루프 구성
* 내부에서 duration/speed 조정하며 위의 hill climbing 수행

---

## ✅ Task 6. 최종 sharpness 위치로 복귀 및 UI 상태 출력 [완료]

### 설명:

최종적으로 가장 sharpness가 높았던 위치로 복귀 후 종료 메시지 출력

### 구현 지시:

* `best_focus_position` 기준으로 현재 위치에서 이동 거리 계산
* `focus_start()`, `msleep()`, `focus_stop()`로 이동
* `status_message_signal.emit()`으로 결과 표시:

  ```python
  f"Autofocus complete.<br>Best sharpness: {best_sharpness:.2f} at position {best_focus_position}"
  ```

---

## ✅ Task 7. 중단 조건 및 유효성 예외 처리 [완료]

### 설명:

사용자 중단, 프레임 실패, stale frame 등 예외 발생 시 graceful exit 처리

### 구현 지시:

* `if not self._is_running:` 중간마다 검사
* `frame is None` or `timestamp stale` 시 continue 및 로그 출력

---

## ✅ Task 8. UI에 알고리즘 선택 기능 추가 [완료]

### 설명:

사용자가 기존 방식(고정 스텝 스캔)과 새 방식(Adaptive Hill Climbing)을 선택할 수 있도록 UI에 옵션 추가

### 구현 지시:

* UI에 `QComboBox` 또는 `QRadioButtonGroup` 형태로 알고리즘 선택 메뉴 추가
* 예시 항목:

  * "Fixed Step Scan"
  * "Adaptive Hill Climbing"
* 선택된 알고리즘은 `focus_algorithm` 변수에 저장되어 `AutoFocusWorker`로 전달됨
* `AutoFocusWorker` 내부에서 분기 처리:

  ```python
  if self.focus_algorithm == 'adaptive':
      self._run_adaptive_focus()
  else:
      self._run_fixed_step_focus()
  ```

---

## 보조 기능 (Optional)

* `sharpness_values` 를 리스트로 저장하여 시각화 또는 디버깅 가능
* 곡선 피팅 병행 비교 기능도 유지 가능 (fallback)
