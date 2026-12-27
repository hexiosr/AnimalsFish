"""顶部主题分段控件：液态玻璃拖动透镜。

交互与视觉对齐参考项目 PeripheralBatteryForTM 的 ThemeSeg 分段：
- 三个等宽槽位，静止时是干净的纯白 / 中性深灰胶囊；
- 按下或拖动时切换成玻璃透镜，内部对轨道与文字做真实放大折射，
  并叠指针光斑与柔和投影；
- 支持按住横向拖动跟手、松手吸附最近槽位、点击切换时带弹性过冲动画。
"""
from __future__ import annotations

import math

from PySide6.QtCore import (
    Qt, Signal, QRectF, QPointF, QVariantAnimation, QEasingCurve, QSize,
)
from PySide6.QtGui import (
    QColor, QPainter, QPainterPath, QLinearGradient, QRadialGradient,
    QPen, QBrush, QFont, QFontMetricsF, QPixmap,
)
from PySide6.QtWidgets import QWidget


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _palette():
    from src.gui.liquid_glass import palette
    return palette()


def _ease_out_back(t: float, c1: float = 1.70158) -> float:
    c3 = c1 + 1.0
    u = t - 1.0
    return 1.0 + c3 * u * u * u + c1 * u * u


def _ease_out_cubic(t: float) -> float:
    return 1.0 - (1.0 - t) ** 3


class LiquidThemeSegment(QWidget):
    """可拖动、带真实折射透镜动画的三段主题切换控件。"""

    currentItemChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._keys: list[str] = []
        self._labels: list[str] = []
        self._index = -1
        self._pos = 0.0
        self._swell = 0.0
        self._lens_active = False
        self._pressed = False
        self._dragging = False
        self._down_x = 0.0
        self._pointer_x = -1.0
        self._hover = -1

        self._anim_from = 0.0
        self._anim_to = 0.0
        self._anim_peak = 0.0
        self._anim_overshoot = False

        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.valueChanged.connect(self._on_anim_tick)
        self._anim.finished.connect(self._on_anim_finished)

        self.setFixedSize(236, 38)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    # ------------------------------------------------------------------ API
    def addItem(self, key: str, text: str):
        self._keys.append(key)
        self._labels.append(text)
        if self._index < 0:
            self._index = 0
            self._pos = 0.0
        self.updateGeometry()
        self.update()

    def setItemText(self, key: str, text: str):
        try:
            idx = self._keys.index(key)
        except ValueError:
            return
        self._labels[idx] = text
        self.update()

    def currentKey(self) -> str:
        if 0 <= self._index < len(self._keys):
            return self._keys[self._index]
        return ''

    # 兼容旧 SegmentedWidget 的调用习惯
    def currentItem(self):
        return self.currentKey()

    def setCurrentItem(self, key: str):
        if key not in self._keys:
            return
        idx = self._keys.index(key)
        if idx == self._index:
            return
        self._index = idx
        if self.isVisible():
            self._animate_to(float(idx), 240, peak=0.0, overshoot=False, lens=True)
        else:
            self._anim.stop()
            self._pos = float(idx)
            self._swell = 0.0
            self._lens_active = False
            self.update()

    def refresh_theme(self):
        """主题换色后调用：下一帧按新调色板重绘。"""
        self.update()

    # ------------------------------------------------------------- animation
    def _animate_to(self, to_pos: float, duration: int = 320, peak: float = 1.0,
                    overshoot: bool = True, lens: bool = True):
        self._anim.stop()
        self._anim_from = self._pos
        self._anim_to = float(to_pos)
        self._anim_peak = max(0.0, float(peak))
        self._anim_overshoot = bool(overshoot)
        self._lens_active = bool(lens)
        self._anim.setDuration(max(1, int(duration)))
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def _on_anim_tick(self, value):
        t = _clamp(float(value), 0.0, 1.0)
        eased = _ease_out_back(t) if self._anim_overshoot else _ease_out_cubic(t)
        self._pos = _clamp(self._anim_from + (self._anim_to - self._anim_from) * eased, 0.0, 2.0)
        if self._anim_peak > 0.0:
            # 峰值出现在动画前 40% 左右，像液体鼓起再回落
            self._swell = self._anim_peak * math.sin(math.pi * (t ** 0.75))
        else:
            self._swell = 0.0
        self.update()

    def _on_anim_finished(self):
        self._pos = _clamp(self._anim_to, 0.0, 2.0)
        self._swell = 0.0
        self._lens_active = False
        self._pressed = False
        self._dragging = False
        self.update()

    # ------------------------------------------------------------- geometry
    def _slot_w(self) -> float:
        return max(1.0, self.width() / 3.0)

    def _slot_at(self, x: float) -> int:
        w = max(1.0, float(self.width()))
        return int(_clamp(math.floor(float(x) * 3.0 / w), 0, 2))

    def _drag_pos(self, x: float) -> float:
        return _clamp(float(x) / self._slot_w() - 0.5, 0.0, 2.0)

    def _lens_rect(self, w: float, h: float) -> QRectF:
        inset = 3.0
        slot_w = w / 3.0
        base_w = max(1.0, slot_w - inset * 2.0)
        base_h = max(1.0, h - inset * 2.0)
        swell = _clamp(self._swell, 0.0, 1.0)
        lens_w, lens_h = base_w, base_h
        if self._lens_active or self._dragging:
            lens_w = base_w * (1.0 + 0.06 * swell)
            lens_h = base_h * (1.0 + 0.18 * swell)
            lens_h = min(lens_h, h - 1.2)
        cx = slot_w * (self._pos + 0.5)
        cy = h * 0.5
        return QRectF(cx - lens_w * 0.5, cy - lens_h * 0.5, lens_w, lens_h)

    # --------------------------------------------------------------- events
    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = event.position().x()
        self._anim.stop()
        self._pressed = True
        self._dragging = False
        self._down_x = x
        self._pointer_x = x
        self._lens_active = True
        self._swell = max(self._swell, 0.42)
        self.update()
        event.accept()

    def mouseMoveEvent(self, event):
        x = event.position().x()
        if self._pressed:
            if not self._dragging and abs(x - self._down_x) >= 4.0:
                self._dragging = True
                self._anim.stop()
                self._lens_active = True
            if self._dragging:
                self._pointer_x = x
                self._pos = self._drag_pos(x)
                self._swell = 1.0
                self.update()
            event.accept()
            return
        slot = self._slot_at(x)
        if slot != self._hover:
            self._hover = slot
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self._pressed:
            return
        x = event.position().x()
        was_dragging = self._dragging
        self._pressed = False
        self._dragging = False
        self._pointer_x = -1.0
        if was_dragging:
            target = _clamp(math.floor(x * 3.0 / max(1.0, float(self.width()))), 0, 2)
            if target != self._index:
                self._index = target
                self._animate_to(float(target), 240, peak=0.0, overshoot=False, lens=True)
                self.currentItemChanged.emit(self._keys[target])
            else:
                self._animate_to(float(target), 260, peak=0.0, overshoot=False, lens=True)
        else:
            target = self._slot_at(x)
            if target != self._index:
                self._index = target
                self._animate_to(float(target), 320, peak=1.0, overshoot=True, lens=True)
                self.currentItemChanged.emit(self._keys[target])
            else:
                self._animate_to(float(self._index), 150, peak=0.0, overshoot=False, lens=True)
        self.update()
        event.accept()

    def leaveEvent(self, event):
        if self._hover != -1 and not self._pressed:
            self._hover = -1
            self.update()
        super().leaveEvent(event)

    def sizeHint(self) -> QSize:
        return QSize(236, 38)

    # ---------------------------------------------------------------- paint
    def paintEvent(self, event):
        w = float(self.width())
        h = float(self.height())
        if w <= 2.0 or h <= 2.0:
            return
        pal = _palette()
        dpr = max(1.0, float(self.devicePixelRatioF()))
        off = QPixmap(int(round(w * dpr)), int(round(h * dpr)))
        off.fill(Qt.GlobalColor.transparent)
        op = QPainter(off)
        op.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        op.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        op.scale(dpr, dpr)
        lens_rect = self._lens_rect(w, h)
        lens_active = self._lens_active or self._dragging or self._swell > 0.01
        self._paint_base(op, pal, w, h, lens_rect, lens_active)
        op.end()

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawPixmap(QRectF(0, 0, w, h), off, QRectF(0, 0, off.width(), off.height()))
        if lens_active:
            self._paint_lens(p, off, pal, lens_rect, w, h, dpr)
        p.end()

    def _paint_base(self, p: QPainter, pal, w: float, h: float,
                    lens_rect: QRectF, lens_active: bool):
        dark = pal['dark']
        track = QRectF(0.8, 0.8, w - 1.6, h - 1.6)
        r = track.height() / 2.0
        track_path = QPainterPath()
        track_path.addRoundedRect(track, r, r)

        # 轨道：半透明内凹玻璃槽
        tg = QLinearGradient(track.topLeft(), track.bottomLeft())
        if dark:
            tg.setColorAt(0.0, QColor(5, 9, 20, 205))
            tg.setColorAt(0.55, QColor(16, 25, 48, 162))
            tg.setColorAt(1.0, QColor(255, 255, 255, 12))
        else:
            tg.setColorAt(0.0, QColor(108, 130, 174, 74))
            tg.setColorAt(0.55, QColor(194, 209, 236, 112))
            tg.setColorAt(1.0, QColor(255, 255, 255, 168))
        p.fillPath(track_path, tg)

        p.save()
        p.setClipPath(track_path)
        inner = QLinearGradient(track.topLeft(), QPointF(track.left(), track.top() + 11.0))
        inner.setColorAt(0.0, QColor(0, 0, 0, 72 if dark else 30))
        inner.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(track.left(), track.top(), track.width(), 11.0), inner)
        p.restore()

        p.setPen(QPen(QColor(255, 255, 255, 42 if dark else 205), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(track_path)

        # 静止滑块：干净的深灰 / 瓷白胶囊 + 轻投影
        if not lens_active:
            inset = 3.0
            slot_w = w / 3.0
            pill = QRectF(slot_w * self._pos + inset, inset,
                          slot_w - inset * 2.0, h - inset * 2.0)
            pr = pill.height() / 2.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 26 if dark else 12))
            p.drawRoundedRect(pill.adjusted(-0.5, 2.6, 0.5, 2.6), pr, pr)
            p.setBrush(QColor(0, 0, 0, 58 if dark else 26))
            p.drawRoundedRect(pill.translated(0.0, 1.2), pr, pr)
            pill_path = QPainterPath()
            pill_path.addRoundedRect(pill, pr, pr)
            if dark:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(68, 72, 84, 252))
                p.drawPath(pill_path)
                p.setPen(QPen(QColor(0, 0, 0, 44), 1.0))
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 255))
                p.drawPath(pill_path)
                p.setPen(QPen(QColor(76, 110, 165, 28), 1.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            inner_pill = QPainterPath()
            ir = pill.adjusted(1.2, 1.2, -1.2, -1.2)
            inner_pill.addRoundedRect(ir, ir.height() / 2.0, ir.height() / 2.0)
            p.drawPath(inner_pill)

        # 文字：静止时高亮当前项 / 悬停项；透镜激活时按与透镜重叠超过 45% 高亮
        font = QFont(self.font())
        font.setPixelSize(13)
        fm = QFontMetricsF(font)
        ink = QColor(255, 255, 255) if dark else QColor(15, 23, 42)
        muted = QColor(170, 180, 198) if dark else QColor(100, 116, 139)
        slot_w = w / 3.0
        for i, label in enumerate(self._labels):
            tw = fm.horizontalAdvance(label)
            slot_cx = slot_w * (i + 0.5)
            if lens_active:
                l0 = slot_cx - tw * 0.5
                l1 = slot_cx + tw * 0.5
                overlap = max(0.0, min(lens_rect.right(), l1) - max(lens_rect.left(), l0))
                lit = overlap > tw * 0.45
            else:
                lit = (i == self._index) or (self._hover == i and not self._pressed)
            f = QFont(font)
            f.setWeight(QFont.Weight.DemiBold if lit else QFont.Weight.Medium)
            p.setFont(f)
            p.setPen(ink if lit else muted)
            p.drawText(QRectF(slot_w * i, 0.0, slot_w, h),
                       int(Qt.AlignmentFlag.AlignCenter), label)

    def _paint_lens(self, p: QPainter, off: QPixmap, pal, lens: QRectF,
                    w: float, h: float, dpr: float):
        dark = pal['dark']
        r = lens.height() / 2.0

        # 多层柔和投影：离地影 + 接触影
        p.setPen(Qt.PenStyle.NoPen)
        for dy, alpha in ((5.0, 46 if dark else 18), (2.4, 74 if dark else 30), (1.0, 60 if dark else 22)):
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(lens.translated(0.0, dy), r, r)

        path = QPainterPath()
        path.addRoundedRect(lens, r, r)
        p.save()
        p.setClipPath(path)

        # 真实折射：把透镜下方（轨道/文字）的离屏画面按透镜中心放大绘制
        swell = _clamp(self._swell, 0.0, 1.0)
        mag = 1.06 + 0.09 * swell
        cx, cy = lens.center().x(), lens.center().y()
        sw = lens.width() / mag
        sh = lens.height() / mag
        sx = _clamp(cx - sw * 0.5, 0.0, max(0.0, w - sw))
        sy = _clamp(cy - sh * 0.5, 0.0, max(0.0, h - sh))
        p.drawPixmap(lens, off, QRectF(sx * dpr, sy * dpr, sw * dpr, sh * dpr))

        # 很轻的冷色玻璃薄雾
        p.fillPath(path, QColor(255, 255, 255, 22 if dark else 14))

        # 指针光斑：拖动时随指针柔和点亮透镜
        radius = max(lens.height() * 0.72, lens.width() * 0.14)
        px = self._pointer_x if self._pointer_x >= 0 else cx
        px = _clamp(px, lens.left() + lens.width() * 0.20, lens.right() - lens.width() * 0.20)
        p.save()
        p.translate(px, cy)
        p.scale(1.0, 0.62)
        glow = QRadialGradient(QPointF(0, 0), radius)
        glow.setColorAt(0.0, QColor(255, 255, 255, 62 if dark else 88))
        glow.setColorAt(0.55, QColor(255, 255, 255, 26 if dark else 40))
        glow.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(0, 0), radius, radius)
        p.restore()
        p.restore()

        # 外缘：干净的中性玻璃细描边 + 顶部白色高光，制造液态透镜轮廓
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 150) if dark else QColor(140, 165, 205, 150), 1.3))
        p.drawPath(path)
        top = QLinearGradient(lens.topLeft(), lens.topRight())
        top.setColorAt(0.0, QColor(255, 255, 255, 0))
        top.setColorAt(0.5, QColor(255, 255, 255, 210 if dark else 235))
        top.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(QPen(top, 1.1))
        p.drawLine(QPointF(lens.left() + r, lens.top() + 1.1),
                   QPointF(lens.right() - r, lens.top() + 1.1))