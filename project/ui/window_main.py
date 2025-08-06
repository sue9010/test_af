import json
import os
import sys

from config.camera_type import NEW_CAMERA, OLD_CAMERA
from control.api_gu import OldCameraAPI
from control.api_new import NewCameraAPI
from control.autofocus_worker import AutoFocusWorker
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIntValidator, QPixmap
from PyQt5.QtWidgets import *
from rtsp.rtsp_streamer import RTSPStreamer

CREDENTIALS_FILE = "E:/Coding_practice/new_ipcamera_total/project/config/credentials.json"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("IP Camera Control Program")

        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        main_layout = QHBoxLayout(main_widget)

        # Left panel for video stream
        self.video_label = QLabel("Video Stream will be displayed here.")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setFrameShape(QFrame.StyledPanel)
        main_layout.addWidget(self.video_label, 1)

        # Right panel for controls
        control_panel = QFrame()
        control_panel.setFrameShape(QFrame.StyledPanel)
        control_panel.setFixedWidth(200)
        main_layout.addWidget(control_panel)

        control_layout = QVBoxLayout(control_panel)

        # Connection group
        connection_group = QGroupBox("Connection")
        control_layout.addWidget(connection_group)

        connection_layout = QGridLayout()
        connection_group.setLayout(connection_layout)

        connection_layout.addWidget(QLabel("IP:"), 0, 0)
        self.ip_input = QLineEdit()
        connection_layout.addWidget(self.ip_input, 0, 1)

        connection_layout.addWidget(QLabel("ID:"), 1, 0)
        self.id_input = QLineEdit()
        connection_layout.addWidget(self.id_input, 1, 1)

        connection_layout.addWidget(QLabel("PW:"), 2, 0)
        self.pw_input = QLineEdit()
        self.pw_input.setEchoMode(QLineEdit.Password)
        connection_layout.addWidget(self.pw_input, 2, 1)

        self.old_camera_radio = QRadioButton("구형")
        self.new_camera_radio = QRadioButton("신형")
        self.new_camera_radio.setChecked(True)
        
        self.camera_type_group = QButtonGroup()
        self.camera_type_group.addButton(self.old_camera_radio)
        self.camera_type_group.addButton(self.new_camera_radio)

        connection_layout.addWidget(self.old_camera_radio, 3, 0)
        connection_layout.addWidget(self.new_camera_radio, 3, 1)

        self.connect_button = QPushButton("연결")
        self.connect_button.clicked.connect(self.connect_camera)
        connection_layout.addWidget(self.connect_button, 4, 0, 1, 2)

        self.disconnect_button = QPushButton("연결 해제")
        self.disconnect_button.clicked.connect(self.disconnect_camera)
        connection_layout.addWidget(self.disconnect_button, 5, 0, 1, 2)

        # Control group
        self.control_group = QGroupBox("Control")
        self.control_group.setEnabled(False)
        control_layout.addWidget(self.control_group)

        control_group_layout = QVBoxLayout()
        self.control_group.setLayout(control_group_layout)

        self.nuc_button = QPushButton("NUC")
        self.nuc_button.clicked.connect(self.nuc_at_once)
        control_group_layout.addWidget(self.nuc_button)

        # AutoFocus button (removed for now)
        # self.autofocus_button = QPushButton("AutoFocus")
        # self.autofocus_button.clicked.connect(self.start_autofocus)
        # control_group_layout.addWidget(self.autofocus_button)

        focus_layout = QHBoxLayout()
        control_group_layout.addLayout(focus_layout)

        self.focus_in_button = QPushButton("Focus In")
        self.focus_in_button.pressed.connect(self.focus_in_start)
        self.focus_in_button.released.connect(self.focus_stop)
        focus_layout.addWidget(self.focus_in_button)

        self.focus_out_button = QPushButton("Focus Out")
        self.focus_out_button.pressed.connect(self.focus_out_start)
        self.focus_out_button.released.connect(self.focus_stop)
        focus_layout.addWidget(self.focus_out_button)

        zoom_layout = QHBoxLayout()
        control_group_layout.addLayout(zoom_layout)

        self.zoom_in_button = QPushButton("Zoom In")
        self.zoom_in_button.pressed.connect(self.zoom_in_start)
        self.zoom_in_button.released.connect(self.zoom_stop)
        zoom_layout.addWidget(self.zoom_in_button)

        self.zoom_out_button = QPushButton("Zoom Out")
        self.zoom_out_button.pressed.connect(self.zoom_out_start)
        self.zoom_out_button.released.connect(self.zoom_stop)
        zoom_layout.addWidget(self.zoom_out_button)

        # --- Start of new Autofocus section ---
        autofocus_group = QGroupBox("Autofocus")
        control_layout.addWidget(autofocus_group)
        autofocus_layout = QVBoxLayout(autofocus_group)

        self.autofocus_button = QPushButton("Auto Focus")
        self.autofocus_button.clicked.connect(self.start_autofocus) # connect to new method
        autofocus_layout.addWidget(self.autofocus_button)

        # Focus measure method radio buttons
        method_group = QGroupBox("Focus Measure Method")
        autofocus_layout.addWidget(method_group)
        method_layout = QVBoxLayout(method_group)

        self.method_radio_group = QButtonGroup(self)
        
        self.radio_laplacian = QRadioButton("Laplacian Variance")
        self.radio_tenengrad = QRadioButton("Tenengrad")
        self.radio_brenner = QRadioButton("Brenner")
        self.radio_luminance = QRadioButton("Luminance Variance")

        self.method_radio_group.addButton(self.radio_laplacian)
        self.method_radio_group.addButton(self.radio_tenengrad)
        self.method_radio_group.addButton(self.radio_brenner)
        self.method_radio_group.addButton(self.radio_luminance)

        method_layout.addWidget(self.radio_laplacian)
        method_layout.addWidget(self.radio_tenengrad)
        method_layout.addWidget(self.radio_brenner)
        method_layout.addWidget(self.radio_luminance)

        self.radio_tenengrad.setChecked(True) # Default selection

        # Autofocus parameters
        param_group = QGroupBox("Autofocus Parameters")
        autofocus_layout.addWidget(param_group)
        param_layout = QGridLayout(param_group)

        param_layout.addWidget(QLabel("Max Focus Steps:"), 0, 0)
        self.max_focus_steps_input = QLineEdit("100") # Default value
        self.max_focus_steps_input.setValidator(QIntValidator(1, 1000))
        param_layout.addWidget(self.max_focus_steps_input, 0, 1)

        param_layout.addWidget(QLabel("Move Duration (ms):"), 1, 0)
        self.focus_move_duration_ms_input = QLineEdit("50") # Default value
        self.focus_move_duration_ms_input.setValidator(QIntValidator(1, 1000))
        param_layout.addWidget(self.focus_move_duration_ms_input, 1, 1)

        param_layout.addWidget(QLabel("Focus Scan Speed:"), 2, 0)
        self.focus_scan_speed_input = QLineEdit("10") # Default value
        self.focus_scan_speed_input.setValidator(QIntValidator(1, 100))
        param_layout.addWidget(self.focus_scan_speed_input, 2, 1)

        param_layout.addWidget(QLabel("Algorithm:"), 3, 0)
        self.autofocus_algorithm_combo = QComboBox()
        self.autofocus_algorithm_combo.addItems(["Fixed Step Scan", "Adaptive Hill Climbing"])
        param_layout.addWidget(self.autofocus_algorithm_combo, 3, 1)

        # Adaptive Hill Climbing parameters
        self.adaptive_params_group = QGroupBox("Adaptive Hill Climbing Parameters")
        self.adaptive_params_group.setCheckable(True)
        self.adaptive_params_group.setChecked(False)
        autofocus_layout.addWidget(self.adaptive_params_group)
        adaptive_params_layout = QGridLayout(self.adaptive_params_group)

        adaptive_params_layout.addWidget(QLabel("Iteration Count:"), 0, 0)
        self.iteration_count_input = QLineEdit("3")
        self.iteration_count_input.setValidator(QIntValidator(1, 10))
        adaptive_params_layout.addWidget(self.iteration_count_input, 0, 1)

        adaptive_params_layout.addWidget(QLabel("Initial Scan Speed:"), 1, 0)
        self.initial_scan_speed_input = QLineEdit("100")
        self.initial_scan_speed_input.setValidator(QIntValidator(1, 100))
        adaptive_params_layout.addWidget(self.initial_scan_speed_input, 1, 1)

        adaptive_params_layout.addWidget(QLabel("Initial Move Duration (ms):"), 2, 0)
        self.initial_move_duration_input = QLineEdit("200")
        self.initial_move_duration_input.setValidator(QIntValidator(1, 1000))
        adaptive_params_layout.addWidget(self.initial_move_duration_input, 2, 1)
        
        # Status bar for autofocus progress
        self.autofocus_status_label = QLabel("Status: Idle")
        autofocus_layout.addWidget(self.autofocus_status_label)

        # --- End of new Autofocus section ---

        control_layout.addStretch(1)

        self.rtsp_streamer = None
        self.camera_api = None
        self.autofocus_worker = None # Initialize autofocus worker

        self.load_credentials()

    def load_credentials(self):
        if os.path.exists(CREDENTIALS_FILE):
            with open(CREDENTIALS_FILE, 'r') as f:
                try:
                    credentials = json.load(f)
                    self.ip_input.setText(credentials.get('ip', ''))
                    self.id_input.setText(credentials.get('id', ''))
                    self.pw_input.setText(credentials.get('pw', ''))
                    if credentials.get('camera_type') == 'old':
                        self.old_camera_radio.setChecked(True)
                    else:
                        self.new_camera_radio.setChecked(True)
                    
                except json.JSONDecodeError:
                    print("Error decoding credentials.json. Starting with empty fields.")

    def save_credentials(self):
        credentials = {
            'ip': self.ip_input.text(),
            'id': self.id_input.text(),
            'pw': self.pw_input.text(),
            'camera_type': 'old' if self.old_camera_radio.isChecked() else 'new'
        }
        with open(CREDENTIALS_FILE, 'w') as f:
            json.dump(credentials, f, indent=4)

    def start_autofocus(self):
        if self.rtsp_streamer is None or self.camera_api is None:
            QMessageBox.warning(self, "Autofocus Error", "카메라가 연결되지 않았습니다.")
            return

        if self.autofocus_worker and self.autofocus_worker.isRunning():
            QMessageBox.information(self, "Autofocus", "자동 초점 조정이 이미 진행 중입니다.")
            return

        selected_method = self.method_radio_group.checkedButton().text()
        max_focus_steps = int(self.max_focus_steps_input.text())
        focus_move_duration_ms = int(self.focus_move_duration_ms_input.text())
        focus_scan_speed = int(self.focus_scan_speed_input.text())
        selected_algorithm = self.autofocus_algorithm_combo.currentText()

        # Pass adaptive parameters if the group is enabled
        adaptive_params = {}
        if self.adaptive_params_group.isChecked():
            adaptive_params = {
                'iteration_count': int(self.iteration_count_input.text()),
                'initial_focus_scan_speed': int(self.initial_scan_speed_input.text()),
                'initial_move_duration_ms': int(self.initial_move_duration_input.text())
            }

        self.autofocus_status_label.setText(f"Status: Starting autofocus with {selected_method}...")

        self.autofocus_worker = AutoFocusWorker(
            self.camera_api,
            self.rtsp_streamer,
            selected_method,
            max_focus_steps,
            focus_move_duration_ms,
            focus_scan_speed,
            selected_algorithm,
            adaptive_params
        )
        self.autofocus_worker.sharpness_value_signal.connect(self.update_sharpness_display)
        self.autofocus_worker.status_message_signal.connect(self.update_autofocus_status)
        self.autofocus_worker.finished.connect(self.on_autofocus_finished)
        self.autofocus_worker.start()

    def update_sharpness_display(self, value):
        # 여기에 선명도 값을 UI에 표시하는 로직 추가 (예: QLabel 업데이트)
        self.autofocus_status_label.setText(f"Status: Sharpness: {value:.2f}")

    def update_autofocus_status(self, message):
        self.autofocus_status_label.setText(f"Status: {message}")

    def on_autofocus_finished(self, success):
        if success:
            self.autofocus_status_label.setText("Status: Autofocus finished successfully.")
        else:
            self.autofocus_status_label.setText("Status: Autofocus stopped or failed.")
        self.autofocus_worker = None

    def connect_camera(self):
        ip = self.ip_input.text()
        user_id = self.id_input.text()
        password = self.pw_input.text()

        if not ip:
            QMessageBox.warning(self, "Error", "IP 주소를 입력하세요.")
            return

        if not user_id:
            QMessageBox.warning(self, "Error", "ID를 입력하세요.")
            return

        if not password:
            QMessageBox.warning(self, "Error", "비밀번호를 입력하세요.")
            return

        if self.rtsp_streamer:
            self.rtsp_streamer.stop_stream()

        if self.new_camera_radio.isChecked():
            rtsp_url = NEW_CAMERA["rtsp_url"].format(ip=ip)
        else:
            rtsp_url = OLD_CAMERA["rtsp_url"].format(ip=ip)

        self.rtsp_streamer = RTSPStreamer(rtsp_url)
        self.rtsp_streamer.frame_signal.connect(self.update_video_frame)
        self.rtsp_streamer.set_video_label_size(self.video_label.size())
        self.rtsp_streamer.start_stream()

        if self.new_camera_radio.isChecked():
            self.camera_api = NewCameraAPI(ip, user_id, password)
        else:
            self.camera_api = OldCameraAPI(ip, user_id, password)

        if not self.camera_api.verify_credentials():
            QMessageBox.warning(self, "Error", "ID 또는 비밀번호가 올바르지 않습니다.")
            self.rtsp_streamer.stop_stream()
            self.rtsp_streamer = None
            self.camera_api = None
            return

        self.control_group.setEnabled(True)
        self.connect_button.setEnabled(False)
        self.disconnect_button.setEnabled(True)

        self.save_credentials()
        
    def disconnect_camera(self):
        if self.autofocus_worker and self.autofocus_worker.isRunning():
            self.autofocus_worker.stop()
            self.autofocus_worker.wait()

        if self.rtsp_streamer:
            self.rtsp_streamer.stop_stream()
            self.rtsp_streamer = None
        
        if self.camera_api:
            if hasattr(self.camera_api, 'close'):
                self.camera_api.close()
            self.camera_api = None

        self.video_label.setText("Video Stream will be displayed here.")
        self.control_group.setEnabled(False)
        self.connect_button.setEnabled(True)
        self.disconnect_button.setEnabled(False)
        
        QMessageBox.information(self, "Disconnected", "카메라 연결이 해제되었습니다.")

    def update_video_frame(self, pixmap):
        self.video_label.setPixmap(pixmap)

    def nuc_at_once(self):
        if self.camera_api:
            self.camera_api.nuc_at_once()

    def set_controls_enabled(self, enabled):
        self.nuc_button.setEnabled(enabled)
        self.focus_in_button.setEnabled(enabled)
        self.focus_out_button.setEnabled(enabled)
        self.zoom_in_button.setEnabled(enabled)
        self.zoom_out_button.setEnabled(enabled)

    def update_status_bar(self, message):
        self.statusBar().showMessage(message)

    def focus_in_start(self):
        if self.camera_api:
            if isinstance(self.camera_api, NewCameraAPI):
                self.camera_api.focus_start('in', speed=30)
            else:
                self.camera_api.focus_start(50)

    def focus_out_start(self):
        if self.camera_api:
            if isinstance(self.camera_api, NewCameraAPI):
                self.camera_api.focus_start('out', speed=30)
            else:
                self.camera_api.focus_start(-50)

    def focus_stop(self):
        if self.camera_api:
            self.camera_api.focus_stop()

    def zoom_in_start(self):
        if self.camera_api:
            if isinstance(self.camera_api, NewCameraAPI):
                self.camera_api.zoom_start('in', speed=30)
            else:
                self.camera_api.zoom_start(30)

    def zoom_out_start(self):
        if self.camera_api:
            if isinstance(self.camera_api, NewCameraAPI):
                self.camera_api.zoom_start('out', speed=30)
            else:
                self.camera_api.zoom_start(-30)

    def zoom_stop(self):
        if self.camera_api:
            self.camera_api.zoom_stop()

    def closeEvent(self, event):
        if self.autofocus_worker and self.autofocus_worker.isRunning():
            self.autofocus_worker.stop()
            self.autofocus_worker.wait()

        if self.rtsp_streamer:
            self.rtsp_streamer.stop_stream()
        
        if self.camera_api:
            if hasattr(self.camera_api, 'close'):
                self.camera_api.close()

        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())