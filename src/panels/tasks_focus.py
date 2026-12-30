"""模块1 待办任务 / 模块2 番茄专注计时。"""
from __future__ import annotations

from datetime import datetime, timedelta

from PySide6.QtCore import QDateTime, QTime, Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateTimeEdit, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QProgressBar, QScrollArea, QVBoxLayout, QWidget,
)

from config import CATEGORIES, PRIORITIES
from models import Task
from sound import play_sound
from widgets import btn, card, hbox, label, section


# ============================================================ 待办任务
class TaskPanel(QWidget):
    def __init__(self, core):
        super().__init__()
        self.core = core
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        head = hbox(label("待办任务", "Title"), 12, label("只做今日待办与已完成，简单直接", "Muted"), stretch=True)
        root.addLayout(head)

        # --- 添加任务 ---
        add = card()
        add.layout().addWidget(section("添加任务"))
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self.title = QLineEdit()
        self.title.setPlaceholderText("任务名称，例如：完成高数作业")
        self.deadline = QDateTimeEdit()
        self.deadline.setCalendarPopup(True)
        self.deadline.setDisplayFormat("yyyy-MM-dd HH:mm")
        dt = QDateTime.currentDateTime()
        dt.setTime(QTime(21, 0))
        self.deadline.setDateTime(dt)
        self.prio = QComboBox()
        for k, (n, _) in PRIORITIES.items():
            self.prio.addItem(n, k)
        self.prio.setCurrentIndex(1)
        self.cat = QComboBox()
        for k, (n, _) in CATEGORIES.items():
            self.cat.addItem(n, k)
        for w, s in [(self.title, 3), (self.deadline, 2), (self.prio, 1), (self.cat, 1)]:
            row1.addWidget(w, s)
        add.layout().addLayout(row1)
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        self.repeat = QCheckBox("每日打卡（重复）")
        self.note = QLineEdit()
        self.note.setPlaceholderText("备注（选填）")
        addb = btn("添加任务", True)
        addb.clicked.connect(self.on_add)
        row2.addWidget(self.repeat)
        row2.addWidget(self.note, 1)
        row2.addWidget(addb)
        add.layout().addLayout(row2)
        root.addWidget(add)

        # --- 看板 ---
        board = card()
        bl = board.layout()
        bl.addWidget(section("看板"))
        self.tabs_lay = QHBoxLayout()
        self.tab_today = btn("今日待办")
        self.tab_done = btn("已完成")
        self.tab_today.clicked.connect(lambda: self.set_filter(False))
        self.tab_done.clicked.connect(lambda: self.set_filter(True))
        self.tabs_lay.addWidget(self.tab_today)
        self.tabs_lay.addWidget(self.tab_done)
        self.tabs_lay.addStretch(1)
        self.count = label("", "Muted")
        self.tabs_lay.addWidget(self.count)
        bl.addLayout(self.tabs_lay)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.list_host = QWidget()
        self.list_lay = QVBoxLayout(self.list_host)
        self.list_lay.setContentsMargins(2, 2, 2, 2)
        self.list_lay.setSpacing(7)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(self.list_host)
        bl.addWidget(self.scroll, 1)
        root.addWidget(board, 1)
        self.show_done = False
        core.tasks_changed.connect(self.refresh)
        self.refresh()

    def set_filter(self, done: bool):
        self.show_done = done
        self.refresh()

    def on_add(self):
        text = self.title.text().strip()
        if not text:
            self.core.toast.emit("先写个任务名称吧")
            return
        t = Task(
            title=text,
            deadline=self.deadline.dateTime().toString(Qt.ISODate)[:16],
            priority=self.prio.currentData(),
            category=self.cat.currentData(),
            repeat=self.repeat.isChecked(),
            note=self.note.text().strip(),
        )
        self.core.add_task(t)
        self.title.clear()
        self.note.clear()
        self.set_filter(False)

    def refresh(self):
        while self.list_lay.count() > 1:
            it = self.list_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        items = self.core.done_tasks() if self.show_done else self.core.today_tasks()
        # 优先级高 → 截止时间近
        order = {"high": 0, "mid": 1, "low": 2}
        items.sort(key=lambda t: (order.get(t.priority, 1), t.deadline or "9999"))
        self.count.setText(f"共 {len(items)} 项")
        self.tab_today.setProperty("active", not self.show_done)
        self.tab_done.setProperty("active", self.show_done)
        for w in (self.tab_today, self.tab_done):
            w.style().polish(w)
        if not items:
            empty = label("还没有完成的任务" if self.show_done else "这里空空的，享受轻松的一刻吧", "Muted")
            empty.setAlignment(Qt.AlignCenter)
            self.list_lay.insertWidget(0, empty)
        else:
            for t in items:
                self.list_lay.insertWidget(self.list_lay.count() - 1, self._row(t))

    def _row(self, t: Task) -> QWidget:
        f = QFrame()
        f.setObjectName("Card")
        f.setStyleSheet("QFrame#Card{background:#FFFDF8;border:1px solid #EFE0C9;border-radius:11px;}")
        h = QHBoxLayout(f)
        h.setContentsMargins(12, 8, 12, 8)
        h.setSpacing(10)
        done = t.is_done()
        check = btn("✓" if done else "")
        check.setFixedSize(26, 26)
        check.setEnabled(not done)
        check.clicked.connect(lambda: self.core.complete_task(t.id))
        h.addWidget(check)
        col = QVBoxLayout()
        col.setSpacing(2)
        title = QLabel(t.title)
        title.setFont(QFont("Microsoft YaHei", 10, QFont.Bold if not done else QFont.Normal))
        if done:
            title.setStyleSheet("color:#A99A8E;text-decoration:line-through;")
        col.addWidget(title)
        meta = QHBoxLayout()
        meta.setSpacing(6)
        pn, pc = PRIORITIES.get(t.priority, PRIORITIES["mid"])
        cn, cc = CATEGORIES.get(t.category, CATEGORIES["study"])
        for text, color in [(pn, pc), (cn, cc)]:
            tag = QLabel(f"  {text}  ")
            tag.setStyleSheet(f"background:{color}33;color:{color};border-radius:6px;font-size:10px;padding:2px;")
            meta.addWidget(tag)
        dtext = ""
        if t.deadline:
            try:
                dt = datetime.fromisoformat(t.deadline)
                dtext = "每日 " + dt.strftime("%H:%M") if t.repeat else dt.strftime("%m-%d %H:%M")
                if not done and dt < datetime.now():
                    dtext += " · 已逾期"
            except ValueError:
                pass
        dl = QLabel(dtext + ("　" + t.note if t.note else ""))
        dl.setObjectName("Muted")
        if "逾期" in dtext:
            dl.setStyleSheet("color:#C9554E;font-size:11px;")
        meta.addWidget(dl)
        meta.addStretch(1)
        col.addLayout(meta)
        h.addLayout(col, 1)
        if not done:
            b1 = btn("延后")
            b1.clicked.connect(lambda: self.core.postpone_task(t.id))
            h.addWidget(b1)
        b2 = btn("删除")
        b2.clicked.connect(lambda: self.core.delete_task(t.id))
        h.addWidget(b2)
        return f


# ============================================================ 番茄专注
class FocusPanel(QWidget):
    def __init__(self, core):
        super().__init__()
        self.core = core
        self.mode = "focus"          # focus / rest
        self.running = False
        self.remaining = 25 * 60
        self.total = 25 * 60
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addWidget(label("番茄专注", "Title"))

        c = card()
        cl = c.layout()
        cl.addWidget(section("计时模式"))
        self.mode_box = QComboBox()
        self.mode_box.addItem("标准番茄（25 分钟专注 + 5 分钟休息）", "standard")
        self.mode_box.addItem("自定义时长", "custom")
        self.mode_box.currentIndexChanged.connect(self.on_mode)
        cl.addWidget(self.mode_box)
        custom = QHBoxLayout()
        self.focus_min = QLabel("专注分钟")
        self.focus_spin = QComboBox()
        for m in (5, 10, 15, 20, 25, 30, 45, 60):
            self.focus_spin.addItem(str(m), m)
        self.focus_spin.setCurrentIndex(4)
        self.rest_min = QLabel("休息分钟")
        self.rest_spin = QComboBox()
        for m in (3, 5, 10, 15):
            self.rest_spin.addItem(str(m), m)
        self.rest_spin.setCurrentIndex(1)
        for w in (self.focus_min, self.focus_spin, self.rest_min, self.rest_spin):
            custom.addWidget(w)
        custom.addStretch(1)
        self.custom_host = QWidget()
        self.custom_host.setLayout(custom)
        cl.addWidget(self.custom_host)
        self.custom_host.setVisible(False)
        root.addWidget(c)

        c2 = card()
        l = c2.layout()
        l.setSpacing(10)
        self.state_lbl = label("准备开始，宠物会安静陪着你", "Muted")
        self.state_lbl.setAlignment(Qt.AlignCenter)
        l.addWidget(self.state_lbl)
        self.time_lbl = QLabel("25:00")
        self.time_lbl.setAlignment(Qt.AlignCenter)
        self.time_lbl.setStyleSheet("font-size:52px;font-weight:bold;color:#C9554E;")
        l.addWidget(self.time_lbl)
        self.bar = QProgressBar()
        self.bar.setValue(0)
        self.bar.setFormat("")
        l.addWidget(self.bar)
        brow = QHBoxLayout()
        brow.addStretch(1)
        self.start_btn = btn("开始专注", True)
        self.start_btn.clicked.connect(self.toggle)
        self.reset_btn = btn("重置")
        self.reset_btn.clicked.connect(self.reset)
        self.rest_btn = btn("进入休息")
        self.rest_btn.clicked.connect(self.start_rest)
        for b in (self.start_btn, self.reset_btn, self.rest_btn):
            brow.addWidget(b)
        brow.addStretch(1)
        l.addLayout(brow)
        self.today_lbl = label("", "Muted")
        self.today_lbl.setAlignment(Qt.AlignCenter)
        l.addWidget(self.today_lbl)
        root.addWidget(c2, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)
        core.stats_changed.connect(self.update_today)
        self.update_today()

    def on_mode(self, _index=None):
        custom = self.mode_box.currentData() == "custom"
        self.custom_host.setVisible(custom)
        if not self.running:
            self.reset()

    def focus_seconds(self) -> int:
        return (self.focus_spin.currentData() if self.mode_box.currentData() == "custom" else 25) * 60

    def rest_seconds(self) -> int:
        return (self.rest_spin.currentData() if self.mode_box.currentData() == "custom" else 5) * 60

    def reset(self):
        self.timer.stop()
        self.running = False
        self.mode = "focus"
        self.core.set_quiet(False)
        self.total = self.focus_seconds()
        self.remaining = self.total
        self.start_btn.setText("开始专注")
        self.state_lbl.setText("准备开始，宠物会安静陪着你")
        self.render()

    def toggle(self):
        if self.running:
            self.timer.stop()
            self.running = False
            self.core.set_quiet(False)
            self.start_btn.setText("继续")
            self.state_lbl.setText("已暂停")
        else:
            if self.remaining <= 0:
                self.reset()
            self.timer.start()
            self.running = True
            self.core.set_quiet(self.mode == "focus")
            self.start_btn.setText("暂停")
            self.state_lbl.setText("专注中，宠物安静陪伴…" if self.mode == "focus" else "休息中，起身喝水、远眺一下吧")
        self.render()

    def start_rest(self):
        self.timer.stop()
        self.running = False
        self.core.set_quiet(False)
        self.mode = "rest"
        self.total = self.rest_seconds()
        self.remaining = self.total
        self.start_btn.setText("开始休息")
        self.state_lbl.setText("休息时段")
        self.toggle()

    def tick(self):
        self.remaining -= 1
        if self.remaining <= 0:
            self.finish()
            return
        self.render()

    def finish(self):
        self.timer.stop()
        self.running = False
        self.core.set_quiet(False)
        if self.mode == "focus":
            play_sound("celebrate", self.core.settings.sound)
            self.core.focus_finished(round(self.total / 60))
            self.start_rest()
            self.core.toast.emit("专注结束！奖励已发放，休息一下吧")
        else:
            play_sound("notify", self.core.settings.sound)
            self.core.bubble.emit("", "休息好啦，继续加油~")
            self.reset()
        self.update_today()

    def render(self):
        m, s = divmod(max(0, self.remaining), 60)
        self.time_lbl.setText(f"{m:02d}:{s:02d}")
        self.bar.setValue(round(100 * (1 - self.remaining / max(1, self.total))))

    def update_today(self):
        self.today_lbl.setText(f"今日专注 {self.core.stat_today('focus')} 分钟 · "
                               f"完成 {self.core.stat_today('focus_sessions')} 次")
