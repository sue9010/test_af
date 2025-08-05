import os
import sys

from PyQt5.QtWidgets import QApplication
from ui.window_main import MainWindow

if __name__ == '__main__':
    # Set the Qt platform plugin path
    pyqt_plugins_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'venv', 'Lib', 'site-packages', 'PyQt5', 'Qt5', 'plugins')
    os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = pyqt_plugins_path

    # Set OpenCV FFmpeg capture options for RTSP over TCP and increased buffer size
    os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'rtsp_transport;tcp|buffer_size;4096000' # 4MB buffer

    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.showMaximized()
    sys.exit(app.exec_())   