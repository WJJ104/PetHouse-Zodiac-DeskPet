"""通用 UI 组件与全局样式。"""
from __future__ import annotations

import math

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

# 国风暖金 × 象牙白 × 朱红点缀，与十二生肖金角璎珞形象呼应
ACCENT = "#C9554E"          # 朱红（主按钮 / 强调）
ACCENT_DARK = "#A83F3C"
GOLD = "#C99A4E"        # 鎏金
GOLD_DARK = "#A9742C"
GOLD_SOFT = "#FBEED7"
TEXT = "#4B3A32"
MUTED = "#9A887A"
BG = "#FFFCF7"
CARD = "#FFFFFF"
BORDER = "#EFE0C9"

APP_QSS = f"""
* {{ font-family: 'Microsoft YaHei UI','Microsoft YaHei',sans-serif; color: {TEXT}; }}
QWidget#Root {{ background: {BG}; }}
QFrame#Card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 16px; }}
QLabel#Title {{ font-size: 19px; font-weight: bold; color: {TEXT}; }}
QLabel#Section {{ font-size: 13px; font-weight: bold; color: {GOLD_DARK}; }}
QLabel#Muted {{ color: {MUTED}; font-size: 11px; }}
QPushButton {{ background: #FFFFFF; border: 1px solid {BORDER}; border-radius: 9px;
              padding: 7px 14px; font-size: 12px; }}
QPushButton:hover {{ background: {GOLD_SOFT}; border-color: #E3C88F; }}
QPushButton:pressed {{ background: #F6E3BF; }}
QPushButton#Primary {{ background: {ACCENT}; color: white; border: none; font-weight: bold; }}
QPushButton#Primary:hover {{ background: {ACCENT_DARK}; }}
QPushButton:disabled {{ background: #F7F2EA; color: #C3B6A8; }}
QPushButton#Nav {{ text-align: left; padding: 9px 16px; border: none; background: transparent;
                  border-radius: 10px; font-size: 13px; }}
QPushButton#Nav:hover {{ background: #F8EBD3; }}
QPushButton#Nav[active="true"] {{ background: #F8E6C6; color: {ACCENT_DARK};
                                  font-weight: bold; border: none; }}
QLineEdit, QTextEdit, QPlainTextEdit, QDateTimeEdit, QComboBox, QSpinBox {{
    background: #FFFFFF; border: 1px solid {BORDER}; border-radius: 8px; padding: 6px 9px;
    font-size: 12px; selection-background-color: #F6DCB0;
}}
QLineEdit:focus, QTextEdit:focus, QDateTimeEdit:focus, QComboBox:focus {{
    border-color: {GOLD}; }}
QComboBox::drop-down {{ border: none; width: 18px; }}
QCheckBox, QRadioButton {{ font-size: 12px; spacing: 7px; }}
QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget {{
    border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #E8D5B4; border-radius: 4px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {GOLD}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ padding: 7px 18px; background: transparent; border-radius: 8px; }}
QTabBar::tab:selected {{ background: {GOLD_SOFT}; color: {GOLD_DARK}; font-weight: bold; }}
QSlider::groove:horizontal {{ height: 5px; background: #F1E4D0; border-radius: 3px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -5px 0; border-radius: 7px; background: {GOLD}; }}
QSlider::sub-page:horizontal {{ background: {GOLD}; border-radius: 3px; }}
QProgressBar {{ border: none; background: #F6EBD9; border-radius: 6px; height: 11px; text-align: center; }}
QProgressBar::chunk {{ background: {GOLD}; border-radius: 6px; }}
QMenu {{ background: white; border: 1px solid {BORDER}; border-radius: 8px; padding: 5px; }}
QMenu::item {{ padding: 6px 20px; border-radius: 5px; }}
QMenu::item:selected {{ background: {GOLD_SOFT}; color: {ACCENT_DARK}; }}
QToolTip {{ background: #FFFAEF; border: 1px solid {BORDER}; color: {TEXT}; }}
"""


def label(text: str, kind: str = "") -> QLabel:
    l = QLabel(text)
    if kind:
        l.setObjectName(kind)
    return l


def section(text: str) -> QLabel:
    return label(text, "Section")


def btn(text: str, primary: bool = False) -> QPushButton:
    b = QPushButton(text)
    if primary:
        b.setObjectName("Primary")
    b.setCursor(Qt.PointingHandCursor)
    return b


def card(layout=None) -> QFrame:
    f = QFrame()
    f.setObjectName("Card")
    if layout is None:
        layout = QVBoxLayout(f)
    else:
        f.setLayout(layout)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(9)
    return f


def hbox(*items, stretch: bool = False):
    h = QHBoxLayout()
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(8)
    for it in items:
        if isinstance(it, QWidget):
            h.addWidget(it)
        elif isinstance(it, int):
            h.addSpacing(it)
        else:
            h.addLayout(it)
    if stretch:
        h.addStretch(1)
    return h


class PetBadge(QWidget):
    """侧栏「今日瑞兽」小像：金框暖底 + 轻微呼吸/眨眼的实时宠物预览。"""

    def __init__(self, core, size: tuple[int, int] = (150, 138)):
        super().__init__()
        self.core = core
        self.setFixedSize(*size)
        self._t = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(120)
        core.pets_changed.connect(lambda: self.update())

    def _tick(self):
        self._t += 0.12
        self.update()

    def paintEvent(self, _):
        from pet_renderer import Pose, draw_pet
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        p.setBrush(QColor("#FFF6E4"))
        p.setPen(QPen(QColor("#E8CE9F"), 1.3))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 14, 14)
        p.setPen(QColor(GOLD_DARK))
        f = QFont("Microsoft YaHei", 8, QFont.Bold)
        p.setFont(f)
        p.drawText(QRectF(0, 8, w, 16), Qt.AlignCenter, "今 日 瑞 兽")
        pet = self.core.pets[0] if self.core.pets else None
        species = pet.species if pet else "zodiac_goat"
        bob = math.sin(self._t * 1.6) * 1.6
        blink = 1.0 if (self._t % 4.2) > 4.05 else 0.0
        p.save()
        p.translate((w - 96) / 2, 20 + bob)
        draw_pet(p, species, Pose(t=self._t, blink=blink, breathe=math.sin(self._t * 1.6)), 96, {}, "无")
        p.restore()
        p.setPen(QColor(TEXT))
        p.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        p.drawText(QRectF(0, h - 27, w, 18), Qt.AlignCenter,
                   pet.name if pet else "还没有伙伴")
        p.setPen(QColor(MUTED))
        p.setFont(QFont("Microsoft YaHei", 8))
        p.drawText(QRectF(0, h - 14, w, 13), Qt.AlignCenter,
                   f"Lv.{pet.level}　好感 {pet.affection}" if pet else "选一只陪你打卡")


class StatCard(QFrame):
    """统计面板核心数据卡片。"""

    def __init__(self, title: str, value: str = "0", color: str = ACCENT):
        super().__init__()
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(2)
        self.v = QLabel(value)
        self.v.setStyleSheet(f"font-size:24px;font-weight:bold;color:{color};")
        self.t = QLabel(title)
        self.t.setObjectName("Muted")
        lay.addWidget(self.v)
        lay.addWidget(self.t)

    def set_value(self, text: str):
        self.v.setText(text)


class ProgressRing(QWidget):
    """今日目标环：渐变金弧 + 缓动数值，用于统计面板的一眼概览。"""

    def __init__(self, caption: str = "今日目标", color: str = GOLD):
        super().__init__()
        self.caption = caption
        self.color = QColor(color)
        self.target = 0.0
        self._cur = 0.0
        self.setFixedSize(112, 112)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._ease)
        self.timer.start(60)

    def set_value(self, ratio: float):
        self.target = max(0.0, min(1.0, ratio))

    def _ease(self):
        if abs(self._cur - self.target) < 0.004:
            self._cur = self.target
        else:
            self._cur += (self.target - self._cur) * 0.16
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = 42.0
        cx, cy = self.width() / 2, self.height() / 2 - 4
        rect = QRectF(cx - r, cy - r, r * 2, r * 2)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#F3E7D2"), 9, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(rect)
        if self._cur > 0.001:
            hi = QColor("#F6D68F")
            p.setPen(QPen(self.color, 9, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(rect, 90 * 16, -round(self._cur * 360 * 16))
            p.setPen(QPen(hi, 3, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(rect, 90 * 16, -round(self._cur * 360 * 16 * .55))
        p.setPen(QColor(TEXT))
        f = QFont("Microsoft YaHei", 16, QFont.Bold)
        p.setFont(f)
        p.drawText(QRectF(cx - r, cy - 16, r * 2, 26), Qt.AlignCenter, f"{round(self._cur * 100)}%")
        p.setPen(QColor(MUTED))
        p.setFont(QFont("Microsoft YaHei", 8))
        p.drawText(QRectF(cx - r, cy + 8, r * 2, 16), Qt.AlignCenter, self.caption)
        # 顶部小珠光
        p.setBrush(QColor("#FFF3D2"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(cx - 2.5, cy - r - 2.5, 5, 5))


class WeekChart(QWidget):
    """简单周折线图（纯 QPainter，无第三方图表依赖）。"""

    def __init__(self, color: str = ACCENT):
        super().__init__()
        self.color = color
        self.data: list[tuple[str, int]] = [("", 0)] * 7
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_data(self, data: list[tuple[str, int]]):
        self.data = data
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        left, right, top, bottom = 34, 12, 16, 26
        vals = [v for _, v in self.data]
        hi = max(1, max(vals)) * 1.25
        # 网格
        p.setPen(QPen(QColor("#F2E7E2"), 1))
        for i in range(4):
            y = top + (h - top - bottom) * i / 3
            p.drawLine(left, y, w - right, y)
            p.setPen(QColor("#B7A9A5"))
            f = QFont("Microsoft YaHei", 8)
            p.setFont(f)
            p.drawText(0, y - 7, left - 5, 14, Qt.AlignRight, str(round(hi * (3 - i) / 3)))
            p.setPen(QPen(QColor("#F2E7E2"), 1))
        if not self.data:
            return
        step = (w - left - right) / max(1, len(self.data) - 1)
        pts = []
        for i, (_, v) in enumerate(self.data):
            x = left + i * step
            y = top + (h - top - bottom) * (1 - v / hi)
            pts.append((x, y))
        area = QPainterPath()
        area.moveTo(pts[0][0], h - bottom)
        for x, y in pts:
            area.lineTo(x, y)
        area.lineTo(pts[-1][0], h - bottom)
        area.closeSubpath()
        fill = QColor(self.color)
        fill.setAlpha(38)
        p.setBrush(fill)
        p.setPen(Qt.NoPen)
        p.drawPath(area)
        p.setPen(QPen(QColor(self.color), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for a, b in zip(pts, pts[1:]):
            p.drawLine(a[0], a[1], b[0], b[1])
        p.setFont(QFont("Microsoft YaHei", 8))
        for (x, y), (name, v) in zip(pts, self.data):
            p.setBrush(QColor("#FFFFFF"))
            p.setPen(QPen(QColor(self.color), 2))
            p.drawEllipse(QRectF(x - 3, y - 3, 6, 6))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(x - 20, h - bottom + 4, 40, 16), Qt.AlignCenter, name)
            if v:
                p.setPen(QColor(self.color))
                p.drawText(QRectF(x - 20, y - 19, 40, 14), Qt.AlignCenter, str(v))
