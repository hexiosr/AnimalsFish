# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\gui\\settings_interface.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QSizePolicy, QGraphicsOpacityEffect
from PySide6.QtCore import Qt, Signal
from copy import deepcopy
from qfluentwidgets import ScrollArea, SettingCardGroup, SettingCard, FluentIcon, SpinBox, DoubleSpinBox, SwitchSettingCard, SwitchButton, Slider, BodyLabel, CaptionLabel, ComboBox, PrimaryPushButton, PushButton, InfoBar, InfoBarPosition, MessageBox, MessageBoxBase, SubtitleLabel, LineEdit
from src.config import cfg
from src.gui.components.key_binding_widget import KeyBindingWidget
from src.services.language_service import L
from src.services.language_service import language_service
class PresetNameDialog(MessageBoxBase):
    """预设命名/重命名对话框"""
    def __init__(self, default_name='', parent=None, title=None, content=None, placeholder=None):
        super().__init__(parent)
        self.titleLabel = SubtitleLabel(L(title or '预设名称'), self)
        self.contentLabel = BodyLabel(L(content or '请输入新预设的名称：'), self)
        self.nameLineEdit = LineEdit(self)
        self.nameLineEdit.setPlaceholderText(L(placeholder or '例如：夜钓参数'))
        self.nameLineEdit.setText(default_name)
        self.nameLineEdit.setClearButtonEnabled(True)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(self.contentLabel)
        self.viewLayout.addWidget(self.nameLineEdit)
        self.yesButton.setText(L('确定'))
        self.cancelButton.setText(L('取消'))
        self.widget.setMinimumWidth(320)
    def get_preset_name(self):
        return self.nameLineEdit.text().strip()
    def refresh_language(self):
        """刷新预设命名弹窗语言"""
        self.titleLabel.setText(L(language_service.to_simplified(self.titleLabel.text()) or '预设名称'))
        self.contentLabel.setText(L(language_service.to_simplified(self.contentLabel.text()) or '请输入新预设的名称：'))
        placeholder = self.nameLineEdit.placeholderText().strip()
        self.nameLineEdit.setPlaceholderText(L(language_service.to_simplified(placeholder) or '例如：夜钓参数'))
        self.yesButton.setText(L(language_service.to_simplified(self.yesButton.text()) or '确定'))
        self.cancelButton.setText(L(language_service.to_simplified(self.cancelButton.text()) or '取消'))
class StepOnlyMixin:
    """数值框只允许通过 +/- 按钮改值：禁止键盘输入、滚轮、点击文字区全选。"""
    def _apply_step_only(self):
        self.setKeyboardTracking(False)
        self.setFocusPolicy(Qt.NoFocus)
        edit = self.lineEdit()
        edit.setFocusPolicy(Qt.NoFocus)
        edit.setAttribute(Qt.WA_TransparentForMouseEvents, True)
    def wheelEvent(self, event):
        event.ignore()
    def keyPressEvent(self, event):
        event.ignore()
    def mousePressEvent(self, event):
        # 点击文字区不做任何事（文字层已对鼠标透明，事件落到这里）
        event.accept()
    def mouseDoubleClickEvent(self, event):
        event.accept()
    def mouseMoveEvent(self, event):
        event.accept()
    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.lineEdit().deselect()
    def stepBy(self, steps):
        # 不走 Qt 的 stepBy（它会按光标所在数位决定步进幅度，导致 99→10 这类跳变），直接按 singleStep 加减
        self.setValue(self.value() + steps * self.singleStep())
        self.lineEdit().deselect()
class SmartDoubleSpinBox(DoubleSpinBox):
    """智能格式化 DoubleSpinBox，自动去除末尾多余的 0"""
    def textFromValue(self, value):
        """格式化显示值，按控件精度去除末尾多余的 0。"""
        decimals = max(self.decimals(), 0)
        if decimals == 0:
            return str(int(round(value)))
        else:
            text = f'{value:.{decimals}f}'
            integer_part, decimal_part = text.split('.')
            decimal_part = decimal_part.rstrip('0')
            min_decimals = 1 if decimals == 1 else 2
            if len(decimal_part) < min_decimals:
                decimal_part = decimal_part.ljust(min_decimals, '0')
            return f'{integer_part}.{decimal_part}'
class NoWheelDoubleSpinBox(StepOnlyMixin, SmartDoubleSpinBox):
    """钓鱼参数数值框：只能用 +/- 按钮加减，禁止滚轮、键盘输入与点击全选。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._apply_step_only()


class NoWheelSpinBox(StepOnlyMixin, SpinBox):
    """整数数值框：只能用 +/- 按钮加减。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._apply_step_only()


class SettingsInterface(ScrollArea):
    """设置卡片容器：卡片分组会被搬到主页平铺显示，本容器自身不展示。"""
    hotkey_changed_signal = Signal(str)
    debug_hotkey_changed_signal = Signal(str)
    preset_hotkey_modifier_changed_signal = Signal(str)
    preset_list_changed_signal = Signal()
    gamepad_mapping_changed_signal = Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('settingsInterface')
        self._loading_ui = False
        self.scrollWidget = QWidget()
        self.setWidget(self.scrollWidget)
        self.setWidgetResizable(True)
        self.vBoxLayout = QVBoxLayout(self.scrollWidget)
        self.vBoxLayout.setContentsMargins(36, 10, 36, 10)
        self.vBoxLayout.setSpacing(12)
        self.vBoxLayout.setAlignment(Qt.AlignTop)
        # 预设切换快捷键不单独占左侧分组：做成紧凑控件挂到顶部预设下拉框右侧
        self.presetHotkeyWidget = QWidget(self)
        self.presetHotkeyWidget.setObjectName('presetHotkeyWidget')
        preset_hotkey_layout = QHBoxLayout(self.presetHotkeyWidget)
        preset_hotkey_layout.setContentsMargins(0, 0, 0, 0)
        preset_hotkey_layout.setSpacing(8)
        self.presetHotkeyLabel = CaptionLabel(L('切换键'), self.presetHotkeyWidget)
        self.presetHotkeyLabel.setStyleSheet('color: #94a3b8; font-size: 12px; font-weight: 500; background: transparent;')
        self.presetHotkeyModifierComboBox = ComboBox(self.presetHotkeyWidget)
        self.presetHotkeyModifierComboBox.addItems(['Ctrl', 'Alt', 'Shift'])
        self.presetHotkeyModifierComboBox.setCurrentText(cfg.get_global_setting('preset_hotkey_modifier', 'Ctrl'))
        self.presetHotkeyModifierComboBox.setFixedWidth(82)
        self.presetHotkeyModifierComboBox.setFixedHeight(32)
        self.presetHotkeyModifierComboBox.setToolTip(L('按住绑定的切换键 + 数字 1-9 快速切换对应预设'))
        preset_hotkey_layout.addWidget(self.presetHotkeyLabel, 0, Qt.AlignVCenter)
        preset_hotkey_layout.addWidget(self.presetHotkeyModifierComboBox, 0, Qt.AlignVCenter)
        self.fishingGroup = SettingCardGroup(L('钓鱼参数配置'), self.scrollWidget)
        self.castTimeCard = self._create_double_spinbox_card(icon=FluentIcon.UPDATE, title=L('抛竿时间'), content=L('按下抛竿键的持续时间 (秒)'), config_key='cast_time')
        self.fishingGroup.addSettingCard(self.castTimeCard)
        self.reelInTimeCard = self._create_double_spinbox_card(icon=FluentIcon.SPEED_HIGH, title=L('收线时间'), content=L('按下收线键的持续时间 (秒)'), config_key='reel_in_time')
        self.fishingGroup.addSettingCard(self.reelInTimeCard)
        self.releaseTimeCard = self._create_double_spinbox_card(icon=FluentIcon.SPEED_OFF, title=L('放线时间'), content=L('松开按键的持续时间 (秒)'), config_key='release_time')
        self.fishingGroup.addSettingCard(self.releaseTimeCard)
        self.cycleIntervalCard = self._create_double_spinbox_card(icon=FluentIcon.HISTORY, title=L('循环间隔'), content=L('两次循环之间的等待时间 (秒)'), config_key='cycle_interval')
        self.fishingGroup.addSettingCard(self.cycleIntervalCard)
        self.maxPullsCard = SettingCard(FluentIcon.SYNC, L('最大拉竿次数'), L('单次钓鱼过程中的最大拉竿尝试次数'))
        self.maxPullsSpinBox = NoWheelSpinBox(self.maxPullsCard)
        self.maxPullsSpinBox.setRange(1, 100)
        self.maxPullsCard.hBoxLayout.addWidget(self.maxPullsSpinBox, 0, Qt.AlignRight)
        margins = self.maxPullsCard.hBoxLayout.contentsMargins()
        self.maxPullsCard.hBoxLayout.setContentsMargins(margins.left(), margins.top(), 16, margins.bottom())
        self.fishingGroup.addSettingCard(self.maxPullsCard)
        self.smartVelocityThresholdCard = self._create_double_spinbox_card(icon=FluentIcon.SPEED_HIGH, title=L('智能松手阈值'), content=L('指针角速度超过该阈值时提前放线 (°/s)'), config_key='smart_velocity_threshold', minimum=1.0, maximum=30.0, step=0.5, decimals=1)
        self.fishingGroup.addSettingCard(self.smartVelocityThresholdCard)
        self.vBoxLayout.addWidget(self.fishingGroup)
        self.saveResetButtonWidget = QWidget(self)
        self.saveResetButtonLayout = QHBoxLayout(self.saveResetButtonWidget)
        self.saveResetButtonLayout.setContentsMargins(0, 0, 0, 0)
        self.saveResetButtonLayout.setSpacing(10)
        self.saveResetButtonLayout.addStretch(1)
        self.resetFishingConfigButton2 = PushButton(L('恢复默认'), self.saveResetButtonWidget)
        self.resetFishingConfigButton2.setFixedWidth(100)
        self.savePresetButton = PrimaryPushButton(L('保存钓鱼配置'), self.saveResetButtonWidget)
        self.savePresetButton.setFixedWidth(120)
        self.saveResetButtonLayout.addWidget(self.resetFishingConfigButton2)
        self.saveResetButtonLayout.addWidget(self.savePresetButton)
        self.vBoxLayout.addWidget(self.saveResetButtonWidget, 0, Qt.AlignRight)
        self.globalGroup = SettingCardGroup(L('全局配置'), self.scrollWidget)
        self.hotkeyCard = SettingCard(FluentIcon.SETTING, L('启动/暂停键盘快捷键'), L('设置启动/暂停脚本的键盘快捷键'))
        self.hotkeyLineEdit = KeyBindingWidget(self.hotkeyCard)
        self.hotkeyLineEdit.setFixedWidth(78)
        self.hotkeyCard.hBoxLayout.addWidget(self.hotkeyLineEdit, 0, Qt.AlignRight)
        margins = self.hotkeyCard.hBoxLayout.contentsMargins()
        self.hotkeyCard.hBoxLayout.setContentsMargins(margins.left(), margins.top(), 16, margins.bottom())
        self.globalGroup.addSettingCard(self.hotkeyCard)
        # 手柄快捷键独立成卡片，右侧开关控制是否启用；关闭时键位置灰且不可用
        self.gamepadHotkeyCard = SettingCard(FluentIcon.GAME, L('启动/暂停手柄快捷键'), L('设置启动/暂停脚本的手柄快捷键'))
        self.hotkeyGamepadLineEdit = KeyBindingWidget(self.gamepadHotkeyCard)
        self.hotkeyGamepadLineEdit.set_gamepad_mode(True)
        self.hotkeyGamepadLineEdit.setFixedWidth(78)
        self.hotkeyGamepadLineEdit.setPlaceholderText(L('手柄'))
        toggle_gamepad_mapping = cfg.get_gamepad_mapping('toggle')
        self.hotkeyGamepadLineEdit.set_gamepad_binding(toggle_gamepad_mapping)
        self.gamepadHotkeyCard.hBoxLayout.addWidget(self.hotkeyGamepadLineEdit, 0, Qt.AlignRight)
        self.gamepadHotkeyCard.hBoxLayout.addSpacing(5)
        self.hotkeyGamepadModeCombo = self._create_gamepad_mode_combo(self.gamepadHotkeyCard, toggle_gamepad_mapping.get('mode', 'press'))
        self.gamepadHotkeyCard.hBoxLayout.addWidget(self.hotkeyGamepadModeCombo, 0, Qt.AlignRight)
        self.gamepadHotkeyCard.hBoxLayout.addSpacing(5)
        self.hotkeyGamepadHoldSpinBox = self._create_gamepad_hold_spinbox(self.gamepadHotkeyCard, toggle_gamepad_mapping.get('hold_ms', cfg.GAMEPAD_HOLD_MS))
        self.gamepadHotkeyCard.hBoxLayout.addWidget(self.hotkeyGamepadHoldSpinBox, 0, Qt.AlignRight)
        self.hotkeyGamepadModeCombo.hide()
        self.hotkeyGamepadHoldSpinBox.hide()
        self.gamepadHotkeyCard.hBoxLayout.addSpacing(10)
        self.gamepadSwitch = SwitchButton(self.gamepadHotkeyCard)
        self.gamepadSwitch.setOnText('')
        self.gamepadSwitch.setOffText('')
        self.gamepadSwitch.setFixedSize(48, 24)
        self.gamepadSwitch.setToolTip(L('开启/关闭手柄快捷键'))
        self.gamepadHotkeyCard.hBoxLayout.addWidget(self.gamepadSwitch, 0, Qt.AlignVCenter)
        margins = self.gamepadHotkeyCard.hBoxLayout.contentsMargins()
        self.gamepadHotkeyCard.hBoxLayout.setContentsMargins(margins.left(), margins.top(), 16, margins.bottom())
        self.globalGroup.addSettingCard(self.gamepadHotkeyCard)
        # 调试快捷键不占全局配置卡片：做成紧凑控件，由 main_window 挂到顶部「调试」开关右侧
        self.debugHotkeyWidget = QWidget(self)
        self.debugHotkeyWidget.setObjectName('debugHotkeyWidget')
        debug_layout = QHBoxLayout(self.debugHotkeyWidget)
        debug_layout.setContentsMargins(0, 0, 0, 0)
        debug_layout.setSpacing(8)
        self.debugHotkeyLabel = CaptionLabel(L('调试快捷键'), self.debugHotkeyWidget)
        self.debugHotkeyLabel.setStyleSheet('color: #94a3b8; font-size: 12px; font-weight: 500; background: transparent;')
        self.debugHotkeyLineEdit = KeyBindingWidget(self.debugHotkeyWidget)
        self.debugHotkeyLineEdit.setFixedWidth(78)
        self.debugHotkeyLineEdit.setFixedHeight(32)
        self.debugHotkeyLineEdit.setToolTip(L('设置用于触发调试功能的全局键盘快捷键。'))
        debug_layout.addWidget(self.debugHotkeyLabel, 0, Qt.AlignVCenter)
        debug_layout.addWidget(self.debugHotkeyLineEdit, 0, Qt.AlignVCenter)
        # 开关关闭时整个控件不显示
        self.debugHotkeyWidget.setVisible(bool(cfg.get_global_setting('enable_debug_hotkey', False)))
        self.jiashiCard = SwitchSettingCard(FluentIcon.CARE_UP_SOLID, L('自动加时'), L('检测到加时弹窗时自动点击\'是\''))
        self.globalGroup.addSettingCard(self.jiashiCard)
        self.antiAfkCard = SwitchSettingCard(FluentIcon.VIEW, L('视觉防挂机'), L('检测挂机弹窗并自动点击恢复'))
        self.globalGroup.addSettingCard(self.antiAfkCard)
        self.jitterCard = SettingCard(FluentIcon.SYNC, L('时间抖动范围'), L('操作时间的随机波动百分比'))
        self.jitterSlider = Slider(Qt.Orientation.Horizontal)
        self.jitterLabel = BodyLabel('0%')
        self.jitterLabel.setFixedWidth(36)
        self.jitterLabel.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.jitterSlider.setRange(0, 30)
        self.jitterCard.hBoxLayout.addStretch(1)
        self.jitterCard.hBoxLayout.addWidget(self.jitterSlider)
        self.jitterCard.hBoxLayout.addSpacing(10)
        self.jitterCard.hBoxLayout.addWidget(self.jitterLabel)
        self.jitterCard.hBoxLayout.addSpacing(14)
        self.globalGroup.addSettingCard(self.jitterCard)
        self.resetHotkeyConfigCard = SettingCard(FluentIcon.UPDATE, L('恢复默认热键'), L('将所有快捷键恢复为默认值'), parent=self.globalGroup)
        self.resetHotkeyConfigButton = PushButton(L('恢复'), self.resetHotkeyConfigCard)
        self.resetHotkeyConfigButton.setFixedWidth(80)
        self.resetHotkeyConfigCard.hBoxLayout.addWidget(self.resetHotkeyConfigButton, 0, Qt.AlignRight)
        margins = self.resetHotkeyConfigCard.hBoxLayout.contentsMargins()
        self.resetHotkeyConfigCard.hBoxLayout.setContentsMargins(margins.left(), margins.top(), 16, margins.bottom())
        self.globalGroup.addSettingCard(self.resetHotkeyConfigCard)
        self.vBoxLayout.addWidget(self.globalGroup)
        for group in [self.fishingGroup, self.globalGroup]:
            group.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.vBoxLayout.addStretch(1)
        self._load_settings_to_ui()
        self.resetFishingConfigButton2.setText(L('恢复默认'))
        self.savePresetButton.setText(L('保存钓鱼配置'))
        keybinding_widgets = [self.hotkeyLineEdit, self.hotkeyGamepadLineEdit, self.debugHotkeyLineEdit]
        for widget in keybinding_widgets:
            if hasattr(widget, 'refresh_language'):
                widget.refresh_language()
        self._refresh_gamepad_mode_combo(self.hotkeyGamepadModeCombo)
        self.resetHotkeyConfigButton.setText(L('恢复'))
        self._update_gamepad_hold_controls()
        self._connect_signals()
        self.setStyleSheet('QScrollArea {background-color: transparent; border: none;}')
        self.scrollWidget.setStyleSheet('QWidget {background-color: transparent;}')
    def _create_double_spinbox_card(self, icon, title, content, config_key, minimum=0.01, maximum=10.0, step=0.1, decimals=2):
        card = SettingCard(icon, title, content, parent=self.fishingGroup)
        spinbox = NoWheelDoubleSpinBox(card)
        spinbox.setRange(minimum, maximum)
        spinbox.setSingleStep(step)
        spinbox.setDecimals(decimals)
        card.hBoxLayout.addWidget(spinbox, 0, Qt.AlignRight)
        margins = card.hBoxLayout.contentsMargins()
        card.hBoxLayout.setContentsMargins(margins.left(), margins.top(), 16, margins.bottom())
        parts = config_key.split('_')
        attr_name = parts[0] + ''.join((x.title() for x in parts[1:])) + 'SpinBox'
        setattr(self, attr_name, spinbox)
        return card
    def _gamepad_mode_to_text(self, mode):
        if mode == 'hold':
            return L('长按')
        else:
            return L('单击')
    def _gamepad_mode_from_text(self, text):
        return 'hold' if text == L('长按') else 'press'
    def _create_gamepad_mode_combo(self, parent, mode='press'):
        combo = ComboBox(parent)
        combo.addItems([L('单击'), L('长按')])
        combo.setFixedWidth(72)
        combo.setCurrentText(self._gamepad_mode_to_text(mode))
        return combo
    def _refresh_gamepad_mode_combo(self, combo):
        """刷新手柄模式下拉框文案并保留当前值"""
        current_mode = self._gamepad_mode_from_text(combo.currentText())
        combo.blockSignals(True)
        combo.clear()
        combo.addItems([L('单击'), L('长按')])
        combo.setCurrentText(self._gamepad_mode_to_text(current_mode))
        combo.blockSignals(False)
    def _create_gamepad_hold_spinbox(self, parent, hold_ms=None):
        spinbox = SpinBox(parent)
        spinbox.setRange(cfg.GAMEPAD_HOLD_MS_MIN, cfg.GAMEPAD_HOLD_MS_MAX)
        spinbox.setSingleStep(100)
        spinbox.setSuffix(' ms')
        spinbox.setValue(cfg.normalize_gamepad_hold_ms(hold_ms))
        return spinbox
    def _update_gamepad_hold_controls(self):
        self.hotkeyGamepadHoldSpinBox.setEnabled(self.gamepadSwitch.isChecked() and self._gamepad_mode_from_text(self.hotkeyGamepadModeCombo.currentText()) == 'hold')
    def _apply_captured_gamepad_binding(self, mode_combo, hold_spinbox, mode, hold_ms):
        mode_combo.setCurrentText(self._gamepad_mode_to_text(mode))
        hold_spinbox.setValue(cfg.normalize_gamepad_hold_ms(hold_ms))
    def _update_gamepad_binding_visibility(self):
        """手柄快捷键开关：开启时可用，关闭时置灰且不可操作。"""
        enabled = self.gamepadSwitch.isChecked()
        if not enabled and self.hotkeyGamepadLineEdit.is_capturing:
            self.hotkeyGamepadLineEdit.stop_capture()
        self.hotkeyGamepadLineEdit.setEnabled(enabled)
        self.hotkeyGamepadModeCombo.setEnabled(enabled)
        self.hotkeyGamepadHoldSpinBox.setEnabled(enabled)
        if enabled:
            self.hotkeyGamepadLineEdit.setGraphicsEffect(None)
            self.hotkeyGamepadLineEdit.setToolTip(L('点击后按下手柄按键进行设置'))
        else:
            effect = self.hotkeyGamepadLineEdit.graphicsEffect()
            if not isinstance(effect, QGraphicsOpacityEffect):
                effect = QGraphicsOpacityEffect(self.hotkeyGamepadLineEdit)
                self.hotkeyGamepadLineEdit.setGraphicsEffect(effect)
            effect.setOpacity(0.35)
            self.hotkeyGamepadLineEdit.setToolTip(L('手柄快捷键已关闭，打开右侧开关后可用'))
        self._update_gamepad_hold_controls()

    def _on_gamepad_switch_changed(self, checked: bool):
        self._update_gamepad_binding_visibility()
        self._save_global_settings()

    def _connect_signals(self):
        self.savePresetButton.clicked.connect(self._save_preset_settings)
        self.presetHotkeyModifierComboBox.currentTextChanged.connect(self._save_preset_hotkey_modifier)
        self.hotkeyLineEdit.editingFinished.connect(self._save_global_settings)
        self.debugHotkeyLineEdit.editingFinished.connect(self._save_global_settings)
        self.jiashiCard.checkedChanged.connect(self._save_global_settings)
        self.antiAfkCard.checkedChanged.connect(self._save_global_settings)
        self.gamepadSwitch.checkedChanged.connect(self._on_gamepad_switch_changed)
        self.hotkeyGamepadLineEdit.gamepad_binding_captured.connect(lambda _button, mode, hold_ms: self._apply_captured_gamepad_binding(self.hotkeyGamepadModeCombo, self.hotkeyGamepadHoldSpinBox, mode, hold_ms))
        self.hotkeyGamepadLineEdit.editingFinished.connect(self._save_gamepad_mappings)
        self.hotkeyGamepadModeCombo.currentTextChanged.connect(self._save_gamepad_mappings)
        self.hotkeyGamepadModeCombo.currentTextChanged.connect(self._update_gamepad_hold_controls)
        self.hotkeyGamepadHoldSpinBox.valueChanged.connect(self._save_gamepad_mappings)
        self.jitterSlider.valueChanged.connect(lambda v: self.jitterLabel.setText(f'{v}%'))
        self.jitterSlider.sliderReleased.connect(self._save_global_settings)
        self.resetFishingConfigButton2.clicked.connect(self._on_reset_fishing_config)
        self.resetHotkeyConfigButton.clicked.connect(self._on_reset_hotkey_config)
    def showEvent(self, event):
        super().showEvent(event)
        self._load_settings_to_ui(cfg.current_preset_name)
    def _get_smart_fishing_preset_name(self):
        return cfg.get_smart_fishing_preset_name()
    def _is_smart_fishing_preset(self, preset_name=None):
        if preset_name is None:
            preset_name = self._get_selected_preset_name()
        return cfg.is_smart_fishing_preset(preset_name)
    def _update_fishing_cards_visibility(self, preset_name=None):
        smart = self._is_smart_fishing_preset(preset_name)
        self.castTimeCard.setVisible(True)
        self.releaseTimeCard.setVisible(True)
        self.cycleIntervalCard.setVisible(True)
        self.maxPullsCard.setVisible(True)
        self.smartVelocityThresholdCard.setVisible(smart)
        self.reelInTimeCard.setVisible(not smart)
        try:
            window = self.window()
            home = getattr(window, 'home_interface', None)
            if home is not None:
                home.reflow_group_grid(self.fishingGroup)
                home._relayout_cards()
        except Exception:
            pass
        self.vBoxLayout.update()
        self.scrollWidget.adjustSize()
    def _update_smart_reel_cards_state(self):
        smart_enabled = self._is_smart_fishing_preset()
        self.smartVelocityThresholdCard.setEnabled(smart_enabled)
        self.reelInTimeCard.setEnabled(not smart_enabled)
        self.reelInTimeSpinBox.setEnabled(not smart_enabled)
        if smart_enabled:
            self.reelInTimeCard.setContent(L('智能收杆已开启，该项不生效'))
            self.releaseTimeCard.setContent(L('智能收杆下仍生效，松手后放线时长 (秒)'))
        else:
            self.reelInTimeCard.setContent(L('按下收线键的持续时间 (秒)'))
            self.releaseTimeCard.setContent(L('松开按键的持续时间 (秒)'))
    def _get_selected_preset_name(self):
        """预设选择已统一到顶部控制条，当前编辑/保存的预设始终是运行时当前预设。"""
        return cfg.current_preset_name
    def _refresh_preset_selector(self, target_preset_name=None):
        """同步顶部预设下拉框的列表、当前项和增删按钮状态。"""
        window = self.window()
        home = getattr(window, 'home_interface', None)
        banner = getattr(home, 'banner_widget', None)
        if banner is not None and hasattr(banner, 'refresh_preset_list'):
            banner.refresh_preset_list(target_preset_name)
    def _save_preset_hotkey_modifier(self):
        modifier = self.presetHotkeyModifierComboBox.currentText() or 'Ctrl'
        if cfg.get_global_setting('preset_hotkey_modifier', 'Ctrl') != modifier:
            cfg.set_global_setting('preset_hotkey_modifier', modifier)
            cfg.save()
            self.preset_hotkey_modifier_changed_signal.emit(modifier)
            # 切换键变了，同步刷新顶部预设下拉框里显示的键位组合
            try:
                window = self.window()
                banner = getattr(getattr(window, 'home_interface', None), 'banner_widget', None)
                if banner is not None:
                    banner.refresh_preset_list(cfg.current_preset_name)
            except Exception:
                pass
    def _get_next_preset_name(self):
        preset_names = set(cfg.get_sorted_preset_names())
        next_index = 1
        while str(next_index) in preset_names:
            next_index += 1
        return str(next_index)
    def _make_unique_preset_display_name(self, base_name, exclude_preset_name=None):
        # ***<module>.SettingsInterface._make_unique_preset_display_name: Failure: Different control flow
        base_name = str(base_name or '').strip() or '新预设'
        existing_names = {cfg.get_preset_display_name(preset_name) for preset_name in cfg.get_sorted_preset_names() if preset_name != exclude_preset_name}
        if base_name not in existing_names:
            return base_name
        else:
            suffix = 2
            while f'{base_name}{suffix}' in existing_names:
                suffix += 1
            return f'{base_name}{suffix}'
    def _reindex_presets(self):
        ordered_names = cfg.get_sorted_preset_names()
        mapping = {old_name: str(index) for index, old_name in enumerate(ordered_names, start=1)}
        if all((old_name == new_name for old_name, new_name in mapping.items())):
            return mapping
        else:
            cfg.presets = {mapping[old_name]: deepcopy(cfg.presets[old_name]) for old_name in ordered_names}
            return mapping
    def _notify_runtime_preset_changed(self, preset_name):
        window = self.window()
        if not window:
            return
        else:
            if hasattr(window, 'home_interface'):
                window.home_interface.banner_widget.set_current_preset(preset_name)
            if hasattr(window, 'on_preset_changed'):
                window.on_preset_changed(preset_name)
    def _on_add_preset(self):
        source_preset_name = self._get_selected_preset_name()
        source_preset = deepcopy(cfg.get_preset(source_preset_name, {}))
        new_preset_name = self._get_next_preset_name()
        default_display_name = self._make_unique_preset_display_name(cfg.get_preset_display_name(source_preset_name))
        dialog = PresetNameDialog(default_display_name, self.window())
        if not dialog.exec():
            return
        else:
            custom_display_name = dialog.get_preset_name()
            if not custom_display_name:
                InfoBar.warning(title=L('名称为空'), content=L('请输入预设名称'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
                return
            else:
                normalized_display_name = self._make_unique_preset_display_name(custom_display_name)
                if normalized_display_name != custom_display_name:
                    InfoBar.warning(title=L('名称重复'), content=L(f'已存在同名预设，建议使用：{normalized_display_name}'), duration=2500, position=InfoBarPosition.TOP, parent=self.window())
                    return
                else:
                    source_preset['display_name'] = normalized_display_name
                    cfg.presets[new_preset_name] = source_preset
                    cfg.load_preset(new_preset_name)
                    cfg.save()
                    self.preset_list_changed_signal.emit()
                    self._load_settings_to_ui(new_preset_name)
                    self._notify_runtime_preset_changed(new_preset_name)
                    template_name = cfg.get_preset_template_name(new_preset_name)
                    InfoBar.success(title=L('新增成功'), content=L(f'已新增预设 {normalized_display_name}（{template_name}）'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
    def _on_rename_preset(self):
        preset_name = self._get_selected_preset_name()
        if preset_name not in cfg.presets:
            return
        if cfg.is_default_preset_slot(preset_name):
            InfoBar.warning(title=L('无法重命名'), content=L('智能钓鱼和预设参数这两个默认预设不能重命名'), duration=2500, position=InfoBarPosition.TOP, parent=self.window())
            return
        current_display_name = cfg.get_preset_display_name(preset_name)
        dialog = PresetNameDialog(current_display_name, self.window(), title='重命名预设', content='请输入新的预设名称：', placeholder='例如：夜钓参数')
        if not dialog.exec():
            return
        new_display_name = dialog.get_preset_name()
        if not new_display_name:
            InfoBar.warning(title=L('名称为空'), content=L('请输入预设名称'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
            return
        if new_display_name == current_display_name:
            return
        normalized_display_name = self._make_unique_preset_display_name(new_display_name, exclude_preset_name=preset_name)
        if normalized_display_name != new_display_name:
            InfoBar.warning(title=L('名称重复'), content=L(f'已存在同名预设，建议使用：{normalized_display_name}'), duration=2500, position=InfoBarPosition.TOP, parent=self.window())
            return
        preset = cfg.ensure_preset(preset_name)
        preset['display_name'] = normalized_display_name
        cfg.save()
        self.preset_list_changed_signal.emit()
        self._refresh_preset_selector(preset_name)
        self._load_settings_to_ui(preset_name)
        InfoBar.success(title=L('重命名成功'), content=L(f'预设已重命名为 {normalized_display_name}'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
    def _on_delete_preset(self):
        preset_name = self._get_selected_preset_name()
        preset_names = cfg.get_sorted_preset_names()
        if preset_name not in cfg.presets:
            return
        else:
            if cfg.is_default_preset_slot(preset_name):
                InfoBar.warning(title=L('无法删除'), content=L('智能钓鱼和预设参数这两个默认预设不能删除'), duration=2500, position=InfoBarPosition.TOP, parent=self.window())
                return
            else:
                if len(preset_names) <= cfg.get_default_preset_slot_count():
                    return
                else:
                    display_name = cfg.get_preset_display_name(preset_name)
                    confirm_dialog = MessageBox(L('确认删除'), L(f'确定要删除预设 \'{display_name}\' 吗？'), self.window())
                    confirm_dialog.yesButton.setText(L('删除'))
                    confirm_dialog.cancelButton.setText(L('取消'))
                    if not confirm_dialog.exec():
                        return
                    else:
                        remaining_names = [name for name in preset_names if name != preset_name]
                        fallback_name = remaining_names[0]
                        current_runtime_name = cfg.current_preset_name
                        deleted_current_runtime = preset_name == current_runtime_name
                        cfg.presets.pop(preset_name, None)
                        mapping = self._reindex_presets()
                        selected_name = mapping.get(fallback_name, fallback_name)
                        if deleted_current_runtime:
                            cfg.load_preset(selected_name)
                        else:
                            cfg.current_preset_name = mapping.get(current_runtime_name, cfg.current_preset_name)
                        cfg.save()
                        self.preset_list_changed_signal.emit()
                        self._refresh_preset_selector(selected_name)
                        self._load_settings_to_ui(selected_name)
                        if deleted_current_runtime:
                            self._notify_runtime_preset_changed(selected_name)
                        InfoBar.success(title=L('删除成功'), content=L(f'预设 {display_name} 已删除'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
    def _load_settings_to_ui(self, preset_name_to_load=None):
        # ***<module>.SettingsInterface._load_settings_to_ui: Failure: Different control flow
        self._loading_ui = True
        preset_name = preset_name_to_load if preset_name_to_load else self._get_selected_preset_name()
        if not preset_name or preset_name not in cfg.presets:
            preset_name = cfg.current_preset_name
        self._refresh_preset_selector(preset_name)
        self.castTimeSpinBox.setValue(cfg.get_preset_value_for(preset_name, 'cast_time', 2.0))
        self.reelInTimeSpinBox.setValue(cfg.get_preset_value_for(preset_name, 'reel_in_time', 30.0 if self._is_smart_fishing_preset(preset_name) else 2.0))
        self.releaseTimeSpinBox.setValue(cfg.get_preset_value_for(preset_name, 'release_time', 1.0))
        self.cycleIntervalSpinBox.setValue(cfg.get_preset_value_for(preset_name, 'cycle_interval', 0.5))
        self.maxPullsSpinBox.setValue(cfg.get_preset_value_for(preset_name, 'max_pulls', 20))
        self.smartVelocityThresholdSpinBox.setValue(cfg.get_preset_value_for(preset_name, 'smart_velocity_threshold', 15.0))
        self.hotkeyLineEdit.setText(cfg.get_global_setting('hotkey', 'F2'))
        self.debugHotkeyLineEdit.setText(cfg.get_global_setting('debug_hotkey', 'F10'))
        self.presetHotkeyModifierComboBox.blockSignals(True)
        self.presetHotkeyModifierComboBox.setCurrentText(cfg.get_global_setting('preset_hotkey_modifier', 'Ctrl'))
        self.presetHotkeyModifierComboBox.blockSignals(False)
        self.jiashiCard.setChecked(cfg.get_global_setting('enable_jiashi', True))
        self.antiAfkCard.setChecked(cfg.get_global_setting('enable_anti_afk', False))
        jitter_value = cfg.get_global_setting('jitter_range', 0)
        self.jitterSlider.setValue(jitter_value)
        self.jitterLabel.setText(f'{jitter_value}%')
        self.gamepadSwitch.setChecked(cfg.get_global_setting('enable_gamepad', False))
        self._update_gamepad_binding_visibility()
        toggle_gamepad_mapping = cfg.get_gamepad_mapping('toggle')
        self.hotkeyGamepadLineEdit.set_gamepad_binding(toggle_gamepad_mapping)
        self.hotkeyGamepadModeCombo.setCurrentText(self._gamepad_mode_to_text(toggle_gamepad_mapping.get('mode', 'press')))
        self.hotkeyGamepadHoldSpinBox.setValue(toggle_gamepad_mapping.get('hold_ms', cfg.GAMEPAD_HOLD_MS))
        self._update_gamepad_hold_controls()
        self.debugHotkeyWidget.setVisible(bool(cfg.get_global_setting('enable_debug_hotkey', False)))
        self._update_smart_reel_cards_state()
        self._update_fishing_cards_visibility(preset_name)
        self._loading_ui = False
    def _save_preset_settings(self):
        """仅保存钓鱼预设设置。"""
        preset_name = self._get_selected_preset_name()
        for spinbox in [self.castTimeSpinBox, self.reelInTimeSpinBox, self.releaseTimeSpinBox, self.cycleIntervalSpinBox, self.maxPullsSpinBox, self.smartVelocityThresholdSpinBox]:
            spinbox.interpretText()
        smart_fishing_preset = self._is_smart_fishing_preset(preset_name)
        cfg.set_preset_value_for(preset_name, 'cast_time', self.castTimeSpinBox.value())
        if smart_fishing_preset:
            cfg.ensure_preset(preset_name).pop('reel_in_time', None)
            cfg.set_preset_value_for(preset_name, 'smart_velocity_threshold', self.smartVelocityThresholdSpinBox.value())
        else:
            cfg.set_preset_value_for(preset_name, 'reel_in_time', self.reelInTimeSpinBox.value())
            cfg.ensure_preset(preset_name).pop('smart_velocity_threshold', None)
        cfg.set_preset_value_for(preset_name, 'release_time', self.releaseTimeSpinBox.value())
        cfg.set_preset_value_for(preset_name, 'cycle_interval', self.cycleIntervalSpinBox.value())
        cfg.set_preset_value_for(preset_name, 'max_pulls', self.maxPullsSpinBox.value())
        cfg.save()
        InfoBar.success(title=L('保存成功'), content=L(f'预设 \'{preset_name}\' 已更新。'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
    def _save_global_settings(self):
        if self._loading_ui:
            return
        else:
            new_hotkey = self.hotkeyLineEdit.text()
            if cfg.get_global_setting('hotkey', 'F2') != new_hotkey:
                cfg.set_global_setting('hotkey', new_hotkey)
                self.hotkey_changed_signal.emit(new_hotkey)
            new_debug_hotkey = self.debugHotkeyLineEdit.text()
            if cfg.get_global_setting('debug_hotkey', 'F10') != new_debug_hotkey:
                cfg.set_global_setting('debug_hotkey', new_debug_hotkey)
                self.debug_hotkey_changed_signal.emit(new_debug_hotkey)
            settings_updates = {
                'enable_jiashi': self.jiashiCard.isChecked(),
                'enable_anti_afk': self.antiAfkCard.isChecked(),
                'jitter_range': self.jitterSlider.value(),
                'enable_gamepad': self.gamepadSwitch.isChecked(),
            }
            cfg.update_global_settings(settings_updates)
            self.gamepad_mapping_changed_signal.emit()
            cfg.save()

    def set_debug_hotkey_enabled(self, enabled: bool):
        """顶部「调试」开关：写入配置并控制调试快捷键卡片显隐。"""
        enabled = bool(enabled)
        if cfg.get_global_setting('enable_debug_hotkey', False) != enabled:
            cfg.set_global_setting('enable_debug_hotkey', enabled)
            cfg.save()
        self.debugHotkeyWidget.setVisible(enabled)

    def attach_debug_hotkey_to(self, banner):
        """把调试快捷键控件放进顶部控制条「调试」开关右侧。"""
        banner.set_debug_hotkey_widget(self.debugHotkeyWidget)

    def attach_preset_hotkey_to(self, banner):
        """把预设切换修饰键控件放进顶部预设下拉框右侧。"""
        if hasattr(banner, 'set_preset_hotkey_widget'):
            banner.set_preset_hotkey_widget(self.presetHotkeyWidget)

    def _save_gamepad_mappings(self):
        if self._loading_ui:
            return
        else:
            toggle_binding = self.hotkeyGamepadLineEdit.get_gamepad_binding()
            cfg.set_gamepad_mapping('toggle', toggle_binding.get('button', ''), toggle_binding.get('mode', 'press'), toggle_binding.get('hold_ms', cfg.GAMEPAD_HOLD_MS))
            cfg.save()
            self.gamepad_mapping_changed_signal.emit()
    def set_current_preset(self, preset_name):
        self._load_settings_to_ui(preset_name)
    def _on_reset_fishing_config(self):
        """恢复默认钓鱼参数配置"""
        preset_name = self._get_selected_preset_name()
        default_presets = cfg._get_default_presets()
        template_name = cfg.get_preset_template_name(preset_name)
        display_name = cfg.get_preset_display_name(preset_name)
        if template_name in default_presets:
            default_config = default_presets[template_name]
            self.castTimeSpinBox.setValue(default_config['cast_time'])
            self.reelInTimeSpinBox.setValue(default_config.get('reel_in_time', 0.4))
            self.releaseTimeSpinBox.setValue(default_config['release_time'])
            self.cycleIntervalSpinBox.setValue(default_config['cycle_interval'])
            self.maxPullsSpinBox.setValue(default_config['max_pulls'])
            self.smartVelocityThresholdSpinBox.setValue(default_config.get('smart_velocity_threshold', 15.0))
            self._update_smart_reel_cards_state()
            InfoBar.success(title=L('恢复成功'), content=L(f'已恢复预设 {display_name}（{template_name}）的默认钓鱼参数'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
        else:
            InfoBar.warning(title=L('恢复失败'), content=L(f'预设 {display_name} 无默认配置'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
    def _on_reset_hotkey_config(self):
        """恢复默认热键配置"""
        default_hotkeys = {'hotkey': 'F2', 'debug_hotkey': 'F10'}
        default_gamepad_mappings = cfg.DEFAULT_GAMEPAD_MAPPINGS
        self.hotkeyLineEdit.setText(default_hotkeys['hotkey'])
        self.debugHotkeyLineEdit.setText(default_hotkeys['debug_hotkey'])
        self.hotkeyGamepadLineEdit.set_gamepad_binding(default_gamepad_mappings['toggle'])
        self.hotkeyGamepadModeCombo.setCurrentText(self._gamepad_mode_to_text(default_gamepad_mappings['toggle'].get('mode')))
        self.hotkeyGamepadHoldSpinBox.setValue(default_gamepad_mappings['toggle'].get('hold_ms', cfg.GAMEPAD_HOLD_MS))
        self._update_gamepad_hold_controls()
        self._save_global_settings()
        self._save_gamepad_mappings()
        InfoBar.success(title=L('恢复成功'), content=L('所有热键已恢复为默认值'), duration=2000, position=InfoBarPosition.TOP, parent=self.window())
    def refresh_theme(self):
        """刷新主题相关的样式（隐藏中的分组不做无效刷新，避免主题切换卡顿）"""
        if not (self.fishingGroup.isVisible() or self.globalGroup.isVisible()):
            return
        keybinding_widgets = [self.hotkeyLineEdit, self.hotkeyGamepadLineEdit, self.debugHotkeyLineEdit]
        for widget in keybinding_widgets:
            if hasattr(widget, 'refresh_theme'):
                widget.refresh_theme()
    def refresh_language(self):
        """刷新语言设置，重新加载所有UI文本"""
        self.fishingGroup.titleLabel.setText(L('钓鱼参数配置'))
        self.globalGroup.titleLabel.setText(L('全局配置'))
        self.presetHotkeyLabel.setText(L('切换键'))
        self.presetHotkeyModifierComboBox.setToolTip(L('按住绑定的切换键 + 数字键 1-9，快速切换对应序号的预设'))
        self._refresh_preset_selector()
        self.castTimeCard.setTitle(L('抛竿时间'))
        self.castTimeCard.setContent(L('按下抛竿键的持续时间 (秒)'))
        self.reelInTimeCard.setTitle(L('收线时间'))
        self.reelInTimeCard.setContent(L('按下收线键的持续时间 (秒)'))
        self.releaseTimeCard.setTitle(L('放线时间'))
        self.releaseTimeCard.setContent(L('松开按键的持续时间 (秒)'))
        self.cycleIntervalCard.setTitle(L('循环间隔'))
        self.cycleIntervalCard.setContent(L('两次循环之间的等待时间 (秒)'))
        self.maxPullsCard.setTitle(L('最大拉竿次数'))
        self.maxPullsCard.setContent(L('单次钓鱼过程中的最大拉竿尝试次数'))
        self.smartVelocityThresholdCard.setTitle(L('智能松手阈值'))
        self.smartVelocityThresholdCard.setContent(L('指针角速度超过该阈值时提前放线 (°/s)'))
        self.hotkeyCard.setContent(L('设置启动/暂停脚本的键盘快捷键'))
        self.gamepadHotkeyCard.setContent(L('设置启动/暂停脚本的手柄快捷键'))
        self.gamepadSwitch.setToolTip(L('开启/关闭手柄快捷键'))
        self.debugHotkeyLabel.setText(L('调试快捷键'))
        self.debugHotkeyLineEdit.setToolTip(L('设置用于触发调试功能的全局键盘快捷键。'))
        self.jiashiCard.setTitle(L('自动加时'))
        self.jiashiCard.setContent(L('检测到加时弹窗时自动点击\'是\''))
        self.antiAfkCard.setTitle(L('视觉防挂机'))
        self.antiAfkCard.setContent(L('检测挂机弹窗并自动点击恢复'))
        self.jitterCard.setTitle(L('时间抖动范围'))
        self.jitterCard.setContent(L('操作时间的随机波动百分比'))
        self.resetHotkeyConfigCard.setTitle(L('恢复默认热键'))
        self.resetHotkeyConfigCard.setContent(L('将所有快捷键恢复为默认值'))
        self._load_settings_to_ui()
        self.resetFishingConfigButton2.setText(L('恢复默认'))
        self.savePresetButton.setText(L('保存钓鱼配置'))
        keybinding_widgets = [self.hotkeyLineEdit, self.hotkeyGamepadLineEdit, self.debugHotkeyLineEdit]
        for widget in keybinding_widgets:
            if hasattr(widget, 'refresh_language'):
                widget.refresh_language()
        self._refresh_gamepad_mode_combo(self.hotkeyGamepadModeCombo)
        self.resetHotkeyConfigButton.setText(L('恢复'))
