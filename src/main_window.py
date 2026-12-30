"""独立主面板窗口 + 系统托盘 + 提醒/轻提示调度。"""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QFont
from PySide6.QtWidgets import (
    QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QMenu, QStackedWidget,
    QSystemTrayIcon, QVBoxLayout, QWidget, QApplication,
)

from config import APP_NAME, AUTOSAVE_MS, ICON_DIR, SPECIES
from dialogs import ReminderPopup
from panels import (
    AchievementPanel, BagPanel, FocusPanel, MiniGamePanel, NotesPanel,
    SettingsPanel, StatsPanel, TaskPanel,
)
from widgets import APP_QSS, PetBadge, btn, label

NAV = [
    ("tasks", "待办任务"), ("focus", "番茄专注"), ("notes", "轻量便签"),
    ("stats", "统计面板"), ("bag", "宠物背包"), ("achievements", "成就徽章"),
    ("minigame", "小游戏"), ("settings", "设置"),
]


def app_icon() -> QIcon:
    p = ICON_DIR / "app.ico"
    if p.exists():
        return QIcon(str(p))
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    q = QPainter(pm)
    q.setRenderHint(QPainter.Antialiasing, True)
    # 回退图标：羊如意的白绒圆脸 + 鎏金弯角 + 朱红璎珞
    q.setPen(QPen(QColor("#A9742C"), 4))
    q.setBrush(Qt.NoBrush)
    q.drawArc(4, 10, 22, 26, 20 * 16, 150 * 16)
    q.drawArc(38, 10, 22, 26, 10 * 16, 150 * 16)
    q.setBrush(QColor("#FFFDF8"))
    q.setPen(QColor("#9B8C86"))
    q.drawEllipse(10, 22, 44, 34)
    q.setBrush(QColor("#F6B7BE"))
    q.setPen(Qt.NoPen)
    q.drawEllipse(14, 40, 9, 5)
    q.drawEllipse(41, 40, 9, 5)
    q.setBrush(QColor("#3B2E30"))
    q.drawEllipse(22, 33, 6, 8)
    q.drawEllipse(36, 33, 6, 8)
    q.setBrush(QColor("#FFFFFF"))
    q.drawEllipse(23, 34, 2, 2)
    q.drawEllipse(37, 34, 2, 2)
    q.setBrush(QColor("#3EBB8E"))
    q.setPen(QPen(QColor("#D9A44E"), 2))
    q.drawEllipse(28, 51, 8, 8)
    q.end()
    return QIcon(pm)


class MainWindow(QWidget):
    def __init__(self, core, pet_manager, on_exit=None, on_first_run=None):
        super().__init__()
        self.core = core
        self.pm = pet_manager
        self.on_exit = on_exit
        self.on_first_run_cb = on_first_run
        self.setWindowTitle(APP_NAME)
        self.setObjectName("Root")
        self.setMinimumSize(880, 600)
        self.resize(960, 660)
        self.setWindowIcon(app_icon())
        self.setStyleSheet(APP_QSS)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        side = QFrame()
        side.setFixedWidth(178)
        side.setStyleSheet("background:#FFF7EA;border-right:1px solid #EEDCC0;")
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 20, 12, 16)
        sl.setSpacing(4)
        logo = QLabel(APP_NAME)
        logo.setStyleSheet("font-size:16px;font-weight:bold;color:#A9742C;")
        sl.addWidget(logo)
        sl.addWidget(label("十二生肖 · 陪你慢慢把事做完", "Muted"))
        sl.addSpacing(10)
        sl.addWidget(PetBadge(core), 0, Qt.AlignHCenter)
        sl.addSpacing(12)
        self.nav_buttons: dict[str, QWidget] = {}
        for key, text in NAV:
            b = btn(text)
            b.setObjectName("Nav")
            b.clicked.connect(lambda _=False, k=key: self.open_panel(k))
            sl.addWidget(b)
            self.nav_buttons[key] = b
        sl.addStretch(1)
        self.foot = label("", "Muted")
        self.foot.setWordWrap(True)
        sl.addWidget(self.foot)
        root.addWidget(side)

        self.stack = QStackedWidget()
        self.pages: dict[str, QWidget] = {}
        self.pages["tasks"] = TaskPanel(core)
        self.pages["focus"] = FocusPanel(core)
        self.pages["notes"] = NotesPanel(core)
        self.pages["stats"] = StatsPanel(core)
        self.pages["bag"] = BagPanel(core, pet_manager)
        self.pages["settings"] = SettingsPanel(core, self.open_panel, self.on_first_run_cb)
        self.pages["achievements"] = AchievementPanel(core)
        self.pages["minigame"] = MiniGamePanel(core)
        for key, _ in NAV:
            self.stack.addWidget(self.pages[key])
        root.addWidget(self.stack, 1)

        self.toast_lbl = QLabel(self)
        self.toast_lbl.setStyleSheet(
            "background:#4B3A32;color:#FFF5E2;border:1px solid #C99A4E;"
            "border-radius:12px;padding:9px 18px;font-size:12px;")
        self.toast_lbl.hide()
        self.popups: list[ReminderPopup] = []

        # 托盘
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(APP_NAME)
        menu = QMenu()
        a_show = QAction("打开主面板", self)
        a_show.triggered.connect(self.show_normal)
        a_pets = QAction("显示/隐藏宠物", self)
        a_pets.triggered.connect(self.toggle_pets)
        a_quit = QAction("退出", self)
        a_quit.triggered.connect(self.quit_app)
        menu.addAction(a_show)
        menu.addAction(a_pets)
        menu.addSeparator()
        menu.addAction(a_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.show_normal()
                                    if reason == QSystemTrayIcon.DoubleClick else None)
        self.tray.show()
        self._pets_shown = True

        # 定时：提醒检查 + 自动落盘
        self.remind_timer = QTimer(self)
        self.remind_timer.timeout.connect(core.check_reminders)
        self.remind_timer.start(20000)
        self.save_timer = QTimer(self)
        self.save_timer.timeout.connect(core.save)
        self.save_timer.start(AUTOSAVE_MS)

        core.toast.connect(self.show_toast)
        core.remind.connect(self.show_reminder)
        core.settings_changed.connect(self.apply_nav)
        core.pets_changed.connect(self.update_foot)
        self.apply_nav()
        self.update_foot()
        self.open_panel("tasks")

    # ---------------------------------------------------------- 导航
    def open_panel(self, key: str):
        if key not in self.pages:
            return
        if key == "notes" and not self.core.settings.notes_enabled:
            self.show_toast("便签模块已在设置里关闭")
            return
        if key == "minigame" and not self.core.settings.minigame_enabled:
            self.show_toast("小游戏已在设置里关闭")
            return
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        # 轻淡入：页面切换有过渡感，不打断操作
        eff = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setDuration(180)
        anim.setStartValue(0.72)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(lambda: page.setGraphicsEffect(None))
        self._page_anim = anim          # 持有引用，避免被 GC
        anim.start()
        for k, b in self.nav_buttons.items():
            b.setProperty("active", "true" if k == key else "false")
            b.style().unpolish(b)      # Qt 动态属性选择器需 unpolish+polish 才可靠刷新
            b.style().polish(b)
        self.show_normal()

    def apply_nav(self, *_):
        self.nav_buttons["notes"].setVisible(self.core.settings.notes_enabled)
        self.nav_buttons["minigame"].setVisible(self.core.settings.minigame_enabled)

    def update_foot(self, *_):
        p = self.core.pets[0] if self.core.pets else None
        if p:
            self.foot.setText(f"{p.name} · {SPECIES[p.species]['short']}  Lv.{p.level}\n"
                              f"金币 {self.core.storage.state.wallet}　好感 {p.affection}")
        else:
            self.foot.setText("还没有宠物")

    # ---------------------------------------------------------- 提示
    def show_toast(self, text: str):
        self.toast_lbl.setText(text)
        self.toast_lbl.adjustSize()
        self.toast_lbl.move((self.width() - self.toast_lbl.width()) // 2, self.height() - 70)
        self.toast_lbl.show()
        self.toast_lbl.raise_()
        QTimer.singleShot(2600, self.toast_lbl.hide)

    def show_reminder(self, text: str):
        pop = ReminderPopup(text, self.core.settings.sound)
        self.popups.append(pop)
        pop.show()

    # ---------------------------------------------------------- 托盘
    def show_normal(self):
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.raise_()
        self.activateWindow()

    def toggle_pets(self):
        self._pets_shown = not self._pets_shown
        if self._pets_shown:
            self.pm.show_all()
            self.show_toast("宠物已显示")
        else:
            self.pm.hide_all()
            self.show_toast("宠物已隐藏，可从托盘恢复")

    def quit_app(self):
        self.core.save()
        self.tray.hide()
        if self.on_exit:
            self.on_exit()
        QApplication.quit()

    def closeEvent(self, e):
        # 关闭主面板 = 最小化到托盘，宠物继续在桌面陪伴
        e.ignore()
        self.hide()
        self.tray.showMessage(APP_NAME, "已最小化到托盘，宠物还在桌面上陪你", QSystemTrayIcon.Information, 2500)
