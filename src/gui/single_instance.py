# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\gui\\single_instance.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\n单例应用程序管理器\n用于防止应用程序多开\n"""
import sys
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from qfluentwidgets import isDarkTheme
class TransparentDialog(QDialog):
    """透明背景对话框，用于解决暗黑模式下白屏问题"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground)
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        is_dark = isDarkTheme()
        if is_dark:
            painter.fillRect(self.rect(), Qt.transparent)
        else:
            color = QColor(0, 0, 0, 80)
            painter.fillRect(self.rect(), color)
    def refresh_theme(self):
        self.update()
class SingleInstance:
    """单例应用程序管理器类"""
    def __init__(self, app_name):
        """\n        初始化单例管理器\n\n        Args:\n            app_name: 应用程序名称，用于创建唯一的标识符\n        """
        self.app_name = app_name
        self.server_name = f'{app_name}_server'
        self.server = None
    def is_running(self):
        """\n        检查是否已有实例在运行\n\n        Returns:\n            bool: True表示已有实例在运行，False表示没有\n        """
        socket = QLocalSocket()
        socket.connectToServer(self.server_name)
        if socket.waitForConnected(500):
            socket.disconnectFromServer()
            return True
        else:
            return False
    def start_server(self):
        """\n        启动本地服务器，用于接收其他实例的连接请求\n\n        Returns:\n            bool: True表示启动成功，False表示启动失败\n        """
        QLocalServer.removeServer(self.server_name)
        self.server = QLocalServer()
        self.server.newConnection.connect(self._handle_new_connection)
        if self.server.listen(self.server_name):
            return True
        else:
            return False
    def _handle_new_connection(self):
        """处理新的连接请求"""
        socket = self.server.nextPendingConnection()
        if socket:
            if socket.waitForReadyRead(100):
                socket.readAll()
            socket.disconnectFromServer()
            app = QApplication.instance()
            if app:
                for widget in app.topLevelWidgets():
                    if widget.isVisible():
                        widget.show()
                        widget.raise_()
                        widget.activateWindow()
                        break
    def show_running_message(self):
        """显示已有实例运行的提示消息"""
        from PySide6.QtGui import QFont, QIcon
        from pathlib import Path
        from src.config import cfg
        from src.services.language_service import L, language_service
        app = QApplication.instance()
        if not app:
            if getattr(sys, 'frozen', False):
                app_path = Path(sys.executable).parent
            else:
                app_path = Path(__file__).parent.parent.parent
            if str(app_path) not in sys.path:
                sys.path.insert(0, str(app_path))
            app = QApplication([])
        language_service.set_language(cfg.get_global_setting('language', 'simplified'))
        try:
            base_path = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(__file__).parent.parent.parent
            icon_path = base_path / 'resources' / 'favicon.ico'
            if icon_path.exists():
                app.setWindowIcon(QIcon(str(icon_path)))
        except Exception as e:
            print(f'加载应用图标失败：{e}')
        dialog = TransparentDialog()
        dialog.setWindowTitle(L('提示'))
        dialog.setFixedSize(320, 160)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        main_layout = QVBoxLayout(dialog)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        content_frame = QFrame(dialog)
        content_frame.setObjectName('contentFrame')
        content_frame.setStyleSheet('\n            QFrame#contentFrame {\n                background-color: #ffffff;\n                border-radius: 10px;\n                border: 1px solid #e0e0e0;\n            }\n        ')
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(20, 20, 20, 15)
        content_layout.setSpacing(15)
        info_layout = QHBoxLayout()
        info_layout.setSpacing(12)
        info_layout.setAlignment(Qt.AlignVCenter)
        icon_label = QLabel('ℹ️', content_frame)
        icon_label.setStyleSheet('\n            QLabel {\n                font-size: 28px;\n                padding: 0px;\n                margin: 0px;\n            }\n        ')
        icon_label.setFixedSize(32, 32)
        icon_label.setAlignment(Qt.AlignCenter)
        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)
        text_layout.setAlignment(Qt.AlignVCenter)
        title_label = QLabel(f"{self.app_name} {L('正在运行中')}", content_frame)
        title_label.setStyleSheet('\n            QLabel {\n                color: #1f1f1f;\n                font-size: 14px;\n                font-weight: bold;\n                padding: 0px;\n            }\n        ')
        subtitle_label = QLabel(L('请检查任务栏或系统托盘中的程序窗口'), content_frame)
        subtitle_label.setStyleSheet('\n            QLabel {\n                color: #666666;\n                font-size: 11px;\n                padding: 0px;\n            }\n        ')
        text_layout.addWidget(title_label)
        text_layout.addWidget(subtitle_label)
        info_layout.addWidget(icon_label)
        info_layout.addLayout(text_layout, 1)
        info_layout.addStretch()
        content_layout.addLayout(info_layout)
        button_layout = QHBoxLayout()
        button_layout.setAlignment(Qt.AlignCenter)
        ok_button = QPushButton(L('确定'), content_frame)
        ok_button.setFixedSize(80, 32)
        ok_button.setStyleSheet('\n            QPushButton {\n                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, \n                    stop:0 #0078d4, stop:1 #005a9e);\n                color: white;\n                border: none;\n                border-radius: 6px;\n                font-size: 12px;\n                font-weight: 500;\n            }\n            QPushButton:hover {\n                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, \n                    stop:0 #1084e8, stop:1 #0064b8);\n            }\n            QPushButton:pressed {\n                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, \n                    stop:0 #005a9e, stop:1 #00457a);\n            }\n        ')
        ok_button.clicked.connect(dialog.accept)
        button_layout.addWidget(ok_button)
        content_layout.addLayout(button_layout)
        main_layout.addWidget(content_frame)
        from src.config import cfg
        font = QFont()
        font.setFamily(cfg.get_ui_font())
        dialog.setFont(font)
        try:
            base_path = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(__file__).parent.parent.parent
            icon_path = base_path / 'resources' / 'favicon.ico'
            if icon_path.exists():
                dialog.setWindowIcon(QIcon(str(icon_path)))
        except Exception as e:
            print(f'设置窗口图标失败：{e}')
        dialog.exec()