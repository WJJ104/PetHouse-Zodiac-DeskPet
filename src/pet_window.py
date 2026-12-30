"""透明无边框悬浮宠物窗口：自动游走、状态动画、粒子特效、鼠标交互。"""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QCursor, QFont, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QApplication, QMenu, QWidget

from config import STATE_HAPPY, STATE_IDLE, STATE_LOW, STATE_SLEEPY, STATE_SPEED, TICK_MS, ZODIAC_VARIANTS
from particles import ParticleSystem
from pet_renderer import Pose, draw_pet, zodiac_style


def desktop_rect() -> QRect:
    """所有屏幕的联合区域；多屏时使用完整 geometry 联合（可停在屏幕衔接边框上）。"""
    screens = QGuiApplication.screens()
    if not screens:
        return QRect(0, 0, 1920, 1080)
    r = screens[0].availableGeometry()
    if len(screens) > 1:
        for s in screens:
            r = r.united(s.geometry())
    return r


class PetWindow(QWidget):
    """每只宠物一个独立透明窗口，窗口整体移动实现桌面游走。"""

    open_panel = Signal(str)
    request_hide = Signal(str)

    BASE = 140          # 宠物矢量绘制基准尺寸
    W_EXTRA = 70        # 粒子/气泡留白（左右）
    H_EXTRA = 90        # 上下留白

    def __init__(self, core, pet, actions: dict | None = None):
        super().__init__()
        self.core = core
        self.pid = pet.id
        self.actions = actions or {}
        self.particles = ParticleSystem()
        self.setWindowTitle("打卡小宠屋 · 桌面宠物")
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setMouseTracking(True)
        self.setContextMenuPolicy(Qt.DefaultContextMenu)
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.setWindowFlag(Qt.Tool, True)          # 不出现在任务栏
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        self._scale = 1.0
        self._drag = False
        self._moved = False
        self._press_gpos = QPoint()
        self._press_offset = QPoint()
        self._click_timer = None
        self._bubble = ""
        self._bubble_until = datetime.min
        self._fade = 0.0                          # 切换形象淡入
        self._t = 0.0
        self._blink_clock = random.uniform(1, 4)
        self._blink = 0.0
        self._step = 0.0
        self._dir = random.uniform(0, math.pi * 2)
        self._walk_left = random.uniform(1.5, 4)
        self._pause_left = 0.0
        self._follow_budget = 0.0
        self._cursor_near = False
        self._tilt = 0.0
        self._bubble_clock = random.uniform(6, 14)
        self._special_clock = 0.0                # 专属粒子低频触发计时
        self._moving = False
        self._sleeping = False
        self._state = STATE_IDLE

        self.apply_settings(initial=True)
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self._tick)
        self.timer.start(TICK_MS)

        core.celebrate.connect(self._on_celebrate)
        core.effect.connect(self._on_effect)
        core.bubble.connect(self._on_bubble)

    # ------------------------------------------------------------ 配置
    @property
    def pet(self):
        return self.core.pet(self.pid)

    def apply_settings(self, initial: bool = False):
        s = self.core.settings
        self._scale = s.pet_scale
        w = int(self.BASE * self._scale + self.W_EXTRA)
        h = int(self.BASE * self._scale + self.H_EXTRA)
        old = self.geometry()
        self.setFixedSize(w, h)
        self.particles.enabled = s.effects
        self.particles.brightness = s.effect_brightness
        self.setWindowOpacity(s.opacity)
        want_top = bool(s.always_on_top)
        if bool(self.windowFlags() & Qt.WindowStaysOnTopHint) != want_top:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, want_top)
        p = self.pet
        if p:
            if initial:
                if p.x < 0 or p.y < 0 or not self._in_desktop(p.x, p.y):
                    d = desktop_rect()
                    p.x = d.left() + max(0, d.width() // 2 - w // 2)
                    p.y = d.top() + max(0, d.height() - h - 120)
                self.move(p.x, p.y)
            else:
                self.move(old.x(), old.y())
                self._clamp()
        if initial and not self.isVisible():
            self.show()

    def _in_desktop(self, x: int, y: int) -> bool:
        d = desktop_rect()
        return d.left() - 40 <= x <= d.right() and d.top() - 40 <= y <= d.bottom()

    def _clamp(self):
        d = desktop_rect()
        w, h = self.width(), self.height()
        # 单屏时用可视工作区，避免压住任务栏；多屏时允许停在衔接边框
        x = max(d.left(), min(self.x(), d.right() - w))
        y = max(d.top(), min(self.y(), d.bottom() - h))
        self.move(x, y)
        p = self.pet
        if p:
            p.x, p.y = x, y

    def fade_in(self):
        self._fade = 0.0
        cx, cy = self.width() / 2, self.height() / 2
        self.particles.emit("sparkle", 10, cx, cy, 32)
        self.particles.emit("halo", 2, cx, cy, 0)      # 切换形象：金色祥云光环扩散
        self.say("新形象，喜欢吗？", 2.5)

    # ------------------------------------------------------------ 形象专属特效
    def _special_style(self):
        """12 生肖每款自带专属粒子与触发时机（走动/开心/休息/完成任务/摸头/庆祝）。"""
        p = self.pet
        if p and p.species in ZODIAC_VARIANTS:
            return zodiac_style(p.species)
        return None

    def special_emit(self, trigger: str, count: int | None = None):
        st = self._special_style()
        if not st or st.get("trigger") != trigger or not self.particles.enabled:
            return
        if self.core.quiet and trigger != "rest":
            return                        # 专注期间不打扰
        kind = st["effect"]
        cx, cy = self.width() / 2, self.height() / 2
        if trigger == "walk":
            # 身后飘出：按当前朝向反方向偏移
            off = -20 if math.cos(self._dir) >= 0 else 20
            self.particles.emit(kind, count or 1, cx + off, cy + 10, 9)
        elif trigger == "rest":
            self.particles.emit(kind, count or 2, cx, cy - 4, 18)
        else:
            self.particles.emit(kind, count or 10, cx, cy - 12, 32)

    # ------------------------------------------------------------ 状态/气泡
    def say(self, text: str, seconds: float = 2.6):
        if not text:
            return
        self._bubble = text
        self._bubble_until = datetime.now() + timedelta(seconds=seconds)

    def _on_celebrate(self, pid: str, reason: str):
        if pid not in ("", self.pid):
            return
        if reason == "switch":
            self.fade_in()
        elif reason in ("task", "focus", "feed", "toy", "new"):
            cx, cy = self.width() / 2, self.height() / 2
            self.particles.emit("heart", 6, cx, cy - 10, 30)
            self.particles.emit("star", 6, cx, cy, 34)
            # 完成任务 / 专注结束是「大喜事」：扩散金环 + 金币雨，比投喂更隆重
            if reason in ("task", "focus"):
                self.particles.emit("halo", 2, cx, cy, 0)
                self.particles.emit("coin", 6 if reason == "task" else 4, cx, cy - 12, 26)
            elif reason == "new":
                self.particles.emit("halo", 1, cx, cy, 0)
            self.special_emit("happy", 8)
            self.special_emit("celebrate", 12)
            if reason == "task":
                self.special_emit("task", 12)

    def _on_effect(self, pid: str, kind: str, text: str):
        if pid not in ("", self.pid):
            return
        cx, cy = self.width() / 2, self.height() / 2
        counts = {"heart": 12, "star": 14, "sparkle": 10, "drop": 5, "zzz": 4, "glow": 4}
        self.particles.emit(kind, counts.get(kind, 8), cx, cy - 12, 30)
        if kind == "star" and not text:
            self.particles.emit("halo", 1, cx, cy, 0)   # 升级：一圈金光
        if kind == "heart" and not text:
            self.particles.emit("coin", 3, cx, cy - 6, 20)
        if kind in ("heart", "star"):
            self.special_emit("task", 10)
            self.special_emit("celebrate", 10)
            self.special_emit("happy", 8)
        self.say(text)

    def _on_bubble(self, pid: str, text: str):
        if pid in ("", self.pid):
            self.say(text, 3.5)

    # ------------------------------------------------------------ 主循环
    def _tick(self):
        dt = TICK_MS / 1000.0
        self._t += dt
        p = self.pet
        if not p:
            return
        s = self.core.settings
        state = self.core.pet_state(self.pid)
        self._state = state
        quiet = self.core.quiet
        st = self._special_style()
        hour = datetime.now().hour

        # 眨眼
        self._blink_clock -= dt
        if self._blink_clock <= 0:
            self._blink = 0.16
            self._blink_clock = random.uniform(2.2, 5.5)
        self._blink = max(0.0, self._blink - dt)
        blink_amount = 1.0 if self._blink > 0 else 0.0

        # 光标朝向 + 有限度跟随
        center = QPoint(self.x() + self.width() // 2, self.y() + self.height() // 2)
        cur = QCursor.pos()
        dx, dy = cur.x() - center.x(), cur.y() - center.y()
        dist = math.hypot(dx, dy)
        curious = bool(st and st.get("curious"))   # 机灵/黏人款更容易被鼠标吸引
        near = dist < 150 * self._scale * (1.25 if curious else 1.0)
        if near and not self._cursor_near:
            self._follow_budget = 46 * self._scale * (1.7 if curious else 1.0)
        self._cursor_near = near
        self._tilt += ((max(-1, min(1, dx / 110)) - self._tilt) * min(1, dt * 4))

        # 自动游走
        self._moving = False
        allowed = s.auto_wander and p.wanders and not self._drag
        if allowed:
            factor = st["speed"] if st else 1.0
            if st and st.get("night", 1.0) != 1.0 and (hour >= 23 or hour < 6):
                factor *= st["night"]        # 祥龙等夜间更灵动的生肖
            speed = STATE_SPEED[state] * s.move_speed * factor * (0.28 if quiet else 1.0)
            if self._pause_left > 0:
                self._pause_left -= dt
                if state == STATE_SLEEPY and self._pause_left > 0.6:
                    self._sleeping = True
                else:
                    self._sleeping = False
            else:
                self._sleeping = False
                self._walk_left -= dt
                self._moving = True
                self._step += dt * (7 if state == STATE_HAPPY else 4.5)
                vx, vy = math.cos(self._dir), math.sin(self._dir) * 0.45
                # 鼠标靠近：朝光标挪一小段，跟随预算耗尽后不再追
                if near and self._follow_budget > 0 and dist > 45:
                    vx, vy = dx / dist, dy / dist
                    sp = min(speed * 0.9, 22) * dt
                    self._follow_budget -= sp
                else:
                    sp = speed * dt
                self.move(self.x() + vx * sp, self.y() + vy * sp)
                self._clamp()
                if self._walk_left <= 0:
                    self._moving = False
                    ranges = {
                        STATE_HAPPY: (2.0, 4.0, 0.3, 0.8),
                        STATE_IDLE: (2.0, 5.0, 1.0, 3.0),
                        STATE_SLEEPY: (0.8, 1.8, 2.5, 5.5),
                        STATE_LOW: (1.2, 2.5, 3.0, 6.0),
                    }[state]
                    self._walk_left = random.uniform(*ranges[:2])
                    self._pause_left = random.uniform(*ranges[2:])
                    self._dir = self._pick_dir()
        else:
            self._sleeping = state == STATE_SLEEPY

        # 随机温柔气泡
        self._bubble_clock -= dt
        if self._bubble_clock <= 0:
            self._bubble_clock = random.uniform(14, 26)
            if not quiet and random.random() < 0.6:
                self.say(self.core.random_bubble(self.pid), 3.0)
        if datetime.now() > self._bubble_until:
            self._bubble = ""

        # 形象专属粒子（低频，按走动/开心/休息时机触发）
        self._special_clock += dt
        if self._special_clock > 0.7:
            self._special_clock = 0.0
            if not quiet and self._moving and state != STATE_LOW:
                self.special_emit("walk")     # 低落时不撒欢，只留淡淡灰水滴
            if state == STATE_HAPPY:
                self.special_emit("happy", 3)
            if state == STATE_SLEEPY or self._sleeping or self._pause_left > 0 or quiet:
                self.special_emit("rest", 2)

        # 环境粒子（专注中降频）
        if not quiet or random.random() < 0.25:
            self.particles.ambient(state, self.width() / 2, self.height() / 2 - 10, dt if not quiet else dt * .25)
        self.particles.update(dt)
        if self._fade < 1.0:
            self._fade = min(1.0, self._fade + dt * 2.2)
        self.update()

    def _pick_dir(self) -> float:
        # 偏好水平移动，轻微上下浮动，避免长时间贴边
        d = desktop_rect()
        bias = 0.0
        if self.x() < d.left() + 120:
            bias = 0.0
        elif self.x() > d.right() - self.width() - 120:
            bias = math.pi
        if bias and random.random() < 0.75:
            return bias + random.uniform(-0.6, 0.6)
        return random.choice([random.uniform(-0.55, 0.55),
                              math.pi + random.uniform(-0.55, 0.55),
                              random.uniform(0, math.pi * 2)])

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        self.particles.draw(p)
        pet = self.pet
        if not pet:
            return
        size = self.BASE * self._scale
        cx, cy = self.width() / 2, self.height() / 2 + 6 * self._scale
        facing = -1 if (math.cos(self._dir) < -0.2 or self._tilt < -0.35) else 1
        pose = Pose(
            t=self._t, state=self._state,
            blink=1.0 if self._blink > 0 else 0.0,
            breathe=math.sin(self._t * (1.1 if self._state != STATE_HAPPY else 2.4)),
            step=self._step, moving=self._moving, facing=facing,
            tilt=self._tilt, alpha=self._fade,
            sleeping=self._sleeping,
            playing=datetime.now() < self.core.play_until.get(self.pid, datetime.min),
            toy="wreath" if "wreath" in self.core.storage.state.owned_toys else "ball",
        )
        p.save()
        p.translate(cx - size / 2, cy - size / 2)
        draw_pet(p, pet.species, pose, size, pet.equipped, pet.mat)
        p.restore()
        self._draw_bubble(p, cx, cy - size * .62)

    def _draw_bubble(self, p: QPainter, cx: float, top: float):
        if not self._bubble:
            return
        f = QFont("Microsoft YaHei", 9)
        p.setFont(f)
        from PySide6.QtGui import QFontMetrics
        fm = QFontMetrics(f)
        tw = fm.horizontalAdvance(self._bubble)
        w, h = tw + 22, 26
        x, y = cx - w / 2, top - h - 6
        p.setBrush(QColor(255, 252, 244, 240))
        p.setPen(QPen(QColor("#E8CE9F"), 1.2))
        p.drawRoundedRect(QRectF(x, y, w, h), 10, 10)
        p.setBrush(QColor(255, 252, 244, 240))
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(cx - 5, y + h - 4, 10, 6))
        p.setPen(QColor("#4B3A32"))
        p.drawText(QRectF(x, y, w, h - 1), Qt.AlignCenter, self._bubble)

    # ------------------------------------------------------------ 交互
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = True
            self._moved = False
            self._press_gpos = e.globalPosition().toPoint()
            self._press_offset = self._press_gpos - self.pos()
            e.accept()

    def mouseMoveEvent(self, e):
        if self._drag and (e.buttons() & Qt.LeftButton):
            g = e.globalPosition().toPoint()
            if (g - self._press_gpos).manhattanLength() > 5:
                self._moved = True
            if self._moved:
                self.move(g - self._press_offset)
                self._clamp()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self._drag = False
        if self._moved:
            if self.pet:
                self.core.save()
            return
        # 延迟单击，避免与双击投喂冲突
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.timeout.connect(self._pat)
        self._click_timer.start(QApplication.styleHints().mouseDoubleClickInterval() + 40)

    def _pat(self):
        self.core.pat(self.pid)
        self.particles.emit("heart", 8, self.width() / 2, self.height() / 2 - 20, 22)
        self.special_emit("pat", 10)

    def mouseDoubleClickEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if self._click_timer and self._click_timer.isActive():
            self._click_timer.stop()
        self.core.feed(self.pid)

    def contextMenuEvent(self, e):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu{background:#FFFCF7;border:1px solid #EFE0C9;border-radius:10px;padding:6px;}"
            "QMenu::item{padding:6px 22px;border-radius:6px;color:#4B3A32;}"
            "QMenu::item:selected{background:#FBEED7;color:#A83F3C;}"
        )
        for label, key in [("任务面板", "tasks"), ("番茄钟", "focus"), ("宠物背包", "bag"),
                           ("统计面板", "stats"), ("设置", "settings")]:
            a = QAction(label, self)
            a.triggered.connect(lambda _=False, k=key: self.open_panel.emit(k))
            menu.addAction(a)
        menu.addSeparator()
        a = QAction("隐藏这只宠物", self)
        a.triggered.connect(lambda: self.request_hide.emit(self.pid))
        menu.addAction(a)
        menu.exec(e.globalPos())

    def closeEvent(self, e):
        self.timer.stop()
        self.core.save()
        super().closeEvent(e)
