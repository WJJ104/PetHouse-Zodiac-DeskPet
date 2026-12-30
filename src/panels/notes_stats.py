"""模块3 轻量便签 / 模块4 统计面板。"""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QScrollArea,
    QVBoxLayout, QWidget,
)

from widgets import ProgressRing, StatCard, WeekChart, btn, card, hbox, label, section


class NotesPanel(QWidget):
    def __init__(self, core):
        super().__init__()
        self.core = core
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(600)
        self._pending: dict[str, QPlainTextEdit] = {}
        self.save_timer.timeout.connect(self.flush)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        head = hbox(label("轻量便签", "Title"), 12, label("临时记要点，随手就写", "Muted"), stretch=True)
        addb = btn("新建便签", True)
        addb.clicked.connect(self.add)
        head.addWidget(addb)
        root.addLayout(head)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.host = QWidget()
        self.grid_lay = QVBoxLayout(self.host)
        self.grid_lay.setContentsMargins(2, 2, 2, 2)
        self.grid_lay.setSpacing(10)
        self.grid_lay.addStretch(1)
        self.scroll.setWidget(self.host)
        root.addWidget(self.scroll, 1)
        self.refresh()

    def add(self):
        self.core.add_note()
        self.refresh()

    def flush(self):
        for nid, edit in list(self._pending.items()):
            self.core.update_note(nid, edit.toPlainText())
        self._pending.clear()

    def refresh(self):
        while self.grid_lay.count() > 1:
            it = self.grid_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not self.core.notes:
            e = label("还没有便签，点右上角新建一个", "Muted")
            e.setAlignment(Qt.AlignCenter)
            self.grid_lay.insertWidget(0, e)
        for n in self.core.notes:
            f = QFrame()
            f.setObjectName("Card")
            l = QVBoxLayout(f)
            l.setContentsMargins(12, 10, 12, 10)
            edit = QPlainTextEdit(n.text)
            edit.setMinimumHeight(72)
            edit.setMaximumHeight(140)
            edit.setStyleSheet("background:#FFFDF8;border:none;font-size:12px;")
            edit.textChanged.connect(lambda nid=n.id, e=edit: self.mark(nid, e))
            l.addWidget(edit)
            row = QHBoxLayout()
            row.addWidget(label("自动保存", "Muted"))
            row.addStretch(1)
            d = btn("删除")
            d.clicked.connect(lambda _=False, nid=n.id: (self.core.delete_note(nid), self.refresh()))
            row.addWidget(d)
            l.addLayout(row)
            self.grid_lay.insertWidget(self.grid_lay.count() - 1, f)

    def mark(self, nid: str, edit: QPlainTextEdit):
        self._pending[nid] = edit
        self.save_timer.start()


class StatsPanel(QWidget):
    def __init__(self, core):
        super().__init__()
        self.core = core
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addWidget(label("统计面板", "Title"))
        grid = QHBoxLayout()
        grid.setSpacing(12)
        self.c_task = StatCard("今日完成任务数", "0", "#C9554E")
        self.c_focus = StatCard("今日专注时长（分钟）", "0", "#C99A4E")
        self.c_level = StatCard("宠物等级", "1", "#E8A75C")
        self.c_aff = StatCard("好感度", "0", "#8FCB9B")
        for c in (self.c_task, self.c_focus, self.c_level, self.c_aff):
            grid.addWidget(c)
        self.ring = ProgressRing("今日专注目标")
        grid.addWidget(self.ring)
        root.addLayout(grid)
        c = card()
        cl = c.layout()
        head = hbox(section("近 7 天趋势"), stretch=True)
        self.metric = QComboBox()
        self.metric.addItem("完成任务数", "tasks")
        self.metric.addItem("专注时长（分钟）", "focus")
        self.metric.currentIndexChanged.connect(self.refresh)
        head.addWidget(self.metric)
        cl.addLayout(head)
        self.chart = WeekChart()
        cl.addWidget(self.chart, 1)
        root.addWidget(c, 1)
        core.stats_changed.connect(self.refresh)
        core.pets_changed.connect(self.refresh)
        self.refresh()

    def refresh(self, *_):
        self.c_task.set_value(str(self.core.stat_today("tasks")))
        self.c_focus.set_value(str(self.core.stat_today("focus")))
        pets = self.core.pets
        self.c_level.set_value(str(max((p.level for p in pets), default=1)))
        self.c_aff.set_value(str(max((p.affection for p in pets), default=0)))
        self.ring.set_value(self.core.stat_today("focus") / 100.0)  # 4 个标准番茄 = 100 分钟
        key = self.metric.currentData()
        self.chart.color = "#C9554E" if key == "tasks" else "#C99A4E"
        self.chart.set_data(self.core.week_series(key))
