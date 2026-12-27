"""主页界面 - 精简版（仅保留顶部预设/状态运行时间 + 运行日志）"""
import time
from PySide6.QtCore import Qt, QTimer, Slot, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QScrollArea, QSplitter, QFrame
from src.config import cfg
from src.gui.components.banner_widget import BannerWidget
from src.gui.components.log_widget import LogWidget


class HomeInterface(QWidget):
    """主页界面：预设/运行状态 + 运行日志"""
    preset_changed_signal = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('homeInterface')
        self._worker = None
        self._init_run_time()
        self._init_ui()
        self._connect_signals()
        self._init_timer()
        if cfg.startup_errors:
            for error in cfg.startup_errors:
                self.log_widget.append_log(error)

    def _init_run_time(self):
        self.run_time = 0
        self._elapsed_run_seconds = 0.0
        self._run_started_monotonic = None
        self._last_displayed_run_seconds = -1

    def _init_ui(self):
        self.v_box_layout = QVBoxLayout(self)
        self.v_box_layout.setContentsMargins(22, 16, 22, 16)
        self.v_box_layout.setSpacing(14)
        self.banner_widget = BannerWidget(self)
        self.v_box_layout.addWidget(self.banner_widget)
        self.main_splitter = QSplitter(Qt.Horizontal, self)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.setHandleWidth(8)
        self.main_splitter.setStyleSheet('QSplitter::handle {background-color: transparent;}')
        # 左侧大列：上方钓鱼参数、下方全局配置；右侧整列运行日志
        self.left_column = QWidget(self)
        self.left_column.setObjectName('homeLeftColumn')
        self.left_column.setStyleSheet('QWidget {background-color: transparent;}')
        self.left_column_layout = QVBoxLayout(self.left_column)
        self.left_column_layout.setContentsMargins(0, 0, 0, 0)
        self.left_column_layout.setSpacing(14)
        self.left_column_layout.setAlignment(Qt.AlignTop)
        # 左上：钓鱼参数配置
        self.left_scroll = QScrollArea(self.left_column)
        self.left_scroll.setWidgetResizable(True)
        self.left_scroll.setFrameShape(QFrame.NoFrame)
        self.left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.left_scroll.setStyleSheet('QScrollArea {background-color: transparent; border: none;}')
        self.left_content = QWidget()
        self.left_content.setStyleSheet('QWidget {background-color: transparent;}')
        self.left_layout = QVBoxLayout(self.left_content)
        self.left_layout.setContentsMargins(0, 0, 6, 0)
        self.left_layout.setSpacing(12)
        self.left_layout.setAlignment(Qt.AlignTop)
        self.left_scroll.setWidget(self.left_content)
        self.left_layout.setSpacing(10)
        # 左下：全局配置
        self.mid_scroll = QScrollArea(self.left_column)
        self.mid_scroll.setWidgetResizable(True)
        self.mid_scroll.setFrameShape(QFrame.NoFrame)
        self.mid_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.mid_scroll.setStyleSheet('QScrollArea {background-color: transparent; border: none;}')
        self.mid_content = QWidget()
        self.mid_content.setStyleSheet('QWidget {background-color: transparent;}')
        self.mid_layout = QVBoxLayout(self.mid_content)
        self.mid_layout.setContentsMargins(0, 0, 6, 0)
        self.mid_layout.setSpacing(12)
        self.mid_layout.setAlignment(Qt.AlignTop)
        self.mid_scroll.setWidget(self.mid_content)
        self.left_scroll.setFixedHeight(275)
        self.mid_scroll.setFixedHeight(275)
        self.left_column_layout.addWidget(self.left_scroll, 0, Qt.AlignTop)
        self.left_column_layout.addWidget(self.mid_scroll, 0, Qt.AlignTop)
        # 右侧：运行日志高度跟左侧两块内容对齐，不拉满整列，下面留白
        self.right_column = QWidget(self)
        self.right_column.setObjectName('homeRightColumn')
        self.right_column_layout = QVBoxLayout(self.right_column)
        self.right_column_layout.setContentsMargins(0, 0, 0, 0)
        self.right_column_layout.setSpacing(0)
        self.right_column_layout.setAlignment(Qt.AlignTop)
        self.log_widget = LogWidget(self.right_column)
        self.log_widget.setFixedHeight(564)
        self.right_column_layout.addWidget(self.log_widget, 0, Qt.AlignTop)
        self.right_column_layout.addStretch(1)
        self.main_splitter.addWidget(self.left_column)
        self.main_splitter.addWidget(self.right_column)
        self.main_splitter.setStretchFactor(0, 72)
        self.main_splitter.setStretchFactor(1, 28)
        self._lock_splitter_handles()
        self.v_box_layout.addWidget(self.main_splitter, 1)

    def _lock_splitter_handles(self):
        """禁止拖动左右模块之间的分隔条，列宽仅由窗口大小比例决定。"""
        for index in range(1, self.main_splitter.count()):
            handle = self.main_splitter.handle(index)
            if handle is None:
                continue
            handle.setEnabled(False)
            handle.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            handle.setCursor(Qt.CursorShape.ArrowCursor)

    def _arrange_group_cards_in_grid(self, group, columns: int = 2):
        """把分组内的设置卡片从竖排改成两列横排网格，节省纵向空间。"""
        if group is None or not hasattr(group, 'cardLayout') or group.property('lgCardGridApplied'):
            return
        from qfluentwidgets import SettingCard
        cards = group.findChildren(SettingCard, options=Qt.FindChildOption.FindDirectChildrenOnly)
        if not cards:
            return
        old_layout = group.cardLayout
        group.vBoxLayout.removeItem(old_layout)
        old_layout.setParent(None)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        fish_grid = bool(group.property('lgFishGrid'))
        for index, card in enumerate(cards):
            card.setParent(group)
            if fish_grid and len(cards) == 6 and index == 5:
                # 收线时间与智能松手阈值共用同一个格子：切换预设时只换卡，不挪动其他卡片
                grid.addWidget(card, 0, 1)
                continue
            grid.addWidget(card, index // columns, index % columns)
        for column in range(columns):
            grid.setColumnStretch(column, 1)
        group.cardLayout = grid
        group.vBoxLayout.addLayout(grid, 1)
        group._gridCardsOrder = list(cards)
        group.setProperty('lgCardGridApplied', True)

    def reflow_group_grid(self, group, columns: int = 2):
        """网格位置固定，预设切换只切换卡片显隐，不再重排卡片顺序。"""
        if group is None or not group.property('lgCardGridApplied'):
            return
        grid = group.cardLayout
        grid.invalidate()
        group.updateGeometry()

    def attach_settings_groups(self, left_widgets, middle_widgets, old_layout=None):
        """把保留的设置分组平铺到主页：左上钓鱼参数，左下全局设置，右侧日志。"""
        for layout, content, widgets in ((self.left_layout, self.left_content, left_widgets), (self.mid_layout, self.mid_content, middle_widgets)):
            for widget in widgets:
                if old_layout is not None:
                    old_layout.removeWidget(widget)
                # 恢复默认/保存钓鱼配置并入钓鱼参数网格右下角的空位，不再单独占一行
                if (layout is self.left_layout and len(widgets) > 1 and widget is widgets[1]
                        and widgets[0].property('lgCardGridApplied')):
                    widget.setParent(widgets[0])
                    widgets[0].cardLayout.addWidget(
                        widget, 2, 1,
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    widget.show()
                    continue
                widget.setParent(content)
                if layout is self.left_layout and widget is widgets[0]:
                    widget.setProperty('lgFishGrid', True)
                if hasattr(widget, 'cardLayout') and hasattr(widget, 'titleLabel'):
                    self._arrange_group_cards_in_grid(widget, columns=2)
                layout.addWidget(widget)
                widget.show()
            layout.addStretch(1)
        QTimer.singleShot(0, self._apply_home_splitter_sizes)
        QTimer.singleShot(0, self._sync_left_column_heights)
        QTimer.singleShot(150, self._sync_left_column_heights)

    def _sync_left_column_heights(self):
        """钓鱼参数与全局配置紧凑贴靠，运行日志高度同步收缩到左侧总高度。"""
        try:
            si = getattr(self.window(), 'settings_interface', None)
            if si is None:
                return
            h1 = max(si.fishingGroup.height(), si.fishingGroup.sizeHint().height(), 120) + 2
            h2 = max(si.globalGroup.height(), si.globalGroup.sizeHint().height(), 120) + 2
            self.left_scroll.setFixedHeight(h1)
            self.mid_scroll.setFixedHeight(h2)
            spacing = max(0, self.left_column_layout.spacing())
            self.log_widget.setFixedHeight(h1 + spacing + h2)
        except Exception:
            pass

    def _apply_home_splitter_sizes(self):
        total = self.main_splitter.width()
        if total <= 0:
            QTimer.singleShot(0, self._apply_home_splitter_sizes)
            return
        available = max(600, total - 8)
        left = int(available * 0.72)
        log = max(240, available - left)
        self.main_splitter.setSizes([left, log])

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._apply_home_splitter_sizes)
        QTimer.singleShot(250, self._apply_home_splitter_sizes)
        QTimer.singleShot(100, self._relayout_cards)
        QTimer.singleShot(350, self._relayout_cards)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._apply_home_splitter_sizes)
        if not hasattr(self, '_relayout_timer'):
            self._relayout_timer = QTimer(self)
            self._relayout_timer.setSingleShot(True)
            self._relayout_timer.timeout.connect(self._relayout_cards)
        self._relayout_timer.start(120)

    def _relayout_cards(self):
        try:
            from src.gui.liquid_glass import relayout_setting_cards
            relayout_setting_cards(self)
        except Exception:
            pass
        self._sync_left_column_heights()

    def _connect_signals(self):
        self.banner_widget.preset_changed.connect(self._on_preset_changed)

    def _init_timer(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._sync_run_time)
        self.timer.start(250)

    def attach_worker(self, worker):
        self._worker = worker
        self._sync_run_time()

    @staticmethod
    def _format_run_time(total_seconds: int) -> str:
        safe_seconds = max(0, int(total_seconds))
        hours = safe_seconds // 3600
        minutes = safe_seconds % 3600 // 60
        seconds = safe_seconds % 60
        return f'{hours:02d}:{minutes:02d}:{seconds:02d}'

    def _get_current_run_seconds(self) -> int:
        total_seconds = self._elapsed_run_seconds
        if self._run_started_monotonic is not None:
            total_seconds += max(0.0, time.monotonic() - self._run_started_monotonic)
        return int(total_seconds)

    def _is_worker_actively_running(self) -> bool:
        worker = self._worker
        return bool(worker and worker.running and (not worker.paused))

    def _set_run_timer_active(self, active: bool):
        if active:
            if self._run_started_monotonic is None:
                self._run_started_monotonic = time.monotonic()
        elif self._run_started_monotonic is not None:
            self._elapsed_run_seconds += max(0.0, time.monotonic() - self._run_started_monotonic)
            self._run_started_monotonic = None

    def _sync_run_time(self):
        self._set_run_timer_active(self._is_worker_actively_running())
        self._update_run_time()

    def _on_preset_changed(self, preset_name: str):
        if preset_name in cfg.presets:
            cfg.load_preset(preset_name)
            cfg.save()
            self.preset_changed_signal.emit(preset_name)

    def _update_run_time(self):
        current_seconds = self._get_current_run_seconds()
        if current_seconds == self._last_displayed_run_seconds:
            return
        self._last_displayed_run_seconds = current_seconds
        self.run_time = current_seconds
        self.banner_widget.update_run_time(self._format_run_time(current_seconds))

    @Slot(str)
    def update_log(self, text: str):
        self.log_widget.append_log(text)

    @Slot(str)
    def update_status(self, status: str):
        self.banner_widget.update_status(status)
        self._sync_run_time()

    def refresh_theme(self):
        self.banner_widget.refresh_theme()
        self.log_widget.refresh_theme()

    def refresh_language(self):
        if hasattr(self.banner_widget, 'refresh_language'):
            self.banner_widget.refresh_language()
        if hasattr(self.log_widget, 'refresh_language'):
            self.log_widget.refresh_language()
