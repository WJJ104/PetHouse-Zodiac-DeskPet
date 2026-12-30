"""启动选宠向导、任务提醒弹窗。"""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QScrollArea, QVBoxLayout, QWidget,
)

from config import APP_NAME, INITIAL_SPECIES, PET_GROUPS, SPECIAL_EFFECTS, SPECIES, ZODIAC_VARIANTS
from panels.bag_settings import SpeciesPreview
from sound import play_sound
from widgets import btn, label, section


class PickCard(QFrame):
    """向导中的一只可选形象卡片（整卡可点击）。"""

    clicked = Signal(str)

    def __init__(self, key: str, size: int = 86):
        super().__init__()
        self.key = key
        self.setObjectName("Card")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedWidth(146)
        v = QVBoxLayout(self)
        v.setContentsMargins(6, 8, 6, 8)
        v.setSpacing(2)
        pv = SpeciesPreview(key, size)
        pv.clicked.connect(lambda: self.clicked.emit(key))
        v.addWidget(pv, 0, Qt.AlignCenter)
        n = QLabel(SPECIES[key]["short"])
        n.setAlignment(Qt.AlignCenter)
        n.setStyleSheet("font-size:12px;font-weight:bold;")
        v.addWidget(n)
        d = SPECIAL_EFFECTS.get(SPECIES[key].get("effect", ""), SPECIES[key]["desc"])
        desc = QLabel(d)
        desc.setObjectName("Muted")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        v.addWidget(desc)

    def mousePressEvent(self, _):
        self.clicked.emit(self.key)

    def highlight(self, on: bool):
        self.setStyleSheet("QFrame#Card{background:%s;border:2px solid %s;border-radius:14px;}" %
                           ("#FFF6E4" if on else "#FFFFFF", "#C99A4E" if on else "#EFE0C9"))


class PetPickerDialog(QDialog):
    """首次启动：十二生肖国风潮玩 12 款全部可选。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} · 选择你的伙伴")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setFixedSize(660, 560)
        self.setStyleSheet("QDialog{background:#FFFCF7;}")
        self.chosen = INITIAL_SPECIES[0]
        self.cards: dict[str, PickCard] = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(8)
        t = QLabel("选一只陪你打卡的小伙伴")
        t.setStyleSheet("font-size:19px;font-weight:bold;color:#4B3A32;")
        root.addWidget(t)
        self.info = label("十二生肖 12 款全部可直接选用 · 之后可在背包里随时切换、也可以再添加好几只", "Muted")
        root.addWidget(self.info)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        v = QVBoxLayout(host)
        v.setContentsMargins(2, 4, 2, 4)
        v.setSpacing(6)
        for gname, keys in PET_GROUPS:
            v.addWidget(section(gname))
            grid = QGridLayout()
            grid.setSpacing(8)
            for i, key in enumerate(keys):
                card = PickCard(key)
                card.clicked.connect(self.select)
                self.cards[key] = card
                grid.addWidget(card, i // 4, i % 4)
            v.addLayout(grid)
        v.addStretch(1)
        scroll.setWidget(host)
        root.addWidget(scroll, 1)

        nr = QHBoxLayout()
        nr.addWidget(label("给它取个名字："))
        self.name = QLineEdit(SPECIES[self.chosen]["short"])
        self.name.setMaxLength(12)
        nr.addWidget(self.name, 1)
        self.hint = label("", "Muted")
        nr.addWidget(self.hint)
        root.addLayout(nr)
        b = btn("就选它啦，开始打卡", True)
        b.setFixedHeight(38)
        b.clicked.connect(self.accept)
        root.addWidget(b)
        self.select(self.chosen)

    def select(self, key: str):
        self.chosen = key
        for k, card in self.cards.items():
            card.highlight(k == key)
        if self.name.text() in [SPECIES[k]["short"] for k in INITIAL_SPECIES]:
            self.name.setText(SPECIES[key]["short"])
        v = ZODIAC_VARIANTS.get(key)
        self.hint.setText(v["tag"] + " · " + v["personality"] if v else "瑞兽迎春")

    def result(self) -> tuple[str, str]:
        return self.chosen, self.name.text().strip() or SPECIES[self.chosen]["short"]


class ReminderPopup(QWidget):
    """临近截止自动弹出的轻提醒，8 秒后自动消失。"""

    def __init__(self, text: str, sound: bool = True):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(320, 92)
        self.text = text
        self._draw_text = text
        screen = self.screen().availableGeometry() if self.screen() else None
        if screen:
            self.move(screen.right() - 340, screen.bottom() - 130)
        QTimer.singleShot(8000, self.close)
        play_sound("notify", sound)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setBrush(QColor(255, 252, 244, 248))
        p.setPen(QColor("#E8CE9F"))
        p.drawRoundedRect(QRectF(4, 4, self.width() - 8, self.height() - 8), 14, 14)
        from PySide6.QtGui import QFont
        p.setPen(QColor("#A83F3C"))
        p.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        p.drawText(QRectF(20, 15, self.width() - 40, 30), Qt.AlignLeft | Qt.AlignVCenter, "瑞兽提醒")
        p.setFont(QFont("Microsoft YaHei", 9))
        p.setPen(QColor("#6B5547"))
        p.drawText(QRectF(20, 42, self.width() - 40, 38), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap, self.text)

    def mousePressEvent(self, _):
        self.close()
