"""模块6 成就系统 / 可选彩蛋：石头剪刀布。"""
from __future__ import annotations

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from config import ACHIEVEMENTS
from widgets import btn, card, hbox, label, section

HANDS = ["石头", "剪刀", "布"]
BEATS = {"石头": "剪刀", "剪刀": "布", "布": "石头"}


class AchievementPanel(QWidget):
    def __init__(self, core):
        super().__init__()
        self.core = core
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        from PySide6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.host = QWidget()
        self.lay = QVBoxLayout(self.host)
        self.lay.setContentsMargins(24, 20, 24, 20)
        self.lay.setSpacing(12)
        scroll.setWidget(self.host)
        root.addWidget(scroll)
        core.stats_changed.connect(self.refresh)
        core.pets_changed.connect(self.refresh)
        core.achievement.connect(lambda _: self.refresh())
        self.refresh()

    def refresh(self, *_):
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        st = self.core.storage.state
        self.lay.addLayout(hbox(label("成就徽章", "Title"), 12,
                                label(f"已点亮 {len(st.achievements)} / {len(ACHIEVEMENTS)}", "Muted"),
                                stretch=True))
        c = card()
        g = QGridLayout()
        g.setSpacing(10)
        for i, a in enumerate(ACHIEVEMENTS):
            got = a["id"] in st.achievements
            claimed = a["id"] in st.claimed
            f = QFrame()
            f.setObjectName("Card")
            f.setStyleSheet("QFrame#Card{background:%s;}" % ("#FFF6F8" if got else "#FAF7F5"))
            v = QVBoxLayout(f)
            v.setContentsMargins(12, 10, 12, 10)
            badge = QLabel("★" if got else "☆")
            badge.setStyleSheet(f"font-size:24px;color:{'#E8A75C' if got else '#D8CECA'};")
            badge.setAlignment(Qt.AlignCenter)
            v.addWidget(badge)
            n = QLabel(a["name"])
            n.setAlignment(Qt.AlignCenter)
            n.setStyleSheet("font-size:12px;font-weight:bold;")
            v.addWidget(n)
            d = QLabel(a["desc"])
            d.setObjectName("Muted")
            d.setAlignment(Qt.AlignCenter)
            v.addWidget(d)
            b = btn("已领取" if claimed else (f"领取 {a['reward']} 金币" if got else "未点亮"))
            b.setEnabled(got and not claimed)
            b.clicked.connect(lambda _=False, aid=a["id"]: (self.core.claim(aid), self.refresh()))
            v.addWidget(b)
            g.addWidget(f, i // 3, i % 3)
        c.layout().addLayout(g)
        self.lay.addWidget(c)
        tip = label("徽章由连续打卡、连续专注、等级和解锁形象等行为自动点亮，无复杂任务链。", "Muted")
        self.lay.addWidget(tip)
        self.lay.addStretch(1)


class MiniGamePanel(QWidget):
    def __init__(self, core):
        super().__init__()
        self.core = core
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addWidget(label("休息一下 · 石头剪刀布", "Title"))
        c = card()
        cl = c.layout()
        cl.addWidget(section("赢了有少量金币奖励，随时可在设置里关闭"))
        self.result = QLabel("选一个出手吧")
        self.result.setAlignment(Qt.AlignCenter)
        self.result.setStyleSheet("font-size:17px;color:#C9554E;padding:12px;")
        cl.addWidget(self.result)
        row = QHBoxLayout()
        row.addStretch(1)
        for h in HANDS:
            b = btn(h, True)
            b.setFixedWidth(90)
            b.clicked.connect(lambda _=False, hand=h: self.play(hand))
            row.addWidget(b)
        row.addStretch(1)
        cl.addLayout(row)
        self.score = label("", "Muted")
        self.score.setAlignment(Qt.AlignCenter)
        cl.addWidget(self.score)
        root.addWidget(c)
        root.addStretch(1)
        self.win = self.lose = self.draw = 0
        self.update_score()

    def update_score(self):
        self.score.setText(f"胜 {self.win}　负 {self.lose}　平 {self.draw}")

    def play(self, hand: str):
        ai = random.choice(HANDS)
        if hand == ai:
            self.draw += 1
            text = f"你出{hand}，宠物出{ai} —— 平局~"
        elif BEATS[hand] == ai:
            self.win += 1
            self.core.minigame_result(True)
            self.core.effect.emit("", "star", "")
            text = f"你出{hand}，宠物出{ai} —— 你赢啦！+3 金币"
        else:
            self.lose += 1
            text = f"你出{hand}，宠物出{ai} —— 宠物赢了，再来一次？"
        self.result.setText(text)
        self.update_score()
