# 프로그래밍 계획서: IP 카메라 영상 및 제어 프로그램

## 평가

* 두 종류의 IP 카메라(구형/신형)를 연결하고 실시간 영상을 보고, NUC, Focus, Zoom 제어를 수행할 수 있는 Windows 프로그램을 개발한다.

---

## 사용 장비 & 문서

| 카메라 | RTSP URL                              | 제어                    | 문서                                                              |
| --- | ------------------------------------- | --------------------- | --------------------------------------------------------------- |
| 구형  | rtsp\://<IP>:554/Streaming/channels/0 | HTTP API (port 554)   | IICAPIv1.41.23.pdf                                              |
| 신형  | rtsp\://<IP>:554/stream1              | HTTP API (port 80) | HTTP\_API\_Thermal\_Ver101.pdf, HTTP\_API\_Network\_Ver1.23.pdf |

---

## 기본 기능

### 1. 카메라 연결

* 사용자가 입력: IP, ID, PW
* \[구형] 또는 \[신형] 버튼 선택
* 선택에 따라 RTSP 주소 및 포트 자동 설정

### 2. 영상 스트림

* OpenCV 사용, RTSP 동영상 디코딩
* 가로세로 비율을 유지하며 영상 영역 최대 크기로 출력
* 영상 크기가 영역보다 작으면 위/아래 또는 좌/우에 여백(black padding)

### 3. NUC at once

* 구형:

  ```
  http://<IP>/cgi-bin/httpapi/thermal.cgi?svc=sysNuc&action=exec
  ```
* 신형:

  ```
  http://<IP>/cgi-bin/control/camthermalfunc.cgi?id=<id>&passwd=<pw>&action=setthermalfunc&run_nuc=on
  ```

### 4. Focus 제어

* 구형:

  ```
  시작: http://<IP>/cgi-bin/httpapi/ptz.cgi?svc=focus&action=play&nearfar=50
  정지: http://<IP>/cgi-bin/httpapi/ptz.cgi?svc=focus&action=stop
  ```
* 신형:

  ```
  시작: http://<IP>/cgi-bin/control/zf_control.cgi?id=<id>&passwd=<pw>&action=setzfmove&focus=in&focusspeed=50
  정지: http://<IP>/cgi-bin/control/zf_control.cgi?id=<id>&passwd=<pw>&action=setzfmove&focus=stop
  ```

### 5. Zoom 제어

* 구형:

  ```
  시작: http://<IP>/cgi-bin/httpapi/ptz.cgi?svc=continuous&action=play&zoom=30
  정지: http://<IP>/cgi-bin/httpapi/ptz.cgi?svc=continuous&action=stop&zoom=true
  ```
* 신형:

  ```
  시작: http://<IP>/cgi-bin/control/zf_control.cgi?id=<id>&passwd=<pw>&action=setzfmove&zoom=in&zoomspeed=50
  정지: http://<IP>/cgi-bin/control/zf_control.cgi?id=<id>&passwd=<pw>&action=setzfmove&zoom=stop
  ```

---

## 패널 (UI) 구조

| 위치                | 내용                             |
| ----------------- | ------------------------------ |
| 왼쪽 (flexible)     | 영상 출력 (RTSP, 비율 유지, 가로차 최대 크기) |
| 오른쪽 (200px fixed) | 카메라 선택, NUC, Focus, Zoom 제어 버튼 |

* 전체화면 메인 창 (위도/취소 불가)
* 윈도우 포트에 보조적으로 설치된 테두리 (창 포트 남겨둡니다)

---

## 기술 스택

| 항목       | 내용                           |
| -------- | ---------------------------- |
| 언어       | Python 3.13.2                |
| GUI      | PyQt5                        |
| RTSP 디코딩 | OpenCV + FFmpeg backend      |
| API 통신   | Python `requests` (메서드: GET) |

---

## 제외 기능

* 온도 데이터 TCP (port 60110) 수신: **현재 단계에서 구현 보류**

---

## 파일 구조 (예정)

```
project/
├── main.py                    # 실행 진입점
├── ui/
│   └── window_main.py         # 전체 UI 구성
├── rtsp/
│   └── rtsp_streamer.py       # RTSP 영상 디코딩 처리
├── control/
│   ├── api_gu.py              # 구형 API 제어
│   └── api_new.py             # 신형 API 제어
├── config/
│   └── camera_type.py         # 카메라 종류 구분 기준
└── assets/
    └── icons/                # UI 아이콘
```
