# 1\_test\_autofocus.py: 적응형 초점 탐색 알고리즘 구현

## 1. 목표

카메라 렌즈의 초기 움직임(짧은 스윕)을 통해 선명도 변화 추이를 분석하고, 이를 바탕으로 최적의 초점 위치를 효율적으로 찾아내는 적응형 자동 초점 알고리즘을 구현한다. 모든 테스트 과정은 상세히 로깅되고 시각적으로 검증 가능해야 한다.

## 2. 알고리즘 개요: "초기 탐색 기반 적응형 스윕"

이 알고리즘은 렌즈의 초기 짧은 스윕을 통해 선명도가 증가하는지 감소하는지를 판단하고, 그에 따라 주된 탐색 방향을 결정하여 최적의 초점 지점을 찾아냅니다.

### 2.1. 초기 짧은 스윕 (Initial Short Sweep)

* **목적:** 현재 렌즈 위치에서 어느 방향으로 움직여야 선명도가 증가하는지 파악
* **단계:**

  1. 현재 렌즈 위치에서 `focus_in` 방향으로 짧은 시간(예: 200ms) 스윕하며 선명도 측정
  2. 선명도 변화 추이(증가/감소) 기록
  3. 스윕 멈춤

### 2.2. 선명도 추이 분석 및 주 탐색 시작

* **Case A: 선명도 증가 시 (`focus_in` 유망)**

  1. `focus_in` 방향으로 계속 스윕
  2. 선명도 최고점(`max_sharpness`) 도달 후 10% 이상 감소하면 멈춤
  3. 최고점 위치로 되돌림
  4. 탐색 범위를 50%로 줄여 `focus_out` 방향으로 짧게 이동 → 다음 스윕 시작
  5. 위 과정 반복 (최대 N회)

* **Case B: 선명도 감소 시 (`focus_in` 비유망)**

  1. `focus_out` 방향으로 즉시 전환
  2. 이후 위 Case A와 동일 방식으로 스윕 및 반복 수행

### 2.3. 반복 및 종료 조건

* 탐색/스윕/전환/범위 축소: 최대 N회 반복 (예: 3회)
* 매 반복 후 최고 선명도 지점으로 되돌림

## 3. 로깅 및 저장

* **터미널 출력:** 실시간 메시지 출력
* **로그 파일:** `test_run_log.txt`로 동일 내용 기록
* **스크린샷 저장:** `test_screenshots/test_X_Y.png` 형식으로 저장
* **CSV 기록:** `test_results.csv`에 파라미터, 결과, 선명도, 달성률 기록

## 4. 파라미터 설정 (예시)

```python
initial_short_sweep_duration_ms = 200
decline_threshold_percent = 10
max_sweep_iterations = 3
sweep_range_reduction_factor = 0.5
focus_speed = 100
measurement_interval_ms = 50
```

## 5. UI 구현 지시사항 (Tkinter 기반)

### 5.1. 구성

* **프레임워크:** Tkinter
* **의존성:** PIL (이미지 표시 시)

### 5.2. 전체 레이아웃

1. 파라미터 입력 영역 (왼쪽)
2. 실행/중지 버튼 + 진행 상태 (중앙)
3. 로그 출력 및 스크린샷 표시 (오른쪽 또는 하단)

### 5.3. 파라미터 입력 필드

| 항목            | 변수명                                 | 위젯    | 기본값 |
| ------------- | ----------------------------------- | ----- | --- |
| 초기 스윕 시간(ms)  | initial\_short\_sweep\_duration\_ms | Entry | 200 |
| 선명도 하락 임계값(%) | decline\_threshold\_percent         | Entry | 10  |
| 반복 횟수         | max\_sweep\_iterations              | Entry | 3   |
| 스윕 범위 축소      | sweep\_range\_reduction\_factor     | Entry | 0.5 |
| 렌즈 속도         | focus\_speed                        | Entry | 100 |
| 측정 간격(ms)     | measurement\_interval\_ms           | Entry | 50  |

### 5.4. 실행 제어 영역

* 실행 버튼 (start\_test)
* 중지 버튼 (stop\_test)
* 상태 표시 Label (예: "1/3 반복 중")

### 5.5. 로그 및 결과 출력

* **로그:** Text 위젯 (읽기 전용)
* **이미지 표시:** PIL.Image + ImageTk.PhotoImage 사용하여 `Label`에 표시

```python
img = Image.open("test_screenshots/test_0_1.png")
tk_img = ImageTk.PhotoImage(img)
label_img = Label(root, image=tk_img)
```

### 5.6. 실행 흐름

1. UI에서 파라미터 수집
2. `run_autofocus(params)` 호출
3. 로그는 `Text` 위젯과 파일 모두 출력
4. 완료 후 이미지 및 CSV 저장

### 5.7. 추천 파일 구조

```
1_test_autofocus.py
autofocus_ui_tk.py
/test_screenshots/
test_results.csv
test_run_log.txt
```


# 코드 수정 요청1

## 첫번째 sweep iteration에서 sharpness 수치가 상승되는 경우

1. 같은 방향으로 계속 sweep을 진행한다. 이 때, range reduction 은 적용하지 않는다.

## 첫번째 sweep iteration에서 sharpness 수치가 하락하는 경우

1. 반대 방향으로 sweep을 진행한다. 이 때, range reduction은 적용하지 않는다.

# 코드 수정 요청2

## 선명도 프로파일 곡선 피팅을 통한 `sweep_range_reduction_factor` 자동 계산

현재 `sweep_range_reduction_factor`는 UI에서 고정된 값으로 입력받고 있어, 다양한 환경에 대한 적응성이 부족합니다. 각 스윕에서 얻은 선명도 데이터를 분석하여 다음 스윕의 탐색 범위를 동적으로 조절하는 방식으로 개선합니다.

### 목표

각 스윕의 선명도 프로파일을 분석하여 다음 스윕의 `sweep_range_reduction_factor`를 자동으로 결정하고, 이를 통해 최적의 초점 위치를 더 효율적이고 정밀하게 찾아냅니다.

### 구현 지시

1.  **선명도 프로파일 데이터 수집**: 
    *   `perform_adaptive_sweep` 메서드 내에서 각 스윕 동안 측정된 `(elapsed_time_current_sweep, current_sharpness)` 쌍을 리스트(`sharpness_profile`)에 저장합니다.

2.  **곡선 피팅 및 최고점 추정**: 
    *   각 스윕이 완료된 후, `sharpness_profile` 데이터를 사용하여 2차 함수(포물선)를 피팅합니다.
    *   `numpy.polyfit(x_values, y_values, 2)`를 사용하여 계수(a, b, c)를 얻습니다.
    *   피팅된 2차 함수의 최고점(`-b / (2*a)`)을 계산하여 해당 스윕에서의 최적 초점 위치를 추정합니다.
    *   **경고 처리**: `numpy.RankWarning`이 발생할 수 있으므로 `warnings.catch_warnings()`를 사용하여 경고를 무시하도록 처리합니다.

3.  **`sweep_range_reduction_factor` 동적 계산**: 
    *   피팅된 곡선의 형태(예: 포물선의 폭)를 기반으로 다음 스윕의 `sweep_range_reduction_factor`를 동적으로 계산합니다.
    *   **아이디어**: 피팅된 곡선의 `a` 계수(포물선의 개구부)의 절댓값이 작을수록 곡선이 완만하고 넓다는 의미이므로, 더 큰 `reduction factor`를 적용하여 넓은 범위에서 탐색합니다. 반대로 `a` 계수의 절댓값이 클수록 곡선이 가파르고 좁다는 의미이므로, 더 작은 `reduction factor`를 적용하여 정밀하게 탐색합니다.
    *   **예시 계산 로직 (조정 필요)**:
        ```python
        # 예시: a 계수의 절댓값에 반비례하도록 설정 (최소/최대 값으로 클리핑 필요)
        # abs_a = abs(coeffs[0])
        # dynamic_reduction_factor = max(0.1, min(0.9, 1.0 / (abs_a * some_scaling_factor)))
        # 또는
        # dynamic_reduction_factor = max(0.1, min(0.9, some_base_factor - abs_a * some_sensitivity_factor))
        ```
    *   계산된 `dynamic_reduction_factor`를 다음 스윕의 `sweep_range_reduction_factor`로 사용합니다.

4.  **UI 변경**: 
    *   `sweep_range_reduction_factor` 입력 필드를 제거하거나, 자동 계산 모드와 수동 입력 모드를 전환할 수 있는 옵션을 추가합니다. (일단은 입력 필드를 제거하고 자동 계산을 기본으로 합니다.)

5.  **로깅 및 결과 기록**: 
    *   각 스윕에서 계산된 `dynamic_reduction_factor` 값을 로그에 기록합니다.
    *   CSV 파일에 `dynamic_reduction_factor`가 어떻게 적용되었는지 기록할 수 있도록 필드를 추가합니다.

### 예상되는 변경 파일

*   `1_test_autofocus.py` (주요 로직 변경)
*   `test_results.csv` (새로운 기록 필드 추가)