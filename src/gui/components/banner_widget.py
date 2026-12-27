"""顶部控制条 - 精简版：预设选择、主题切换（跟随系统/亮色/暗黑）、状态与运行时间"""
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame
from qfluentwidgets import CardWidget, CaptionLabel, ComboBox, FluentIcon, SwitchButton, ToolButton, isDarkTheme
from src.config import cfg
from src.gui.components.liquid_theme_segment import LiquidThemeSegment
from src.services.language_service import L, language_service


class StatusPill(QFrame):
    """右侧状态胶囊：自绘圆角玻璃底，保证圆角一定生效。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bg = QColor(255, 255, 255, 22)
        self._border = QColor(255, 255, 255, 52)

    def set_colors(self, bg: QColor, border: QColor):
        self._bg = QColor(bg)
        self._border = QColor(border)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = rect.height() / 2.0
        p.setPen(QPen(self._border, 1.0))
        p.setBrush(self._bg)
        p.drawRoundedRect(rect, radius, radius)
        p.end()


class BannerWidget(QWidget):
    preset_changed = Signal(str)
    theme_changed = Signal(str)
    debug_hotkey_toggled = Signal(bool)
    add_preset_requested = Signal()
    rename_preset_requested = Signal()
    delete_preset_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._last_status_value = '已停止'
        self._last_run_time_text = '00:00:00'
        self._init_ui()

    def _init_ui(self):
        self.banner = CardWidget(self)
        self.banner.setObjectName('topControlBar')
        self.banner_layout = QHBoxLayout(self.banner)
        self.banner_layout.setContentsMargins(20, 11, 20, 11)
        self.banner_layout.setSpacing(10)
        self._setup_preset()
        self.banner_layout.addSpacing(18)
        self._setup_theme()
        self.banner_layout.addStretch(1)
        self._setup_status()
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.banner)

    def _setup_preset(self):
        self.preset_label = CaptionLabel(L('预设'), self.banner)
        self.preset_label.setStyleSheet('color: #94a3b8; font-size: 12px; font-weight: 500;')
        self.presetComboBox = ComboBox(self.banner)
        self._populate_preset_combobox()
        self._set_current_preset(cfg.current_preset_name)
        self.presetComboBox.setFixedWidth(160)
        self.presetComboBox.setFixedHeight(32)
        self.presetComboBox.currentIndexChanged.connect(self._on_preset_combo_changed)
        self.addPresetButton = ToolButton(self.banner)
        self.addPresetButton.setIcon(FluentIcon.ADD)
        self.addPresetButton.setToolTip(L('按当前预设类型新增一个预设'))
        self.addPresetButton.setFixedSize(28, 28)
        self.addPresetButton.setCursor(Qt.PointingHandCursor)
        self.addPresetButton.clicked.connect(lambda: self.add_preset_requested.emit())
        self.renamePresetButton = ToolButton(self.banner)
        self.renamePresetButton.setIcon(FluentIcon.EDIT)
        self.renamePresetButton.setToolTip(L('重命名当前预设'))
        self.renamePresetButton.setFixedSize(28, 28)
        self.renamePresetButton.setCursor(Qt.PointingHandCursor)
        self.renamePresetButton.clicked.connect(lambda: self.rename_preset_requested.emit())
        self.deletePresetButton = ToolButton(self.banner)
        self.deletePresetButton.setIcon(FluentIcon.DELETE)
        self.deletePresetButton.setToolTip(L('删除当前预设'))
        self.deletePresetButton.setFixedSize(28, 28)
        self.deletePresetButton.setCursor(Qt.PointingHandCursor)
        self.deletePresetButton.clicked.connect(lambda: self.delete_preset_requested.emit())
        self.banner_layout.addWidget(self.preset_label, 0, Qt.AlignVCenter)
        self.banner_layout.addWidget(self.presetComboBox, 0, Qt.AlignVCenter)
        self.banner_layout.addWidget(self.addPresetButton, 0, Qt.AlignVCenter)
        self.banner_layout.addWidget(self.renamePresetButton, 0, Qt.AlignVCenter)
        self.banner_layout.addWidget(self.deletePresetButton, 0, Qt.AlignVCenter)
        self._update_preset_buttons_state()

    def _setup_theme(self):
        self.theme_label = CaptionLabel(L('主题'), self.banner)
        self.theme_label.setStyleSheet('color: #94a3b8; font-size: 12px; font-weight: 500;')
        self.theme_segment = LiquidThemeSegment(self.banner)
        self.theme_segment.setFixedHeight(38)
        self.theme_segment.addItem('System', L('跟随系统'))
        self.theme_segment.addItem('Light', L('亮色'))
        self.theme_segment.addItem('Dark', L('暗黑'))
        setting = cfg.get_global_setting('theme', 'Light')
        if setting not in ('System', 'Light', 'Dark'):
            setting = 'Light'
        self.theme_segment.setCurrentItem(setting)
        self.theme_segment.currentItemChanged.connect(lambda mode: self.theme_changed.emit(mode))
        self.banner_layout.addWidget(self.theme_label, 0, Qt.AlignVCenter)
        self.banner_layout.addWidget(self.theme_segment, 0, Qt.AlignVCenter)
        self.banner_layout.addSpacing(14)
        self._setup_debug_toggle()

    def _setup_debug_toggle(self):
        """主题右侧的「调试」开关：开启后才显示调试快捷键卡片并启用其热键。"""
        self.debug_label = CaptionLabel(L('调试'), self.banner)
        self.debug_label.setStyleSheet('color: #94a3b8; font-size: 12px; font-weight: 500;')
        self.debugSwitch = SwitchButton(self.banner)
        self.debugSwitch.setOnText('')
        self.debugSwitch.setOffText('')
        self.debugSwitch.setChecked(bool(cfg.get_global_setting('enable_debug_hotkey', False)))
        self.debugSwitch.setFixedSize(48, 24)
        self.debugSwitch.setToolTip(L('开启后显示调试快捷键卡片，并启用调试截图快捷键'))
        self.debugSwitch.setCursor(Qt.PointingHandCursor)
        self.debugSwitch.checkedChanged.connect(self._on_debug_switch_changed)
        self.banner_layout.addWidget(self.debug_label, 0, Qt.AlignVCenter)
        self.banner_layout.addWidget(self.debugSwitch, 0, Qt.AlignVCenter)

    def set_debug_hotkey_widget(self, widget):
        """把设置页提供的调试快捷键控件放在「调试」开关右侧，随开关显隐。"""
        self.debugHotkeyWidget = widget
        index = self.banner_layout.indexOf(self.debugSwitch) + 1
        self.banner_layout.insertSpacing(index, 12)
        self.banner_layout.insertWidget(index + 1, widget, 0, Qt.AlignVCenter)

    def set_preset_hotkey_widget(self, widget):
        """把预设切换键控件放在顶部预设下拉框和增删按钮右侧。"""
        self.presetHotkeyWidget = widget
        index = self.banner_layout.indexOf(self.deletePresetButton) + 1
        self.banner_layout.insertSpacing(index, 14)
        self.banner_layout.insertWidget(index + 1, widget, 0, Qt.AlignVCenter)

    def _on_debug_switch_changed(self, checked: bool):
        self.debug_hotkey_toggled.emit(bool(checked))

    def set_debug_hotkey_enabled(self, enabled: bool):
        """程序化同步开关与调试快捷键控件的显隐（不触发信号）。"""
        self.debugSwitch.blockSignals(True)
        self.debugSwitch.setChecked(bool(enabled))
        self.debugSwitch.blockSignals(False)
        if hasattr(self, 'debugHotkeyWidget'):
            self.debugHotkeyWidget.setVisible(bool(enabled))

    def _setup_status(self):
        self.status_container = StatusPill(self.banner)
        self.status_container.setObjectName('statusPill')
        status_layout = QHBoxLayout(self.status_container)
        status_layout.setContentsMargins(14, 7, 14, 7)
        status_layout.setSpacing(8)
        status_layout.setAlignment(Qt.AlignCenter)
        self.status_dot = QLabel(self.status_container)
        self.status_dot.setFixedSize(9, 9)
        self.status_dot.setStyleSheet('QLabel { background-color: #94a3b8; border-radius: 4px; border: none; }')
        self.status_text = CaptionLabel(L('已停止'), self.status_container)
        self.status_text.setStyleSheet('color: #94a3b8; font-size: 12px; font-weight: 600; background: transparent; border: none;')
        self.run_time_label = CaptionLabel('00:00:00', self.status_container)
        self.run_time_label.setStyleSheet("color: #94a3b8; font-size: 12px; font-family: 'Consolas', 'Monaco', monospace; background: transparent; border: none;")
        status_layout.addWidget(self.status_dot, 0, Qt.AlignVCenter)
        status_layout.addWidget(self.status_text, 0, Qt.AlignVCenter)
        status_layout.addWidget(self.run_time_label, 0, Qt.AlignVCenter)
        self.banner_layout.addWidget(self.status_container, 0, Qt.AlignVCenter)

    def _populate_preset_combobox(self):
        self.presetComboBox.clear()
        self._preset_label_to_name = {}
        for preset_name, display_label in cfg.get_preset_selection_items():
            label_text = L(display_label)
            self.presetComboBox.addItem(label_text)
            self._preset_label_to_name[label_text] = str(preset_name)

    def _update_preset_combo_tooltip(self):
        """当前预设绑定的键位放在悬停提示里，不写进下拉框文字。"""
        preset_name = self._get_preset_name_by_display_name(self.presetComboBox.currentText())
        name_str = str(preset_name)
        if name_str.isdigit() and 1 <= int(name_str) <= 9:
            modifier = str(cfg.get_global_setting('preset_hotkey_modifier', 'Ctrl') or 'Ctrl').strip().title()
            if modifier not in ('Ctrl', 'Alt', 'Shift'):
                modifier = 'Ctrl'
            self.presetComboBox.setToolTip(L(f'快捷键：{modifier}+{name_str}（按住绑定的切换键 + 数字 1-9 切换预设）'))
        else:
            self.presetComboBox.setToolTip('')

    def _get_preset_name_by_display_name(self, display_name: str):
        return getattr(self, '_preset_label_to_name', {}).get(display_name, cfg.current_preset_name)

    def _set_current_preset(self, preset_name: str):
        for label_text, candidate_name in getattr(self, '_preset_label_to_name', {}).items():
            if str(candidate_name) == str(preset_name):
                self.presetComboBox.setCurrentText(label_text)
                self._update_preset_combo_tooltip()
                return
        if self.presetComboBox.count() > 0:
            self.presetComboBox.setCurrentIndex(0)
        self._update_preset_combo_tooltip()

    def _on_preset_combo_changed(self, _index: int):
        preset_name = self._get_preset_name_by_display_name(self.presetComboBox.currentText())
        self._update_preset_combo_tooltip()
        self._update_preset_buttons_state()
        if preset_name:
            self.preset_changed.emit(str(preset_name))

    def _update_preset_buttons_state(self):
        preset_name = self._get_preset_name_by_display_name(self.presetComboBox.currentText())
        can_delete = preset_name in cfg.presets and (not cfg.is_default_preset_slot(preset_name))
        self.deletePresetButton.setEnabled(can_delete)
        # 智能钓鱼 / 预设参数为固定默认预设，只允许重命名后面新增的预设
        self.renamePresetButton.setEnabled(preset_name in cfg.presets and not cfg.is_default_preset_slot(preset_name))
        self.renamePresetButton.setToolTip(
            L('默认预设不可重命名') if cfg.is_default_preset_slot(preset_name) else L('重命名当前预设')
        )
        self.addPresetButton.setEnabled(bool(cfg.presets))

    def refresh_preset_list(self, target_preset_name=None):
        """重新填充顶部预设下拉框，并同步当前项与增删按钮状态。"""
        preset_names = cfg.get_sorted_preset_names()
        target = str(target_preset_name) if target_preset_name is not None else cfg.current_preset_name
        if target not in preset_names:
            if cfg.current_preset_name in preset_names:
                target = cfg.current_preset_name
            elif preset_names:
                target = str(preset_names[0])
            else:
                target = ''
        self.presetComboBox.blockSignals(True)
        self._populate_preset_combobox()
        if preset_names:
            self._set_current_preset(target)
        else:
            self.presetComboBox.setToolTip('')
        self.presetComboBox.blockSignals(False)
        self._update_preset_buttons_state()

    def set_current_preset(self, preset: str):
        self.presetComboBox.blockSignals(True)
        self._set_current_preset(preset)
        self.presetComboBox.blockSignals(False)
        self._update_preset_buttons_state()

    def set_theme(self, theme_name: str):
        value = str(theme_name or '').strip().lower()
        if value == 'system':
            mode = 'System'
        elif value == 'dark':
            mode = 'Dark'
        else:
            mode = 'Light'
        self.theme_segment.blockSignals(True)
        self.theme_segment.setCurrentItem(mode)
        self.theme_segment.blockSignals(False)

    def update_run_time(self, time_str: str):
        self._last_run_time_text = time_str
        self.run_time_label.setText(time_str)

    @staticmethod
    def _normalize_status_text(status: str) -> str:
        return language_service.to_simplified(status or '') or ''

    def update_status(self, status: str):
        self._last_status_value = status or ''
        normalized_status = self._normalize_status_text(status)
        dark = isDarkTheme()
        if normalized_status == '运行中':
            color = '#4ade80' if dark else '#16a34a'
            label = L('运行中')
            dot = color
        elif '暂停' in normalized_status:
            color = '#fbbf24' if dark else '#d97706'
            label = L('已暂停')
            dot = color
        elif '停止' in normalized_status:
            color = '#94a3b8' if dark else '#64748b'
            label = L('已停止')
            dot = color
        else:
            color = '#94a3b8' if dark else '#64748b'
            label = normalized_status or L('已停止')
            dot = color
        self.status_dot.setStyleSheet(f'QLabel {{ background-color: {dot}; border-radius: 4px; border: none; }}')
        self.status_text.setText(label)
        self.status_text.setStyleSheet(f'color: {color}; font-size: 12px; font-weight: 600; background: transparent; border: none;')
        self.run_time_label.setStyleSheet(
            f"color: {color}; font-size: 12px; font-family: 'Consolas', 'Monaco', monospace; background: transparent; border: none;")

    def refresh_theme(self):
        self.update_status(self._last_status_value)

    def refresh_preset_controls(self):
        self.refresh_preset_list()

    def refresh_language(self):
        self.preset_label.setText(L('预设'))
        self.theme_label.setText(L('主题'))
        self.debug_label.setText(L('调试'))
        self.debugSwitch.setToolTip(L('开启后显示调试快捷键卡片，并启用调试截图快捷键'))
        self.theme_segment.setItemText('System', L('跟随系统'))
        self.theme_segment.setItemText('Light', L('亮色'))
        self.theme_segment.setItemText('Dark', L('暗黑'))
        self.addPresetButton.setToolTip(L('按当前预设类型新增一个预设'))
        self.renamePresetButton.setToolTip(L('重命名当前预设'))
        self.deletePresetButton.setToolTip(L('删除当前预设'))
        self.refresh_preset_list()
        self.update_status(self._last_status_value)
        self.update_run_time(self._last_run_time_text)