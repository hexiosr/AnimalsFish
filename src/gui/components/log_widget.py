# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\gui\\components\\log_widget.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""\nLog 组件 - 负责主页日志区域的 UI 构建和日志输出\n"""
import os
from pathlib import Path
from PySide6.QtCore import QDateTime, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from qfluentwidgets import CardWidget, TextEdit, StrongBodyLabel, IconWidget, ToolButton, FluentIcon, qconfig
from src.config import cfg
from src.services.language_service import L
DARK_PANEL_BG = '#27272A'
class LogWidget(QWidget):
    """日志组件 - 显示运行日志"""
    MAX_LOG_LINES = 500
    FEEDBACK_DIR_NAME = 'log'
    def __init__(self, parent=None):
        super().__init__(parent)
        self._raw_logs = []
        self._ensure_feedback_dir()
        self._init_ui()
    def _init_ui(self):
        """初始化日志 UI"""
        self.log_container = CardWidget(self)
        self.log_container.setObjectName('logContainer')
        self.log_layout = QVBoxLayout(self.log_container)
        self.log_layout.setContentsMargins(20, 16, 20, 20)
        self.log_layout.setSpacing(12)
        log_header_layout = QHBoxLayout()
        log_icon = IconWidget(FluentIcon.COMMAND_PROMPT, self.log_container)
        log_icon.setFixedSize(16, 16)
        self.log_header_label = StrongBodyLabel(L('运行日志'), self.log_container)
        self.feedback_folder_button = ToolButton(self.log_container)
        folder_icon = getattr(FluentIcon, 'FOLDER', FluentIcon.DOWNLOAD)
        self.feedback_folder_button.setIcon(folder_icon)
        self.feedback_folder_button.setToolTip(L('打开反馈材料文件夹，并导出当前保留日志'))
        self.feedback_folder_button.setFixedSize(24, 24)
        self.feedback_folder_button.clicked.connect(self._open_feedback_folder)
        log_header_layout.addWidget(log_icon)
        log_header_layout.addWidget(self.log_header_label)
        log_header_layout.addStretch(1)
        log_header_layout.addWidget(self.feedback_folder_button)
        self.log_layout.addLayout(log_header_layout)
        self.log_output = TextEdit(self.log_container)
        self.log_output.setReadOnly(True)
        self.log_output.setObjectName('LogOutput')
        if hasattr(self.log_output, 'setUndoRedoEnabled'):
            self.log_output.setUndoRedoEnabled(False)
        document = self.log_output.document()
        if document is not None:
            document.setMaximumBlockCount(self.MAX_LOG_LINES)
        self._apply_theme_styles()
        self.log_layout.addWidget(self.log_output)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.log_container)
    def _get_feedback_dir(self) -> Path:
        """获取软件目录下的反馈材料文件夹。"""
        return cfg._get_application_path() / self.FEEDBACK_DIR_NAME
    def _ensure_feedback_dir(self) -> Path:
        """确保反馈材料文件夹存在。"""
        feedback_dir = self._get_feedback_dir()
        feedback_dir.mkdir(parents=True, exist_ok=True)
        return feedback_dir
    @staticmethod
    def _open_path(path: Path) -> None:
        """使用系统文件管理器打开文件或目录。"""
        if hasattr(os, 'startfile'):
            os.startfile(str(path))
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
    def _write_log_file(self, filename: str) -> Path | None:
        """将当前保留日志写入反馈目录中的指定文件。"""
        log_content = '\n'.join(self._raw_logs)
        if not log_content.strip():
            return
        else:
            feedback_dir = self._ensure_feedback_dir()
            log_file = feedback_dir / filename
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write(log_content)
            return log_file
    def save_latest_log_snapshot(self) -> Path | None:
        """关闭软件时覆盖保存最近一份日志，避免用户忘记手动导出。"""
        try:
            return self._write_log_file('latest.log')
        except Exception:
            return None
    def _open_feedback_folder(self):
        """导出当前日志到反馈材料文件夹，并直接打开目录。"""
        try:
            feedback_dir = self._ensure_feedback_dir()
            timestamp = QDateTime.currentDateTime().toString('yyyyMMdd_hhmmss')
            log_file = self._write_log_file(f'运行日志_{timestamp}.log')
            if log_file is not None:
                self.append_log(f'[系统] 当前日志已导出到: {log_file}')
            else:
                self.append_log(f'[系统] 日志为空，已打开日志文件夹: {feedback_dir}')
            self._open_path(feedback_dir)
        except Exception as e:
            self.append_log(f'[系统] 打开反馈材料文件夹失败: {e}')
    def _apply_theme_styles(self):
        """应用液态玻璃主题样式"""
        from src.gui.liquid_glass import palette, rgba, _css_color
        pal = palette()
        field = _css_color(rgba(pal['field'], 200))
        border = _css_color(pal['field_border'])
        hover_border = pal['accent'].name()
        text_color = pal['input_text'].name()
        self.log_container.setStyleSheet('QWidget#logContainer { background-color: transparent; border: none; }')
        self.log_output.setStyleSheet(f'''
            TextEdit {{
                background-color: {field};
                border: 1px solid {border};
                border-radius: 12px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 12px;
                color: {text_color};
                padding: 10px;
                selection-background-color: {pal['accent'].name()};
                selection-color: #ffffff;
            }}
            TextEdit:hover {{
                border: 1px solid {hover_border};
            }}
        ''')
    def append_log(self, text: str):
        """追加日志\n\n        Args:\n            text: 原始简体中文日志文本\n        """
        self._raw_logs.append(text)
        if len(self._raw_logs) > self.MAX_LOG_LINES:
            self._raw_logs = self._raw_logs[-self.MAX_LOG_LINES:]
        display_text = L(text)
        self.log_output.append(display_text)
    def get_log_content(self) -> str:
        """获取日志内容（原始简体中文）"""
        return '\n'.join(self._raw_logs)
    def refresh_theme(self):
        """刷新主题样式"""
        self._apply_theme_styles()
    def refresh_language(self):
        """刷新语言设置"""
        self.log_header_label.setText(L('运行日志'))
        self.feedback_folder_button.setToolTip(L('打开反馈材料文件夹，并导出当前保留日志'))
        self.log_output.clear()
        for log_line in self._raw_logs:
            display_text = L(log_line)
            self.log_output.append(display_text)