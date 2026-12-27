"""液态玻璃视觉皮肤：参考 PeripheralBatteryForTM 的液态玻璃设置界面。

配色、极光背景色团、玻璃卡片、胶囊控件都按参考项目的深/浅色调色板实现，
主题切换时通过 apply_liquid_glass(...) 重新套用一层样式与绘制状态。
"""
from __future__ import annotations

import math
import time
from PySide6.QtCore import Qt, QRectF, QPointF, QPoint, QRect, QTimer, QEvent, QObject, Signal
from PySide6.QtGui import (
    QColor, QPainter, QPainterPath, QLinearGradient, QRadialGradient,
    QPen, QBrush, QFont, QImage, QPixmap, QGuiApplication,
)
from PySide6.QtWidgets import (
    QWidget, QFrame, QLabel, QPushButton, QLineEdit, QAbstractSpinBox, QApplication,
    QVBoxLayout, QHBoxLayout,
)
from qfluentwidgets import (
    isDarkTheme, CardWidget, SettingCard, SettingCardGroup,
    ComboBox, SpinBox, DoubleSpinBox, PushButton, PrimaryPushButton,
    ToolButton, SegmentedWidget, SwitchButton, Slider, CheckBox,
)
from qfluentwidgets.components.widgets.switch_button import Indicator
from qfluentwidgets.components.widgets.spin_box import SpinButton
from qfluentwidgets.components.widgets.combo_box import ComboBoxBase
from qfluentwidgets.components.navigation.pivot import PivotItem


def _winreg_system_prefers_dark():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
            value, _typ = winreg.QueryValueEx(key, 'AppsUseLightTheme')
            return int(value) == 0
    except Exception:
        return False


def system_prefers_dark() -> bool:
    """当前系统是否使用深色模式（优先读 Windows 注册表，与参考项目一致）。"""
    try:
        from PySide6.QtGui import QGuiApplication
        hints = QGuiApplication.styleHints()
        getter = getattr(hints, 'colorScheme', None)
        if getter is not None:
            scheme = getter()
            dark_enum = getattr(getattr(Qt, 'ColorScheme', object), 'Dark', None)
            light_enum = getattr(getattr(Qt, 'ColorScheme', object), 'Light', None)
            if dark_enum is not None and scheme == dark_enum:
                return True
            if light_enum is not None and scheme == light_enum:
                return False
    except Exception:
        pass
    return _winreg_system_prefers_dark()


def resolve_theme_setting(setting: str) -> str:
    """把配置里的主题项解析成实际主题：'System' / 'Light' / 'Dark' -> 'Light' / 'Dark'。"""
    value = str(setting or '').strip()
    if value == 'Dark':
        return 'Dark'
    if value == 'Light':
        return 'Light'
    if value == 'System':
        return 'Dark' if system_prefers_dark() else 'Light'
    return 'Light'


# ---------------------------------------------------------------------------
# 调色板（对齐参考项目 PluginOptions.cpp 的浅色/深色液态玻璃配色）
# ---------------------------------------------------------------------------
def palette():
    dark = isDarkTheme()
    if dark:
        return {
            'dark': True,
            'ink': QColor(255, 255, 255),
            'ink2': QColor(235, 241, 255),
            'muted': QColor(203, 213, 225),
            'faint': QColor(148, 163, 184),
            'accent': QColor(96, 165, 250),
            'accent_dark': QColor(37, 99, 235),
            'field': QColor(22, 24, 28, 150),
            'field_border': QColor(255, 255, 255, 46),
            'card_top': QColor(255, 255, 255, 30),
            'card_bottom': QColor(255, 255, 255, 10),
            'card_border': QColor(255, 255, 255, 64),
            'sub_top': QColor(255, 255, 255, 20),
            'sub_bottom': QColor(255, 255, 255, 7),
            'sub_border': QColor(255, 255, 255, 42),
            'track': QColor(255, 255, 255, 18),
            'track_border': QColor(255, 255, 255, 38),
            'pill': QColor(255, 255, 255, 46),
            'pill_border': QColor(255, 255, 255, 86),
            'input_text': QColor(241, 245, 255),
            'bg_a': QColor(8, 12, 24),
            'bg_b': QColor(24, 16, 46),
            'blobs': [
                (0.10, 0.06, 0.50, 0.42, QColor(30, 92, 255, 172)),
                (0.94, 0.12, 0.44, 0.38, QColor(128, 76, 255, 138)),
                (0.14, 0.96, 0.54, 0.44, QColor(16, 186, 212, 122)),
                (0.90, 0.84, 0.48, 0.42, QColor(236, 72, 142, 96)),
                (0.56, 0.02, 0.34, 0.22, QColor(245, 176, 96, 48)),
                (0.50, 0.52, 0.40, 0.34, QColor(120, 170, 255, 26)),
            ],
        }
    return {
        'dark': False,
        'ink': QColor(15, 23, 42),
        'ink2': QColor(51, 65, 85),
        'muted': QColor(100, 116, 139),
        'faint': QColor(148, 163, 184),
        'accent': QColor(37, 99, 235),
        'accent_dark': QColor(29, 78, 216),
        'field': QColor(246, 246, 248, 185),
        'field_border': QColor(100, 106, 118, 88),
        'card_top': QColor(255, 255, 255, 150),
        'card_bottom': QColor(255, 255, 255, 94),
        'card_border': QColor(255, 255, 255, 235),
        'sub_top': QColor(255, 255, 255, 118),
        'sub_bottom': QColor(255, 255, 255, 72),
        'sub_border': QColor(255, 255, 255, 220),
        'track': QColor(255, 255, 255, 130),
        'track_border': QColor(255, 255, 255, 205),
        'pill': QColor(255, 255, 255, 228),
        'pill_border': QColor(255, 255, 255, 248),
        'input_text': QColor(15, 23, 42),
        'bg_a': QColor(216, 236, 255),
        'bg_b': QColor(241, 229, 255),
        'blobs': [
            (0.10, 0.06, 0.50, 0.42, QColor(68, 148, 255, 180)),
            (0.94, 0.12, 0.44, 0.38, QColor(146, 122, 255, 148)),
            (0.14, 0.96, 0.54, 0.44, QColor(42, 214, 214, 148)),
            (0.90, 0.84, 0.48, 0.42, QColor(255, 126, 172, 112)),
            (0.56, 0.02, 0.34, 0.22, QColor(255, 222, 160, 76)),
            (0.50, 0.52, 0.40, 0.34, QColor(255, 255, 255, 42)),
        ],
    }


def rgba(c: QColor, a: int) -> QColor:
    return QColor(c.red(), c.green(), c.blue(), a)


# ---------------------------------------------------------------------------
# 极光背景
# ---------------------------------------------------------------------------
def paint_aurora(painter: QPainter, rect, pal=None):
    pal = pal or palette()
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)

    w = max(1, rect.width())
    h = max(1, rect.height())
    x0 = rect.x()
    y0 = rect.y()

    base = QLinearGradient(QPointF(x0, y0), QPointF(x0 + w, y0 + h))
    base.setColorAt(0.0, pal['bg_a'])
    base.setColorAt(1.0, pal['bg_b'])
    painter.fillRect(rect, QBrush(base))

    for fx, fy, rx, ry, col in pal['blobs']:
        cx = x0 + w * fx
        cy = y0 + h * fy
        radius_x = max(1.0, w * rx)
        # QRadialGradient 是圆形的，用画笔变换把圆压成椭圆，贴合参考代码的 rx / ry 色团
        painter.save()
        painter.translate(cx, cy)
        painter.scale(1.0, max(0.01, (h * ry) / radius_x))
        grad = QRadialGradient(QPointF(0, 0), radius_x)
        c0 = rgba(col, col.alpha())
        c1 = rgba(col, int(col.alpha() * 0.42))
        c2 = rgba(col, 0)
        grad.setColorAt(0.0, c0)
        grad.setColorAt(0.45, c1)
        grad.setColorAt(1.0, c2)
        painter.setBrush(QBrush(grad))
        painter.drawEllipse(QPointF(0, 0), radius_x, radius_x)
        painter.restore()

    # 顶部很淡的玻璃高光，向内容区渐隐
    top_hl = QLinearGradient(QPointF(x0, y0), QPointF(x0, y0 + 96))
    top_hl.setColorAt(0.0, QColor(255, 255, 255, 44 if pal['dark'] else 128))
    top_hl.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.fillRect(QRectF(x0, y0, w, min(h, 96.0)), QBrush(top_hl))
    painter.restore()


# ---------------------------------------------------------------------------
# 光学背景采样管线（对齐 liquid-glass-uni 的 WebGL 玻璃语义）
#
# 参考库并不是在控件里画一条固定的半透明渐变，而是让玻璃表面实时采样
# 背后的画面，再做模糊、增饱和、染色、高光与内阴影（Hold / GlassLayer）。
# 在 Qt Widgets 里没有可用的 WebGL 合成层，因此这里用“缓存的离屏光学底图”
# 实现同一件事：主题/尺寸变化时把极光背景渲染成低分辨率底图，做高斯感模糊
# 与饱和度增强，所有玻璃卡片和胶囊按窗口坐标裁剪采样这张底图，再叠加各自的
# 染色层与中性描边。静止零重算、滚动时采样位置随控件移动，玻璃会真正“透”
# 出背后的极光，而不是乳白色遮挡。
# ---------------------------------------------------------------------------
_BACKDROP_CACHE: dict = {}
_BACKDROP_BUILD_COUNT = 0
_BACKDROP_LAST_BUILD_MS = 0.0


def invalidate_backdrop_cache(window=None):
    """丢弃缓存的光学底图（主题切换或窗口尺寸变化后调用）。"""
    global _BACKDROP_CACHE
    if window is None:
        _BACKDROP_CACHE = {}
        return
    wid = id(window)
    _BACKDROP_CACHE = {k: v for k, v in _BACKDROP_CACHE.items() if k[0] != wid}


def _boost_saturation(img: QImage, factor: float):
    """在低分辨率底图上提升饱和度（等价于着色器的 saturation 光学参数）。"""
    if abs(factor - 1.0) < 0.01:
        return
    try:
        buf = img.bits()
        n = len(buf)
        for i in range(0, n, 4):
            b = buf[i]
            g = buf[i + 1]
            r = buf[i + 2]
            gray = r * 0.299 + g * 0.587 + b * 0.114
            nr = gray + (r - gray) * factor
            ng = gray + (g - gray) * factor
            nb = gray + (b - gray) * factor
            buf[i] = 255 if nb > 255 else (0 if nb < 0 else int(nb))
            buf[i + 1] = 255 if ng > 255 else (0 if ng < 0 else int(ng))
            buf[i + 2] = 255 if nr > 255 else (0 if nr < 0 else int(nr))
    except Exception:
        pass


def _get_backdrop_pixmap(window, pal):
    """获取（必要时构建）窗口极光背景的模糊+增饱和光学底图（逻辑像素 1x）。"""
    global _BACKDROP_BUILD_COUNT, _BACKDROP_LAST_BUILD_MS
    if window is None:
        return None
    try:
        w = int(window.width())
        h = int(window.height())
    except Exception:
        return None
    if w < 8 or h < 8:
        return None
    key = (id(window), bool(pal.get('dark')), w, h)
    entry = _BACKDROP_CACHE.get(key)
    if entry is not None:
        return entry.get('pixmap')
    t0 = time.perf_counter()
    # 极光本身是柔和渐变，直接在 1/10 逻辑分辨率上绘制再平滑放大即可得到
    # 稳定、无条纹的磨砂底图，同时把耗时控制在几毫秒内。
    sw = max(8, w // 10)
    sh = max(8, h // 10)
    small = QImage(sw, sh, QImage.Format.Format_ARGB32_Premultiplied)
    small.fill(QColor(0, 0, 0, 255))
    p = QPainter(small)
    paint_aurora(p, QRectF(0, 0, sw, sh), pal)
    p.end()
    _boost_saturation(small, 1.34 if pal.get('dark') else 1.30)
    blurred = small.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
    pix = QPixmap.fromImage(blurred)
    # 只保留最近几个底图，避免主题切换时累积内存
    if len(_BACKDROP_CACHE) > 4:
        _BACKDROP_CACHE.clear()
    _BACKDROP_CACHE[key] = {'pixmap': pix, 'w': w, 'h': h}
    _BACKDROP_BUILD_COUNT += 1
    _BACKDROP_LAST_BUILD_MS = (time.perf_counter() - t0) * 1000.0
    return pix


def _draw_backdrop_in_path(painter: QPainter, widget, local_rect: QRectF,
                           path: QPainterPath | None, pal,
                           refract: float = 1.0) -> bool:
    """把控件背后的极光光学底图裁剪到 path 内绘制；失败时返回 False 以便降级。

    refract < 1 时采样中心处更小范围的底图并铺满控件，等效于玻璃薄片对背后
    画面的轻微放大（透镜折射）；由于采样范围收在控件内部，不会越出窗口。
    """
    if widget is None:
        return False
    try:
        window = widget.window()
        if window is None or not window.property('lgGlassApplied'):
            return False
        pix = _get_backdrop_pixmap(window, pal)
        if pix is None or pix.isNull():
            return False
        origin = widget.mapTo(window, QPoint(0, 0))
        refr = max(0.80, min(1.0, float(refract)))
        cx = local_rect.center().x()
        cy = local_rect.center().y()
        src_w = local_rect.width() * refr
        src_h = local_rect.height() * refr
        src = QRectF(origin.x() + cx - src_w / 2.0, origin.y() + cy - src_h / 2.0,
                     src_w, src_h)
        clipped = src.intersected(QRectF(0, 0, pix.width(), pix.height()))
        if clipped.width() <= 0.0 or clipped.height() <= 0.0:
            return False
        sx = local_rect.width() / src_w
        sy = local_rect.height() / src_h
        target = QRectF(local_rect.x() + (clipped.x() - src.x()) * sx,
                        local_rect.y() + (clipped.y() - src.y()) * sy,
                        clipped.width() * sx, clipped.height() * sy)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        if path is not None:
            painter.setClipPath(path, Qt.ClipOperation.IntersectClip)
        else:
            painter.setClipRect(target, Qt.ClipOperation.IntersectClip)
        painter.drawPixmap(target, pix, clipped)
        painter.restore()
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# 玻璃卡片 / 子卡片
# ---------------------------------------------------------------------------
def draw_glass_panel(painter: QPainter, rect: QRectF, radius: float, pal=None,
                     *, main=True, hover=False, widget=None):
    """绘制液态玻璃面板：采样背后极光底图 + 染色膜 + 亮白折射边 + 内阴影 + 顶部高光。"""
    pal = pal or palette()
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    r = max(2.0, min(radius, min(rect.width(), rect.height()) / 2.0))
    path = QPainterPath()
    path.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), r, r)

    # 1) 光学采样：把背后极光的模糊增饱和底图裁进圆角玻璃面里，
    #    主卡 / 子卡使用不同折射率，模拟厚薄不同的玻璃透镜
    sampled = _draw_backdrop_in_path(painter, widget, rect, path, pal,
                                     refract=0.955 if main else 0.972)

    # 2) 染色膜：玻璃材质本身的 tint，不是用来遮住背景的实色
    grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    if main:
        top = pal['card_top']
        bottom = pal['card_bottom']
        border = pal['card_border']
    else:
        top = pal['sub_top']
        bottom = pal['sub_bottom']
        border = pal['sub_border']
    if not sampled:
        # 没有窗口/底图上下文时的保守降级（例如离屏单独绘制）
        top = rgba(top, min(255, top.alpha() + (54 if pal['dark'] else 54)))
        bottom = rgba(bottom, min(255, bottom.alpha() + (34 if pal['dark'] else 42)))
    if hover:
        top = rgba(top, min(255, top.alpha() + 18))
        bottom = rgba(bottom, min(255, bottom.alpha() + 10))

    grad.setColorAt(0.0, top)
    grad.setColorAt(0.55, rgba(top, int(top.alpha() * 0.68)))
    grad.setColorAt(1.0, bottom)
    painter.fillPath(path, QBrush(grad))

    # 底部内阴影：让玻璃有厚度
    painter.save()
    painter.setClipPath(path)
    inner_shadow = QLinearGradient(rect.bottomLeft(), rect.topLeft())
    inner_shadow.setColorAt(0.0, QColor(0, 0, 0, 72 if pal['dark'] else 26))
    inner_shadow.setColorAt(0.14, QColor(0, 0, 0, 0))
    painter.fillRect(rect, QBrush(inner_shadow))

    # 顶部内侧反光
    hl_h = min(rect.height() * 0.42, 42.0)
    hl = QLinearGradient(QPointF(0, rect.top()), QPointF(0, rect.top() + hl_h))
    hl.setColorAt(0.0, QColor(255, 255, 255, 54 if pal['dark'] else 112))
    hl.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.fillRect(QRectF(rect.left(), rect.top(), rect.width(), hl_h), QBrush(hl))
    painter.restore()

    # 折射高光边：亮白描边
    pen = QPen(border, 1.4 if main else 1.0)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(path)

    # 上边缘亮线（透镜感）
    edge = QLinearGradient(rect.topLeft(), rect.topRight())
    edge.setColorAt(0.0, QColor(255, 255, 255, 0))
    edge.setColorAt(0.5, QColor(255, 255, 255, 112 if pal['dark'] else 220))
    edge.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.setPen(QPen(QBrush(edge), 1.0))
    painter.drawLine(QPointF(rect.left() + r, rect.top() + 1.0),
                     QPointF(rect.right() - r, rect.top() + 1.0))
    painter.restore()


# ---------------------------------------------------------------------------
# 液态胶囊控件（下拉框 / 数值框 / 热键输入框）：玻璃填充 + 干净中性细描边
# ---------------------------------------------------------------------------
def draw_liquid_capsule(painter: QPainter, rect: QRectF, pal=None, *,
                        hover: bool = False, pressed: bool = False,
                        focused: bool = False, primary: str = 'glass',
                        widget=None):
    """绘制液态玻璃胶囊：投影 + 背后极光采样 + 玻璃染色 + 内高光 + 干净单色描边。

    primary='glass' 用于下拉/数值/输入框；'field' 更浅更透一些。
    """
    pal = pal or palette()
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    radius = rect.height() / 2.0
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)

    # 柔和投影（接触影 + 离地影）
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(0, 0, 0, 46 if pal['dark'] else 24))
    painter.drawRoundedRect(rect.translated(0.0, 2.4), radius, radius)
    painter.setBrush(QColor(0, 0, 0, 30 if pal['dark'] else 14))
    painter.drawRoundedRect(rect.translated(0.0, 1.0), radius, radius)

    # 光学采样：胶囊也是真实玻璃，透出背后极光的模糊色彩并轻微折射
    sampled = _draw_backdrop_in_path(painter, widget, rect, path, pal, refract=0.975)

    # 玻璃填充：半透明染色膜（采样成功时保持较高透光度，失败时回落到不透明填充）
    grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    if sampled:
        if pal['dark']:
            if pressed:
                cols = (QColor(255, 255, 255, 38), QColor(36, 38, 44, 182), QColor(18, 20, 24, 198))
            elif hover:
                cols = (QColor(255, 255, 255, 60), QColor(48, 50, 58, 188), QColor(24, 26, 32, 202))
            else:
                cols = (QColor(255, 255, 255, 42), QColor(40, 42, 48, 184), QColor(20, 22, 26, 198))
        else:
            if pressed:
                cols = (QColor(255, 255, 255, 226), QColor(248, 248, 251, 206), QColor(240, 241, 245, 192))
            elif hover:
                cols = (QColor(255, 255, 255, 248), QColor(251, 251, 253, 228), QColor(244, 245, 248, 210))
            else:
                cols = (QColor(255, 255, 255, 236), QColor(250, 250, 252, 216), QColor(242, 243, 247, 198))
    else:
        if pal['dark']:
            if pressed:
                cols = (QColor(255, 255, 255, 20), QColor(42, 44, 50, 196), QColor(20, 22, 26, 208))
            elif hover:
                cols = (QColor(255, 255, 255, 58), QColor(58, 60, 68, 200), QColor(26, 28, 34, 204))
            else:
                cols = (QColor(255, 255, 255, 38), QColor(46, 48, 54, 192), QColor(22, 24, 28, 202))
        else:
            if hover:
                cols = (QColor(255, 255, 255, 255), QColor(250, 250, 252, 238), QColor(238, 239, 243, 226))
            else:
                cols = (QColor(255, 255, 255, 246), QColor(248, 248, 250, 222), QColor(236, 237, 241, 212))
    grad.setColorAt(0.0, cols[0])
    grad.setColorAt(0.48, cols[1])
    grad.setColorAt(1.0, cols[2])
    painter.setBrush(QBrush(grad))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPath(path)

    # 内部高光 / 底部内阴影
    painter.save()
    painter.setClipPath(path)
    hl_h = rect.height() * 0.56
    hl = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + hl_h))
    hl.setColorAt(0.0, QColor(255, 255, 255, 96 if pal['dark'] else 180))
    hl.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.fillRect(QRectF(rect.left(), rect.top(), rect.width(), hl_h), QBrush(hl))
    bottom = QLinearGradient(rect.bottomLeft(), rect.topLeft())
    bottom.setColorAt(0.0, QColor(0, 0, 0, 46 if pal['dark'] else 20))
    bottom.setColorAt(0.22, QColor(0, 0, 0, 0))
    painter.fillRect(rect, QBrush(bottom))
    painter.restore()

    # 外缘：干净的单色细描边（不使用彩色折射边）
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(pal['field_border'], 1.2))
    painter.drawPath(path)

    if focused:
        # 聚焦时仅用一圈克制的主题蓝细描边提示，不叠加彩色光晕
        painter.setPen(QPen(QColor(96, 165, 250, 190), 1.6))
        painter.drawPath(path)
    painter.restore()


class _GlassHoverFilter(QObject):
    """让自定义绘制胶囊在悬停 / 聚焦变化时及时重绘。"""

    def eventFilter(self, obj, event):
        et = event.type()
        if et in (
            QEvent.Type.Enter, QEvent.Type.Leave,
            QEvent.Type.FocusIn, QEvent.Type.FocusOut,
        ):
            try:
                obj.update()
            except Exception:
                pass
        elif et == QEvent.Type.Show and isinstance(obj, (SpinBox, DoubleSpinBox)):
            # 手柄长按模式切换会让隐藏的数值框显示出来，需重新为卡片文字留出空间
            try:
                win = obj.window()
                home = getattr(win, 'home_interface', None)
                if home is not None:
                    QTimer.singleShot(0, lambda h=home: relayout_setting_cards(h))
                    QTimer.singleShot(80, lambda h=home: relayout_setting_cards(h))
            except Exception:
                pass
        return False


_REPAINT_FILTER = None


def _ensure_repaint_filter(widget):
    global _REPAINT_FILTER
    if widget.property('_lgRepaintFilter'):
        return
    if _REPAINT_FILTER is None:
        _REPAINT_FILTER = _GlassHoverFilter()
    widget.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
    widget.installEventFilter(_REPAINT_FILTER)
    widget.setProperty('_lgRepaintFilter', True)


# ---------------------------------------------------------------------------
# Monkeypatch：全局替换可见玻璃组件的绘制（只作用于带 lgGlass 标记的控件）
# ---------------------------------------------------------------------------
_ORIG = {}


def _install_qt_patches():
    if getattr(CardWidget, '_lg_patched', False):
        return
    _ORIG['CardWidget'] = CardWidget.paintEvent
    _ORIG['SettingCard'] = SettingCard.paintEvent
    _ORIG['SettingCardGroup'] = SettingCardGroup.paintEvent
    _ORIG['SegmentedWidget'] = SegmentedWidget.paintEvent
    _ORIG['Indicator'] = Indicator.paintEvent
    _ORIG['SpinButton'] = SpinButton.paintEvent
    _ORIG['ComboBox'] = ComboBox.paintEvent
    _ORIG['SpinBox'] = SpinBox.paintEvent
    _ORIG['DoubleSpinBox'] = DoubleSpinBox.paintEvent
    _ORIG['QLineEdit'] = QLineEdit.paintEvent

    def _card_paint(self, e):
        kind = self.property('lgGlass')
        if not kind:
            return _ORIG['CardWidget'](self, e)
        p = QPainter(self)
        draw_glass_panel(p, QRectF(self.rect()), 18.0 if kind == 'main' else 14.0,
                         main=True, hover=False, widget=self)
        p.end()

    def _setting_card_paint(self, e):
        if not self.property('lgGlass'):
            return _ORIG['SettingCard'](self, e)
        p = QPainter(self)
        draw_glass_panel(p, QRectF(self.rect()), 13.0, main=False, widget=self)
        p.end()

    def _group_paint(self, e):
        if not self.property('lgGlass'):
            return _ORIG['SettingCardGroup'](self, e)
        p = QPainter(self)
        draw_glass_panel(p, QRectF(self.rect()), 18.0, main=True, widget=self)
        p.end()

    def _segmented_paint(self, e):
        if not self.property('lgGlass'):
            return _ORIG['SegmentedWidget'](self, e)
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        radius = rect.height() / 2.0

        # 1) 轨道：深色半透明内凹胶囊 + 细亮边
        track_path = QPainterPath()
        track_path.addRoundedRect(rect, radius, radius)
        track = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        if pal['dark']:
            track.setColorAt(0.0, QColor(5, 9, 20, 205))
            track.setColorAt(0.55, QColor(16, 24, 46, 165))
            track.setColorAt(1.0, QColor(255, 255, 255, 10))
        else:
            track.setColorAt(0.0, QColor(108, 130, 174, 72))
            track.setColorAt(0.55, QColor(194, 209, 236, 110))
            track.setColorAt(1.0, QColor(255, 255, 255, 160))
        p.fillPath(track_path, QBrush(track))
        p.setPen(QPen(QColor(255, 255, 255, 42 if pal['dark'] else 200), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(track_path)
        # 轨道顶部内阴影，让轨道看起来有凹槽深度
        p.save()
        p.setClipPath(track_path)
        inner = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + 10))
        inner.setColorAt(0.0, QColor(0, 0, 0, 70 if pal['dark'] else 30))
        inner.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 10), QBrush(inner))
        p.restore()

        item = self.currentItem()
        if item is not None:
            # item.rect() 是相对选项自身的坐标(起点 0)，slideAni.value() 才是当前动画 x，
            # 二者相加得到的才是透镜在控件内的位置；不能再用 item.geometry()，否则会偏移两次。
            try:
                slide_x = float(self.slideAni.value())
            except Exception:
                slide_x = float(item.x())
            target_rect = QRectF(item.rect()).adjusted(3.0, 3.0, -3.0, -3.0)
            target_rect.translate(slide_x, 0.0)
            lens_r = target_rect.height() / 2.0

            # 2) 透镜投影：多层递减的柔影，让滑块浮在轨道上
            p.setPen(Qt.PenStyle.NoPen)
            for dy, grow, alpha in ((2.6, 1.0, 64), (1.5, 0.5, 42), (0.8, 0.0, 32)):
                sr = target_rect.adjusted(-grow, -grow, grow, grow).translated(0, dy)
                p.setBrush(QColor(0, 0, 0, alpha if pal['dark'] else int(alpha * 0.55)))
                p.drawRoundedRect(sr, lens_r + grow, lens_r + grow)

            # 3) 透镜本体：瓷白（浅色）/ 清透烟灰玻璃（深色），竖向渐变 + 边缘折射
            lens_path = QPainterPath()
            lens_path.addRoundedRect(target_rect, lens_r, lens_r)
            lg = QLinearGradient(target_rect.topLeft(), target_rect.bottomLeft())
            if pal['dark']:
                lg.setColorAt(0.0, QColor(255, 255, 255, 116))
                lg.setColorAt(0.42, QColor(214, 232, 255, 88))
                lg.setColorAt(0.68, QColor(255, 255, 255, 72))
                lg.setColorAt(1.0, QColor(255, 255, 255, 58))
            else:
                lg.setColorAt(0.0, QColor(255, 255, 255, 255))
                lg.setColorAt(0.50, QColor(250, 252, 255, 246))
                lg.setColorAt(1.0, QColor(222, 234, 255, 228))
            p.fillPath(lens_path, QBrush(lg))

            # 4) 透镜内部：顶部亮白高光 + 底部内阴影 + 斜向折射光斑
            p.save()
            p.setClipPath(lens_path)
            hl_h = target_rect.height() * 0.50
            hl = QLinearGradient(QPointF(target_rect.left(), target_rect.top()),
                                 QPointF(target_rect.left(), target_rect.top() + hl_h))
            hl.setColorAt(0.0, QColor(255, 255, 255, 140 if pal['dark'] else 250))
            hl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(QRectF(target_rect.left(), target_rect.top(), target_rect.width(), hl_h), QBrush(hl))
            bottom_shadow = QLinearGradient(target_rect.bottomLeft(), target_rect.topLeft())
            bottom_shadow.setColorAt(0.0, QColor(0, 0, 0, 34 if pal['dark'] else 26))
            bottom_shadow.setColorAt(0.24, QColor(0, 0, 0, 0))
            p.fillRect(target_rect, QBrush(bottom_shadow))
            # 左侧斜向高光条
            streak = QLinearGradient(target_rect.topLeft(), target_rect.bottomRight())
            streak.setColorAt(0.0, QColor(255, 255, 255, 110 if pal['dark'] else 200))
            streak.setColorAt(0.26, QColor(255, 255, 255, 0))
            p.fillRect(target_rect, QBrush(streak))
            p.restore()

            # 5) 亮白折射边 + 上缘亮线
            edge_color = QColor(255, 255, 255, 225) if pal['dark'] else QColor(147, 197, 253, 230)
            edge_pen = QPen(edge_color, 1.5)
            p.setPen(edge_pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(lens_path)
            edge_top = QLinearGradient(target_rect.topLeft(), target_rect.topRight())
            edge_top.setColorAt(0.0, QColor(255, 255, 255, 0))
            edge_top.setColorAt(0.5, QColor(255, 255, 255, 235))
            edge_top.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setPen(QPen(QBrush(edge_top), 1.3))
            p.drawLine(QPointF(target_rect.left() + lens_r, target_rect.top() + 1.5),
                       QPointF(target_rect.right() - lens_r, target_rect.top() + 1.5))
        p.end()

    def _indicator_paint(self, e):
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        r = rect.height() / 2.0
        checked = self.isChecked()

        # 轨道投影
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 46 if pal['dark'] else 28))
        p.drawRoundedRect(rect.translated(0, 1.0), r, r)

        if checked:
            # 开：干净的蓝色胶囊（无外发光、无彩色残留）
            g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            g.setColorAt(0.0, QColor(96, 165, 250))
            g.setColorAt(0.5, QColor(59, 130, 246))
            g.setColorAt(1.0, QColor(37, 99, 235))
            p.setPen(QPen(QColor(255, 255, 255, 110 if pal['dark'] else 190), 1.0))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(rect, r, r)
            p.save()
            clip = QPainterPath()
            clip.addRoundedRect(rect, r, r)
            p.setClipPath(clip)
            hl = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + rect.height() * 0.52))
            hl.setColorAt(0.0, QColor(255, 255, 255, 56))
            hl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(rect, QBrush(hl))
            p.restore()
        else:
            # 关：中性灰玻璃槽 + 顶部内阴影 + 细亮边
            fill = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            if pal['dark']:
                fill.setColorAt(0.0, QColor(16, 16, 20, 170))
                fill.setColorAt(0.55, QColor(40, 41, 46, 138))
                fill.setColorAt(1.0, QColor(255, 255, 255, 22))
            else:
                fill.setColorAt(0.0, QColor(118, 120, 128, 48))
                fill.setColorAt(0.55, QColor(226, 227, 232, 168))
                fill.setColorAt(1.0, QColor(255, 255, 255, 210))
            p.setPen(QPen(QColor(255, 255, 255, 64) if pal['dark'] else QColor(120, 124, 134, 70), 1.0))
            p.setBrush(QBrush(fill))
            p.drawRoundedRect(rect, r, r)

        # 白色圆形滑块：投影 + 玻璃高光
        knob = QRectF(0, 0, 16, 16)
        center_x = max(rect.left() + 9.0, min(rect.right() - 9.0, float(self.sliderX) + 8.0))
        knob.moveCenter(QPointF(center_x, rect.center().y() + 0.2))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 70 if pal['dark'] else 42))
        p.drawEllipse(knob.translated(0.4, 1.4))
        kg = QLinearGradient(knob.topLeft(), knob.bottomLeft())
        kg.setColorAt(0.0, QColor(255, 255, 255))
        kg.setColorAt(0.55, QColor(244, 248, 255))
        kg.setColorAt(1.0, QColor(214, 224, 240))
        p.setPen(QPen(QColor(255, 255, 255, 220), 0.8))
        p.setBrush(QBrush(kg))
        p.drawEllipse(knob)
        p.setBrush(QColor(255, 255, 255, 180))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(knob.left() + 3.2, knob.top() + 2.4, 4.2, 3.0))
        p.end()

    def _spin_button_paint(self, e):
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        r = rect.height() / 2.0
        hovered = self.isEnabled() and self.underMouse()
        pressed = getattr(self, 'isPressed', False)
        # 小圆形玻璃按钮
        if pressed:
            bg0, bg1 = (QColor(255, 255, 255, 24), QColor(255, 255, 255, 10)) if pal['dark'] else (QColor(198, 200, 206, 190), QColor(214, 216, 222, 170))
        elif hovered:
            bg0, bg1 = (QColor(255, 255, 255, 68), QColor(255, 255, 255, 26)) if pal['dark'] else (QColor(255, 255, 255, 250), QColor(240, 241, 245, 212))
        else:
            bg0, bg1 = (QColor(255, 255, 255, 38), QColor(255, 255, 255, 14)) if pal['dark'] else (QColor(255, 255, 255, 205), QColor(240, 241, 245, 168))
        g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        g.setColorAt(0.0, bg0)
        g.setColorAt(1.0, bg1)
        p.setPen(QPen(QColor(255, 255, 255, 95 if pal['dark'] else 245), 1.0))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(rect, r, r)
        # 图标：增加用 +，减少用 −，线条居中干净
        c = rect.center()
        half = max(3.0, rect.width() * 0.20)
        pen = QPen(pal['ink'] if pal['dark'] else QColor(30, 41, 59), 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawLine(QPointF(c.x() - half, c.y()), QPointF(c.x() + half, c.y()))
        is_up = str(getattr(getattr(self, '_icon', None), 'value', '')).lower() == 'up'
        if is_up:
            p.drawLine(QPointF(c.x(), c.y() - half), QPointF(c.x(), c.y() + half))
        p.end()

    def _combo_paint(self, e):
        if not self.property('lgGlassCombo'):
            return _ORIG['ComboBox'](self, e)
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        hovered = bool(getattr(self, 'isHover', False)) or self.underMouse()
        pressed = bool(getattr(self, 'isPressed', False)) or bool(self.property('lgComboOpen'))
        draw_liquid_capsule(p, rect, pal, hover=hovered, pressed=pressed,
                            focused=self.hasFocus(), widget=self)

        # 文本：左侧留 15px，右侧给箭头留 30px
        font = QFont(self.font())
        font.setPixelSize(13)
        font.setWeight(QFont.Weight.Medium)
        p.setFont(font)
        p.setPen(pal['ink'])
        text = self.text() or ''
        text_rect = QRectF(rect.left() + 15.0, rect.top(),
                           max(10.0, rect.width() - 46.0), rect.height())
        fm = p.fontMetrics()
        elided = fm.elidedText(text, Qt.TextElideMode.ElideRight, int(text_rect.width()))
        p.drawText(text_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), elided)

        # 下拉箭头：干净的圆头折线
        try:
            ay = rect.center().y() + float(self.arrowAni.y) * 0.5
        except Exception:
            ay = rect.center().y()
        ax = rect.right() - 16.0
        pen = QPen(pal['ink'], 1.9)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.drawLine(QPointF(ax - 4.2, ay - 2.1), QPointF(ax, ay + 2.2))
        p.drawLine(QPointF(ax, ay + 2.2), QPointF(ax + 4.2, ay - 2.1))
        p.end()

    def _spin_paint(self, e):
        if not self.property('lgGlassSpin'):
            return _ORIG['SpinBox'](self, e)
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        draw_liquid_capsule(p, rect, pal, hover=self.underMouse(),
                            pressed=False, focused=self.hasFocus(), widget=self)
        p.end()
        # 原绘制负责文字/光标；样式表已把背景与边框设为透明。
        # 直接走 Qt 基类绘制，跳过 qfluentwidgets 在聚焦时画的主题色下划线
        # （默认主题色 #009faa 偏绿，会露在胶囊下方）。
        return QAbstractSpinBox.paintEvent(self, e)

    def _dspin_paint(self, e):
        if not self.property('lgGlassSpin'):
            return _ORIG['DoubleSpinBox'](self, e)
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        draw_liquid_capsule(p, rect, pal, hover=self.underMouse(),
                            pressed=False, focused=self.hasFocus(), widget=self)
        p.end()
        return QAbstractSpinBox.paintEvent(self, e)

    def _line_edit_paint(self, e):
        if not self.property('lgGlassEdit'):
            return _ORIG['QLineEdit'](self, e)
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        capturing = bool(self.property('isCapturing'))
        draw_liquid_capsule(p, rect, pal, hover=self.underMouse(),
                            pressed=capturing, focused=self.hasFocus() or capturing,
                            widget=self)
        p.end()
        return _ORIG['QLineEdit'](self, e)

    CardWidget.paintEvent = _card_paint
    SettingCard.paintEvent = _setting_card_paint
    SettingCardGroup.paintEvent = _group_paint
    SegmentedWidget.paintEvent = _segmented_paint
    Indicator.paintEvent = _indicator_paint
    SpinButton.paintEvent = _spin_button_paint
    ComboBox.paintEvent = _combo_paint
    ComboBoxBase._showComboMenu = _show_liquid_combo_menu
    SpinBox.paintEvent = _spin_paint
    DoubleSpinBox.paintEvent = _dspin_paint
    QLineEdit.paintEvent = _line_edit_paint
    CardWidget._lg_patched = True


# ---------------------------------------------------------------------------
# 控件样式表
# ---------------------------------------------------------------------------
def _css_color(c: QColor) -> str:
    return f'rgba({c.red()}, {c.green()}, {c.blue()}, {c.alpha()})'


def combo_qss(pal):
    """下拉框本体由 _combo_paint 自绘液态胶囊，这里只负责把原生背景/边框清掉。"""
    return f"""
    ComboBox {{
        background: transparent;
        border: none;
        padding: 0;
        color: {pal['ink'].name()};
        font-size: 13px;
    }}
    ComboBox::drop-down {{
        border: none;
        background: transparent;
        width: 0px;
    }}
    """


def spin_qss(pal):
    """数值框本体由 draw_liquid_capsule 自绘，原绘制只负责数字和光标。"""
    ink = pal['ink'].name()
    accent = pal['accent'].name()
    return f"""
    QSpinBox, QDoubleSpinBox {{
        background: transparent;
        border: none;
        padding: 0 6px;
        min-height: 30px;
        color: {ink};
        selection-background-color: {accent};
        selection-color: #ffffff;
        font-size: 13px;
    }}
    QSpinBox::up-button, QDoubleSpinBox::up-button,
    QSpinBox::down-button, QDoubleSpinBox::down-button {{
        width: 0px;
        height: 0px;
        border: none;
        background: transparent;
    }}
    """


def line_edit_qss(pal, capturing=False):
    """输入框本体由 _line_edit_paint 自绘，原绘制只负责文字、占位符和光标。"""
    ink = pal['ink'].name()
    accent = pal['accent'].name()
    return f"""
    QLineEdit {{
        min-height: 30px;
        padding: 0 7px;
        background: transparent;
        border: none;
        color: {ink};
        selection-background-color: {accent};
        selection-color: #ffffff;
        font-size: 12px;
    }}
    """


def button_qss(pal, primary=False):
    if primary:
        return """
        PushButton, PrimaryPushButton {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #86C7FF, stop:0.18 #5AA7FF, stop:0.55 #2F7BF2, stop:1 #1D5FD8);
            border: 1px solid rgba(255, 255, 255, 190);
            border-radius: 18px;
            color: #FFFFFF;
            font-size: 13px;
            font-weight: 600;
            padding: 6px 18px;
            min-height: 28px;
        }
        PushButton:hover, PrimaryPushButton:hover {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #A3D4FF, stop:0.2 #74B7FF, stop:0.55 #4A90FA, stop:1 #2B6EE8);
            border: 1px solid rgba(255, 255, 255, 235);
        }
        PushButton:pressed, PrimaryPushButton:pressed {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #3B82F6, stop:1 #1D4ED8);
            border: 1px solid rgba(255, 255, 255, 130);
        }
        """
    if pal['dark']:
        base = 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255,255,255,46), stop:0.5 rgba(36,52,84,135), stop:1 rgba(16,24,44,150))'
        hover = 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255,255,255,74), stop:0.5 rgba(48,68,108,155), stop:1 rgba(20,30,54,165))'
        pressed = 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255,255,255,16), stop:1 rgba(16,24,44,150))'
        border, hover_border = 'rgba(255, 255, 255, 78)', 'rgba(255, 255, 255, 150)'
    else:
        base = 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255,255,255,242), stop:0.5 rgba(242,248,255,204), stop:1 rgba(222,234,252,186))'
        hover = 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:0.5 rgba(247,251,255,230), stop:1 rgba(228,240,255,210))'
        pressed = 'rgba(230, 238, 252, 180)'
        border, hover_border = 'rgba(255, 255, 255, 248)', 'rgba(59, 130, 246, 175)'
    ink = pal['ink'].name()
    return f"""
    PushButton {{
        background: {base};
        border: 1px solid {border};
        border-radius: 18px;
        color: {ink};
        font-size: 13px;
        font-weight: 500;
        padding: 6px 16px;
        min-height: 28px;
    }}
    PushButton:hover {{
        background: {hover};
        border: 1px solid {hover_border};
    }}
    PushButton:pressed {{
        background: {pressed};
    }}
    """


def tool_button_qss(pal):
    hover = 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255,255,255,62), stop:1 rgba(255,255,255,20))' if pal['dark'] else 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 rgba(232,241,255,205))'
    return f"""
    ToolButton {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 15px;
        padding: 4px;
    }}
    ToolButton:hover {{
        background: {hover};
        border: 1px solid {_css_color(pal['pill_border'])};
    }}
    ToolButton:pressed {{
        background-color: rgba(255, 255, 255, 18);
    }}
    """


def pivot_item_qss(pal, selected=False):
    if selected:
        color = '#ffffff' if pal['dark'] else pal['ink'].name()
        weight = '600'
    else:
        color = pal['ink2'].name() if pal['dark'] else pal['muted'].name()
        weight = '500'
    # 注意：SegmentedWidget 的选项实际类是 SegmentedItem(PivotItem -> QPushButton)，
    # 用 QPushButton 作为选择器才能覆盖 qfluentwidgets 原有的选中底色，让父级绘制液态透镜。
    return f"""
    QPushButton {{
        background-color: transparent;
        border: none;
        border-radius: 17px;
        color: {color};
        font-size: 13px;
        font-weight: {weight};
        padding: 0 14px;
        min-height: 0px;
        outline: none;
    }}
    QPushButton:hover {{
        background-color: transparent;
        outline: none;
    }}
    QPushButton:pressed {{
        background-color: transparent;
    }}
    """


def _mark(widget, kind='1'):
    try:
        widget.setProperty('lgGlass', kind)
    except Exception:
        pass


def _restyle(widget):
    try:
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()
    except Exception:
        pass


def style_button(btn, pal):
    if isinstance(btn, PrimaryPushButton):
        btn.setStyleSheet(button_qss(pal, primary=True))
    else:
        btn.setStyleSheet(button_qss(pal, primary=False))


def relayout_setting_cards(home):
    """让设置卡片的标题/描述按实际可用宽度换行，并撑开卡片高度，避免文字被遮挡、控件被挤压。"""
    if home is None:
        return
    groups = []
    try:
        si = getattr(home.window(), 'settings_interface', None)
        if si is not None:
            groups = [si.fishingGroup, si.globalGroup]
    except Exception:
        groups = []

    for group in groups:
        try:
            cards = group.findChildren(SettingCard, options=Qt.FindChildOption.FindDirectChildrenOnly)
        except Exception:
            cards = []
        visible_heights = []
        for card in cards:
            if not card.property('lgGlass'):
                continue
            try:
                card.setMinimumWidth(0)
                card.setMaximumWidth(16777215)
                card_w_override = None
                if group.property('lgCardGridApplied'):
                    viewport = home.left_scroll.viewport() if group is getattr(si, 'fishingGroup', None) else home.mid_scroll.viewport()
                    card_w_override = max(200, (viewport.width() - 32 - 10) // 2)
                    card.setFixedWidth(card_w_override)
                title = card.titleLabel.text() or ''
                content = card.contentLabel.text() or ''
                card.hBoxLayout.setContentsMargins(16, 0, 16, 0)
                card.hBoxLayout.setSpacing(0)

                # 1) 先给卡片右侧控件定死合理宽度，保证它们不会被文字挤到消失
                for child in card.children():
                    if not isinstance(child, QWidget):
                        continue
                    if child in (card.iconLabel, card.titleLabel, card.contentLabel):
                        continue
                    if child.isHidden():
                        continue
                    if isinstance(child, (SpinBox, DoubleSpinBox)):
                        child.setFixedWidth(112)
                        child.setFixedHeight(32)
                        child.setAlignment(Qt.AlignmentFlag.AlignCenter)
                        if hasattr(child, 'upButton') and hasattr(child, 'downButton'):
                            child.upButton.setFixedSize(22, 22)
                            child.downButton.setFixedSize(22, 22)
                            child.hBoxLayout.setContentsMargins(5, 5, 5, 5)
                            child.hBoxLayout.setSpacing(0)
                    elif isinstance(child, ComboBox):
                        # 预设下拉保持紧凑，其余下拉（如修饰键）保留既定宽度但不得被压缩
                        target_w = 122 if child is getattr(si, 'presetComboBox', None) else max(child.width(), child.sizeHint().width())
                        child.setFixedWidth(target_w)
                    elif isinstance(child, ToolButton) and not isinstance(child, SpinButton):
                        if child in (getattr(si, 'addPresetButton', None), getattr(si, 'deletePresetButton', None)):
                            child.setFixedSize(26, 26)
                        else:
                            child.setMinimumWidth(child.sizeHint().width())
                    elif child.__class__.__name__ == 'KeyBindingWidget':
                        child.setFixedWidth(78)
                    else:
                        # 按钮/开关/滑块等：至少保证 sizeHint 宽度
                        desired = max(child.minimumWidth(), child.sizeHint().width())
                        if child.maximumWidth() < desired:
                            child.setMaximumWidth(desired)
                        if child.minimumWidth() < desired and not isinstance(child, Slider):
                            child.setMinimumWidth(desired)

                # 2) 临时把文字宽度压到 0，让布局把右侧控件排到最终位置，再反推文字可用宽度
                for lbl in (card.titleLabel, card.contentLabel):
                    lbl.setMinimumWidth(0)
                    lbl.setMaximumWidth(0)
                card.hBoxLayout.invalidate()
                card.hBoxLayout.activate()
                card_w = card_w_override if card_w_override is not None else card.width()
                if card_w <= 10:
                    for lbl in (card.titleLabel, card.contentLabel):
                        lbl.setMaximumWidth(16777215)
                    continue
                right_x = card_w - 16
                for child in card.children():
                    if not isinstance(child, QWidget):
                        continue
                    if child in (card.iconLabel, card.titleLabel, card.contentLabel):
                        continue
                    if child.isHidden():
                        continue
                    if child.x() > 0:
                        right_x = min(right_x, child.x())
                text_x = card.titleLabel.x() if card.titleLabel.x() > 0 else 48
                avail = max(84, right_x - text_x - 10)

                card.titleLabel.setWordWrap(True)
                card.contentLabel.setWordWrap(bool(content))
                fm_t = card.titleLabel.fontMetrics()
                fm_c = card.contentLabel.fontMetrics()
                if title:
                    th = fm_t.boundingRect(QRect(0, 0, avail, 600), Qt.TextFlag.TextWordWrap, title).height()
                    th = max(fm_t.height(), th)
                else:
                    th = 0
                if content:
                    ch = fm_c.boundingRect(QRect(0, 0, avail, 600), Qt.TextFlag.TextWordWrap, content).height()
                    ch = max(fm_c.height(), ch)
                else:
                    ch = 0
                for lbl in (card.titleLabel, card.contentLabel):
                    lbl.setMinimumWidth(0)
                    lbl.setMaximumWidth(16777215)
                    lbl.setMinimumHeight(0)
                    lbl.setMaximumHeight(16777215)
                card.titleLabel.setFixedWidth(avail)
                card.titleLabel.setFixedHeight(th)
                if content:
                    card.contentLabel.show()
                    card.contentLabel.setFixedWidth(avail)
                    card.contentLabel.setFixedHeight(ch)
                else:
                    card.contentLabel.hide()
                total = 14 + th + ((3 + ch) if content else 0) + 14
                card.setFixedHeight(max(50, total))
                if not card.isHidden():
                    visible_heights.append(max(50, total))
                card.hBoxLayout.invalidate()
                card.hBoxLayout.activate()
                card.updateGeometry()
                card.update()
            except Exception:
                try:
                    for lbl in (card.titleLabel, card.contentLabel):
                        lbl.setMaximumWidth(16777215)
                except Exception:
                    pass
                continue
        if group.property('lgCardGridApplied') and visible_heights:
            uniform_h = max(visible_heights)
            for card in cards:
                if not card.isHidden():
                    card.setFixedHeight(uniform_h)
        try:
            group.cardLayout.invalidate()
            group.vBoxLayout.invalidate()
            if group.property('lgCardGridApplied'):
                group.vBoxLayout.activate()
                group.setFixedHeight(max(group.vBoxLayout.sizeHint().height() + 2, 120))
            else:
                group.adjustSize()
            group.updateGeometry()
            group.update()
        except Exception:
            pass
    try:
        sync_heights = getattr(home, '_sync_left_column_heights', None)
        if callable(sync_heights):
            sync_heights()
    except Exception:
        pass


class _LiquidComboPopup(QWidget):
    """液态玻璃下拉浮层：从胶囊按钮底部鼓出、拉伸液颈再断开，带自绘玻璃选项列表。"""

    closedSignal = Signal()

    def __init__(self, combo, items, current_index):
        flags = Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint
        super().__init__(combo, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._combo = combo
        self._items = list(items)
        self._current = int(current_index)
        self._hover = max(0, min(len(self._items) - 1, int(current_index)))
        self._pad = 6
        self._row_h = 34
        self._radius = 18.0
        self._gap = 7.0
        self._opening = 0.32
        self._closing_d = 0.16
        self._mode = 'open'
        self._t0 = time.monotonic()
        self._t_lin = 0.0
        self._closing = False
        self._fatal = False
        self._closed_emitted = False
        self._draw_rect = QRectF()
        self._timer = QTimer(self)
        self._timer.setInterval(15)
        self._timer.timeout.connect(self._on_tick)

        ag = combo.mapToGlobal(QPoint(0, 0))
        ax, ay, aw, ah = float(ag.x()), float(ag.y()), float(combo.width()), float(combo.height())
        self._a_top, self._a_bottom = ay, ay + ah
        self._a_left, self._a_right = ax, ax + aw
        self._w = float(max(combo.width(), 96))
        self._h = float(self._pad * 2 + len(self._items) * self._row_h)
        screen = QGuiApplication.screenAt(QPoint(int(ax + aw / 2), int(ay + ah / 2))) or QGuiApplication.primaryScreen()
        geo = screen.availableGeometry() if screen is not None else QRect(0, 0, 1920, 1080)
        self._below = True
        px = ax
        py = self._a_bottom + self._gap
        if py + self._h > geo.bottom() - 6 and self._a_top - self._gap - self._h > geo.top() + 6:
            self._below = False
            py = self._a_top - self._gap - self._h
        px = max(float(geo.left() + 6), min(px, float(geo.right() - self._w - 6)))
        self._p_left, self._p_top = px, py
        self._p_right, self._p_bottom = px + self._w, py + self._h
        margin = 16.0
        win_left = min(self._a_left, px) - margin
        win_right = max(self._a_right, px + self._w) + margin
        if self._below:
            win_top = self._a_bottom - 12.0
            win_bottom = self._p_bottom + margin + 4.0
        else:
            win_top = self._p_top - margin - 4.0
            win_bottom = self._a_top + 12.0
        self.setGeometry(int(math.floor(win_left)), int(math.floor(win_top)),
                         int(math.ceil(win_right - win_left)), int(math.ceil(win_bottom - win_top)))
        self._ox, self._oy = float(self.geometry().x()), float(self.geometry().y())
        self._anchor_local = QRectF(self._a_left - self._ox, self._a_top - self._oy, aw, ah)
        self._final_rect = QRectF(self._p_left - self._ox, self._p_top - self._oy, self._w, self._h)

    # ---- 动画 ----
    def start(self):
        self.show()
        self.raise_()
        self.setFocus()
        self._mode = 'open'
        self._t0 = time.monotonic()
        self._timer.start()
        self.update()

    def _on_tick(self):
        elapsed = time.monotonic() - self._t0
        if self._mode == 'open':
            self._t_lin = min(1.0, elapsed / self._opening)
            if self._t_lin >= 1.0:
                self._timer.stop()
            self.update()
        else:
            self._t_lin = min(1.0, elapsed / self._closing_d)
            if self._t_lin >= 1.0:
                self._timer.stop()
                self._fatal = True
                QWidget.close(self)
            else:
                self.update()

    def close(self):
        if self._fatal or self._closed_emitted:
            return
        if not self._closing:
            self._closing = True
            self._mode = 'close'
            # 从当前展开进度往回收，避免半途关闭跳变
            self._t0 = time.monotonic()
            self._timer.start()
            self.update()

    def _emit_closed(self):
        if self._closed_emitted:
            return
        self._closed_emitted = True
        self.closedSignal.emit()

    def closeEvent(self, event):
        self._timer.stop()
        self._emit_closed()
        super().closeEvent(event)

    def hideEvent(self, event):
        self._emit_closed()
        super().hideEvent(event)

    # ---- 几何/交互 ----
    def _frame(self):
        if self._mode == 'open':
            t = self._t_lin
            c1 = 1.70158
            c3 = c1 + 1.0
            p = 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2
            content_a = max(0.0, min(1.0, (t - 0.24) / 0.34))
        else:
            t = self._t_lin
            p = 1.0 - (t * t * (3.0 - 2.0 * t))
            content_a = max(0.0, 1.0 - t / 0.55)
        a = self._anchor_local
        if self._below:
            start = QRectF(a.center().x() - a.width() * 0.44, a.bottom() - 5.0, a.width() * 0.88, 16.0)
        else:
            start = QRectF(a.center().x() - a.width() * 0.44, a.top() - 11.0, a.width() * 0.88, 16.0)
        fin = self._final_rect
        r = QRectF(start.x() + (fin.x() - start.x()) * p,
                   start.y() + (fin.y() - start.y()) * p,
                   start.width() + (fin.width() - start.width()) * p,
                   start.height() + (fin.height() - start.height()) * p)
        return r, p, content_a

    def _index_at(self, pos):
        r = self._draw_rect if not self._draw_rect.isNull() else self._final_rect
        if not r.contains(QPointF(pos)):
            return -1
        y = float(pos.y()) - (r.top() + self._pad)
        if y < 0:
            return -1
        idx = int(y // self._row_h)
        return idx if 0 <= idx < len(self._items) else -1

    def mouseMoveEvent(self, event):
        idx = self._index_at(event.position())
        if idx >= 0 and idx != self._hover:
            self._hover = idx
            self.update()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            idx = self._index_at(event.position())
            if idx >= 0:
                self._choose(idx)
                event.accept()
                return
            if not self._draw_rect.contains(event.position()):
                self.close()
                event.accept()
                return
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            if not self._items:
                return
            step = 1 if key == Qt.Key.Key_Down else -1
            n = len(self._items)
            idx = self._hover
            for _ in range(n):
                idx = (idx + step) % n
                if self._items[idx].isEnabled:
                    self._hover = idx
                    break
            self.update()
            event.accept()
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._choose(self._hover if 0 <= self._hover < len(self._items) else max(0, self._current))
            event.accept()
            return
        if key == Qt.Key.Key_Tab:
            self.close()
            return
        super().keyPressEvent(event)

    def _choose(self, idx):
        if not (0 <= idx < len(self._items)):
            return
        if not self._items[idx].isEnabled:
            return
        try:
            self._combo._onItemClicked(idx)
        except Exception:
            pass
        self.close()

    # ---- 绘制 ----
    def paintEvent(self, event):
        pal = palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect, prog, content_a = self._frame()
        self._draw_rect = QRectF(rect)
        if rect.width() < 6 or rect.height() < 6:
            p.end()
            return
        radius = min(self._radius, rect.height() / 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        # 1) 悬浮阴影（多层柔和扩散，避免原生窗口硬阴影）
        p.setPen(Qt.PenStyle.NoPen)
        shadow_a = 36 if pal['dark'] else 22
        for i in range(5, 0, -1):
            grow = i * 1.8
            col = QColor(15, 23, 42, max(3, shadow_a - i * 4))
            p.setBrush(QBrush(col))
            sr = rect.adjusted(-grow * 0.45, -grow * 0.25 + 2.5, grow * 0.45, grow * 0.55 + 4.5)
            p.drawRoundedRect(sr, radius + grow * 0.45, radius + grow * 0.45)

        # 2) 液态颈部：展开前段从按钮底部拉出一条变细的玻璃颈，随后断开
        if self._mode == 'open' and self._t_lin < 0.84:
            fade = max(0.0, 1.0 - self._t_lin / 0.84)
            a = self._anchor_local
            if self._below:
                y0 = a.bottom()
                y1 = rect.top() + 10.0
                edge_dir = 1.0
            else:
                y0 = a.top()
                y1 = rect.bottom() - 10.0
                edge_dir = -1.0
            if (y1 - y0) * edge_dir > 1.0 or fade > 0.25:
                cx = a.center().x()
                w_top = a.width() * 0.44 * (0.28 + 0.72 * fade)
                w_bot = min(rect.width() * 0.40, a.width() * 0.46) * (0.28 + 0.72 * fade)
                mid_y = (y0 + y1) / 2.0
                neck = QPainterPath()
                neck.moveTo(cx - w_top, y0)
                neck.cubicTo(cx - w_top * 0.42, y0 + (mid_y - y0) * 0.95,
                             cx - w_bot * 0.55, y1 - (y1 - mid_y) * 0.95,
                             cx - w_bot, y1)
                neck.lineTo(cx + w_bot, y1)
                neck.cubicTo(cx + w_bot * 0.55, y1 - (y1 - mid_y) * 0.95,
                             cx + w_top * 0.42, y0 + (mid_y - y0) * 0.95,
                             cx + w_top, y0)
                neck.closeSubpath()
                if pal['dark']:
                    ng = QLinearGradient(0, min(y0, y1), 0, max(y0, y1))
                    ng.setColorAt(0.0, QColor(64, 66, 78, 236))
                    ng.setColorAt(1.0, QColor(28, 30, 40, 232))
                else:
                    ng = QLinearGradient(0, min(y0, y1), 0, max(y0, y1))
                    ng.setColorAt(0.0, QColor(255, 255, 255, 240))
                    ng.setColorAt(1.0, QColor(238, 243, 252, 222))
                p.fillPath(neck, QBrush(ng))

        # 3) 玻璃面板：染色渐变 + 顶部高光 + 底部内阴影 + 中性亮边
        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        if pal['dark']:
            grad.setColorAt(0.0, QColor(62, 64, 76, 238))
            grad.setColorAt(0.55, QColor(38, 40, 50, 236))
            grad.setColorAt(1.0, QColor(20, 22, 30, 236))
            border = QColor(255, 255, 255, 78)
        else:
            grad.setColorAt(0.0, QColor(255, 255, 255, 244))
            grad.setColorAt(0.55, QColor(250, 251, 254, 236))
            grad.setColorAt(1.0, QColor(236, 241, 250, 228))
            border = QColor(255, 255, 255, 252)
        p.fillPath(path, QBrush(grad))

        p.save()
        p.setClipPath(path)
        top_hl = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + min(46.0, rect.height() * 0.6)))
        top_hl.setColorAt(0.0, QColor(255, 255, 255, 70 if pal['dark'] else 138))
        top_hl.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(rect, QBrush(top_hl))
        inner = QLinearGradient(rect.bottomLeft(), rect.topLeft())
        inner.setColorAt(0.0, QColor(0, 0, 0, 74 if pal['dark'] else 22))
        inner.setColorAt(0.14, QColor(0, 0, 0, 0))
        p.fillRect(rect, QBrush(inner))

        # 4) 选项行
        pad = self._pad
        row_h = self._row_h
        if content_a > 0.01:
            p.setOpacity(content_a)
            font = QFont(self.font())
            font.setPixelSize(13)
            font.setWeight(QFont.Weight.Medium)
            p.setFont(font)
            fm = p.fontMetrics()
            accent = pal['accent']
            for i, item in enumerate(self._items):
                rr = QRectF(rect.left() + pad, rect.top() + pad + i * row_h,
                            rect.width() - pad * 2, row_h)
                selected = (i == self._current)
                hovered = (i == self._hover)
                if selected or hovered:
                    pill = QPainterPath()
                    pill.addRoundedRect(rr.adjusted(0.5, 1.0, -0.5, -1.0), 11.0, 11.0)
                    if selected:
                        fill = QColor(accent.red(), accent.green(), accent.blue(), 58 if pal['dark'] else 44)
                        p.fillPath(pill, QBrush(fill))
                        p.setPen(QPen(QColor(255, 255, 255, 78 if pal['dark'] else 220), 1.0))
                    else:
                        fill = QColor(255, 255, 255, 38 if pal['dark'] else 190)
                        p.fillPath(pill, QBrush(fill))
                        p.setPen(QPen(QColor(255, 255, 255, 72 if pal['dark'] else 244), 1.0))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.drawPath(pill)
                ink = pal['ink'] if item.isEnabled else pal['faint']
                p.setPen(QPen(ink))
                text = str(item.text or '')
                avail = max(10.0, rr.width() - 26.0)
                elided = fm.elidedText(text, Qt.TextElideMode.ElideRight, int(avail))
                p.drawText(rr.adjusted(12.0, 0.0, -22.0, 0.0),
                           int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), elided)
                if selected:
                    pen = QPen(accent, 1.8)
                    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    p.setPen(pen)
                    cx = rr.right() - 14.0
                    cy = rr.center().y()
                    p.drawLine(QPointF(cx - 4.0, cy + 0.2), QPointF(cx - 1.0, cy + 3.2))
                    p.drawLine(QPointF(cx - 1.0, cy + 3.2), QPointF(cx + 4.4, cy - 3.2))
            p.setOpacity(1.0)
        p.restore()

        # 外描边
        pen = QPen(border, 1.2)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.end()


def _show_liquid_combo_menu(combo):
    """替换 qfluentwidgets 默认白色 RoundMenu，使用液态玻璃拉伸浮层。"""
    if not getattr(combo, 'items', None):
        return
    old = getattr(combo, 'dropMenu', None)
    if old is not None:
        try:
            old.close()
        except Exception:
            pass
        combo.dropMenu = None
    popup = _LiquidComboPopup(combo, combo.items, combo.currentIndex())
    combo.dropMenu = popup
    popup.closedSignal.connect(combo._onDropMenuClosed)
    def _clear_open_flag(c=combo, p=popup):
        try:
            c.setProperty('lgComboOpen', False)
            c.update()
        except Exception:
            pass
    popup.closedSignal.connect(_clear_open_flag)
    combo.setProperty('lgComboOpen', True)
    combo.update()
    popup.start()


class _GlassToolTip(QWidget):
    """自绘悬停提示气泡：跟随液态玻璃浅色/深色配色，替代系统黑色原生 QToolTip。"""

    def __init__(self):
        flags = Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        if hasattr(Qt, 'WindowTransparentForInput'):
            flags |= Qt.WindowTransparentForInput
        super().__init__(None, flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._frame = QFrame(self)
        self._frame.setObjectName('glassTipFrame')
        self._label = QLabel(self._frame)
        self._label.setObjectName('glassTipLabel')
        self._label.setTextFormat(Qt.PlainText)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._frame)
        body = QHBoxLayout(self._frame)
        body.setContentsMargins(10, 6, 10, 6)
        body.setSpacing(0)
        body.addWidget(self._label)
        self.setLayout(root)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def show_for(self, text, global_pos):
        pal = palette()
        if pal['dark']:
            bg, fg, border = 'rgba(30, 41, 59, 245)', '#f8fafc', 'rgba(255, 255, 255, 78)'
        else:
            bg, fg, border = 'rgba(255, 255, 255, 246)', '#0f172a', 'rgba(15, 23, 42, 60)'
        self._frame.setStyleSheet(
            f'QFrame#glassTipFrame {{ background-color: {bg}; border: 1px solid {border}; border-radius: 8px; }}'
        )
        self._label.setStyleSheet(
            f'color: {fg}; font-size: 12px; background: transparent; border: none;'
        )
        self._label.setText(text)
        self._label.adjustSize()
        self._frame.adjustSize()
        self.adjustSize()
        screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
        x, y = global_pos.x() + 14, global_pos.y() + 20
        if screen is not None:
            geo = screen.availableGeometry()
            x = max(geo.left() + 4, min(x, geo.right() - self.width() - 4))
            y = max(geo.top() + 4, min(y, geo.bottom() - self.height() - 4))
        self.move(x, y)
        self.show()
        self.raise_()
        self._hide_timer.start(4000)


class _GlassToolTipFilter(QObject):
    """全局事件过滤器：拦截 ToolTip 事件，用 _GlassToolTip 替换原生黑色提示。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tip = None

    def _tip_widget(self):
        if self._tip is None:
            self._tip = _GlassToolTip()
        return self._tip

    def eventFilter(self, obj, event):
        etype = event.type()
        if etype == QEvent.ToolTip:
            text = ''
            target = obj
            for _ in range(4):
                if target is None:
                    break
                try:
                    text = target.toolTip() or ''
                except Exception:
                    text = ''
                if text:
                    break
                target = target.parentWidget() if hasattr(target, 'parentWidget') else None
            if text and hasattr(obj, 'isEnabled') and obj.isEnabled():
                try:
                    self._tip_widget().show_for(text, event.globalPos())
                except Exception:
                    pass
            return True
        if etype in (QEvent.Leave, QEvent.Hide, QEvent.MouseButtonPress,
                     QEvent.Wheel, QEvent.KeyPress, QEvent.WindowDeactivate):
            if self._tip is not None and self._tip.isVisible():
                self._tip.hide()
        return False


_glass_tooltip_filter = None


def _install_glass_tooltip_filter():
    global _glass_tooltip_filter
    app = QApplication.instance()
    if app is None:
        return
    if _glass_tooltip_filter is not None:
        try:
            if _glass_tooltip_filter.parent() is app:
                return
        except Exception:
            pass
    _glass_tooltip_filter = _GlassToolTipFilter(app)
    app.installEventFilter(_glass_tooltip_filter)


def apply_liquid_glass(window, relayout=True):
    """在 MainWindow 构建完成后调用；也用于主题切换后的重新套用。

    relayout=False 时只刷新配色与样式，不改动控件尺寸和布局，避免主题切换时卡顿。
    """
    _install_qt_patches()
    # 主题切换后丢弃旧的模糊底图，下一次绘制按新配色重建
    invalidate_backdrop_cache(window if window.property('lgGlassApplied') else None)
    pal = palette()
    first_apply = not window.property('lgGlassApplied')
    window.setProperty('lgGlassApplied', True)

    # 悬停提示由自绘玻璃气泡接管（系统原生 QToolTip 在 Windows 上会沿用黑色底，全局样式也改不动）
    _install_glass_tooltip_filter()

    # 主窗口与主页容器透明，让极光底图透出来（结构性样式只在首次套用时设置，主题切换时不重复触发整树重排）
    for w in (window, getattr(window, 'home_interface', None)):
        if w is None:
            continue
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        if first_apply:
            w.setStyleSheet(f'background-color: transparent; border: none; color: {pal["ink"].name()};')
    if first_apply:
        try:
            window.stackedWidget.setStyleSheet('background-color: transparent; border: none;')
            window.stackedWidget.view.setStyleSheet('background-color: transparent; border: none;')
        except Exception:
            pass

    home = getattr(window, 'home_interface', None)
    if home is None:
        return

    # 三栏滚动容器保持透明
    if first_apply:
        for scroll in (home.left_scroll, home.mid_scroll):
            scroll.setStyleSheet(f"""
                QScrollArea {{ background-color: transparent; border: none; }}
                QScrollArea > QWidget > QWidget {{ background-color: transparent; }}
                QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
                QScrollBar::handle:vertical {{
                    background: {_css_color(rgba(pal['faint'], 120))};
                    border-radius: 4px; min-height: 28px;
                }}
                QScrollBar::handle:vertical:hover {{
                    background: {_css_color(rgba(pal['faint'], 190))};
                }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; background: none; }}
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
            """)
            scroll.viewport().setStyleSheet('background-color: transparent; border: none;')
        for content in (home.left_content, home.mid_content):
            content.setStyleSheet('background-color: transparent;')
    else:
        # 主题切换只更新滚动条滑块配色，避免对滚动容器整树重新应用样式表
        bar_qss = f"""
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
            QScrollBar::handle:vertical {{
                background: {_css_color(rgba(pal['faint'], 120))};
                border-radius: 4px; min-height: 28px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {_css_color(rgba(pal['faint'], 190))};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; background: none; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """
        for scroll in (home.left_scroll, home.mid_scroll):
            scroll.verticalScrollBar().setStyleSheet(bar_qss)
    home.left_layout.setSpacing(14)
    home.mid_layout.setSpacing(14)

    # 顶部控制条：玻璃卡片 + 预设下拉 + 主题三段液态切换 + 状态胶囊
    banner_w = getattr(home, 'banner_widget', None)
    if banner_w is not None:
        _mark(banner_w.banner, 'main')
        if first_apply:
            banner_w.banner.setStyleSheet('background-color: transparent; border: none;')
            try:
                banner_w.banner_layout.setContentsMargins(20, 9, 20, 9)
                banner_w.banner_layout.setSpacing(10)
            except Exception:
                pass
        for lbl_name in ('preset_label', 'theme_label'):
            lbl = getattr(banner_w, lbl_name, None)
            if lbl is not None:
                lbl.setStyleSheet(f'color: {pal["muted"].name()}; font-size: 12px; font-weight: 500; background: transparent;')
        if hasattr(banner_w, 'status_container'):
            if pal['dark']:
                bg = QColor(255, 255, 255, 24)
                bd = QColor(255, 255, 255, 58)
            else:
                bg = QColor(255, 255, 255, 205)
                bd = QColor(255, 255, 255, 245)
            if hasattr(banner_w.status_container, 'set_colors'):
                banner_w.status_container.set_colors(bg, bd)
            if first_apply:
                banner_w.status_container.setStyleSheet('background: transparent; border: none;')
        seg = getattr(banner_w, 'theme_segment', None)
        if seg is not None:
            _mark(seg, 'seg')
            if not hasattr(seg, 'refresh_theme') and not seg.property('lgThemeSegmentArmed'):
                seg.setFixedHeight(38)
                seg.setProperty('lgThemeSegmentArmed', True)
                current_item = seg.currentItem()
                current_key = current_item.property('routeKey') if current_item is not None else None
                for key, item in seg.items.items():
                    item.setStyleSheet(pivot_item_qss(pal, selected=(item is current_item or key == current_key)))
                    item.setFixedHeight(38)
                    item.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                    item.update()

    # 运行日志卡片
    log_w = getattr(home, 'log_widget', None)
    if log_w is not None:
        _mark(log_w.log_container, 'main')
        if first_apply:
            log_w.log_container.setStyleSheet('background-color: transparent; border: none;')
        head = getattr(log_w, 'log_header_label', None)
        if head is not None:
            head.setStyleSheet(f'color: {pal["ink"].name()}; font-size: 15px; font-weight: 600; background: transparent;')
        btn = getattr(log_w, 'feedback_folder_button', None)
        if btn is not None:
            btn.setStyleSheet(tool_button_qss(pal))

    # 设置分组：主玻璃卡 + 子玻璃卡
    groups = []
    try:
        groups = [
            window.settings_interface.fishingGroup,
            window.settings_interface.globalGroup,
        ]
    except Exception:
        groups = []

    for group in groups:
        _mark(group, 'group')
        if first_apply:
            group.setStyleSheet('background-color: transparent; border: none;')
            try:
                group.vBoxLayout.setContentsMargins(16, 14, 16, 16)
                group.vBoxLayout.setSpacing(6)
                group.cardLayout.setSpacing(6)
            except Exception:
                pass
        try:
            group.titleLabel.setStyleSheet(
                f'color: {pal["ink"].name()}; font-size: 16px; font-weight: 600; background: transparent; '
                'padding-left: 2px;')
            group.titleLabel.setContentsMargins(2, 0, 0, 4)
        except Exception:
            pass
        for card in group.findChildren(SettingCard, options=Qt.FindChildOption.FindDirectChildrenOnly):
            _mark(card, 'sub')
            if first_apply:
                card.setStyleSheet('background-color: transparent; border: none;')
            try:
                card.titleLabel.setStyleSheet(
                    f'color: {pal["ink"].name()}; font-size: 13px; font-weight: 600; background: transparent;')
                card.contentLabel.setStyleSheet(
                    f'color: {pal["muted"].name()}; font-size: 12px; font-weight: 400; background: transparent;')
            except Exception:
                pass

    # 给主页里所有保留控件套上玻璃样式
    for w in home.findChildren(QWidget):
        if isinstance(w, ComboBox):
            first = not w.property('lgGlassCombo')
            w.setProperty('lgGlassCombo', True)
            _ensure_repaint_filter(w)
            w.setStyleSheet(combo_qss(pal))
            if first:
                w.setFixedHeight(34)
            w.update()
        elif isinstance(w, (SpinBox, DoubleSpinBox)):
            first = not w.property('lgGlassSpin')
            w.setProperty('lgGlassSpin', True)
            _ensure_repaint_filter(w)
            w.setStyleSheet(spin_qss(pal))
            try:
                if first:
                    w.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    w.setFixedWidth(112)
                    w.setFixedHeight(34)
                    if hasattr(w, 'upButton') and hasattr(w, 'downButton'):
                        up, down = w.upButton, w.downButton
                        for btn in (up, down):
                            btn.setFixedSize(22, 22)
                            btn.setCursor(Qt.CursorShape.PointingHandCursor)
                        if not w.property('lgSpinArranged'):
                            layout = w.hBoxLayout
                            layout.removeWidget(up)
                            layout.removeWidget(down)
                            layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
                            # 减号在左、加号在右
                            layout.addWidget(down, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                            layout.addStretch(1)
                            layout.addWidget(up, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                            down.setToolTip('减少')
                            up.setToolTip('增加')
                            w.setProperty('lgSpinArranged', True)
                        w.hBoxLayout.setContentsMargins(5, 5, 5, 5)
                        w.hBoxLayout.setSpacing(0)
            except Exception:
                pass
            if hasattr(w, 'upButton'):
                w.upButton.update()
            if hasattr(w, 'downButton'):
                w.downButton.update()
        elif isinstance(w, PrimaryPushButton):
            style_button(w, pal)
        elif isinstance(w, PushButton) and not isinstance(w, (ComboBox, PivotItem)):
            style_button(w, pal)
        elif isinstance(w, ToolButton) and not isinstance(w, (Indicator, SpinButton)):
            w.setStyleSheet(tool_button_qss(pal))
        elif isinstance(w, QLineEdit) and not isinstance(w, (SpinBox, DoubleSpinBox)):
            if isinstance(w.parent(), QAbstractSpinBox):
                continue
            w.setProperty('lgGlassEdit', True)
            _ensure_repaint_filter(w)
            w.setStyleSheet(line_edit_qss(pal, capturing=bool(w.property('isCapturing'))))
            w.update()
        elif isinstance(w, CheckBox):
            w.setStyleSheet(f'CheckBox {{ color: {pal["ink"].name()}; background: transparent; }}')

    # 底部保存/恢复按钮（不属于任何 group）
    try:
        si = window.settings_interface
        for btn in (getattr(si, 'resetFishingConfigButton2', None), getattr(si, 'savePresetButton', None)):
            if btn is not None:
                style_button(btn, pal)
    except Exception:
        pass

    # 主题切换后刷新分段控件
    try:
        seg = banner_w.theme_segment if banner_w is not None else None
        if seg is not None and hasattr(seg, 'refresh_theme'):
            seg.refresh_theme()
        elif seg is not None:
            current_item = seg.currentItem()
            current_key = current_item.property('routeKey') if current_item is not None else None
            for key, item in seg.items.items():
                item.setStyleSheet(pivot_item_qss(pal, selected=(item is current_item or key == current_key)))
                item.setFixedHeight(38)
                item.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                item.update()
    except Exception:
        pass

    # 设定卡片文字换行/高度重排（仅构建阶段执行；主题切换不改布局，避免卡顿）
    if relayout:
        QTimer.singleShot(0, lambda: relayout_setting_cards(home))
        QTimer.singleShot(120, lambda: relayout_setting_cards(home))
        QTimer.singleShot(320, lambda: relayout_setting_cards(home))

    # 重新打磨并重绘（自定义 paintEvent 读取 isDarkTheme 实时生效）
    for w in window.findChildren(QWidget):
        if w.property('lgGlass') is not None or isinstance(w, (ComboBox, SpinBox, DoubleSpinBox, PushButton, PrimaryPushButton, ToolButton, PivotItem, SpinButton)):
            w.update()
    window.update()