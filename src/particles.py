"""轻量粒子系统：基础状态特效 + 12 生肖专属特效 + 情景庆祝光效。

纯 QPainter 矢量绘制，单只宠物同时最多 52 个粒子，可在设置里整体关闭。
特效按情景触发：走动 / 开心 / 休息 / 完成任务 / 摸头 / 庆祝 / 升级 / 切换形象。
"""
from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen

# 12 生肖专属特效（对应 config.ZODIAC_VARIANTS[*]["effect"]）
SPECIAL_KINDS = (
    "dot", "caramel", "sun", "cloud", "starlight", "water",
    "petal", "cloudlet", "pearl", "feather", "candy", "plum",
)
# 情景庆祝特效（完成任务 / 升级 / 切换形象）
SCENE_KINDS = ("halo", "coin")
RISING = ("heart", "star", "sparkle", "glow", "zzz", "cloud", "candy", "water",
          "caramel", "starlight", "silver", "sun", "cloudlet", "pearl", "coin")
FALLING = ("drop", "leaf", "dot", "petal", "feather", "plum")

def _ca(hex_color: str, alpha: int) -> QColor:
    """带透明度的 QColor（Qt 不接受 QColor(name, alpha) 构造）。"""
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c

_LIFE = {
    "heart": 1.6, "star": 1.8, "sparkle": 1.1, "drop": 2.0, "zzz": 2.6, "glow": 3.2,
    "cloud": 2.8, "candy": 1.5, "water": 1.7, "caramel": 1.8, "leaf": 2.6,
    "starlight": 1.9, "silver": 1.4, "dot": 1.7, "petal": 2.4, "sun": 1.8,
    "cloudlet": 2.8, "pearl": 1.8, "feather": 2.5, "plum": 2.5,
    "halo": 0.85, "coin": 1.7,
}


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "kind", "size", "rot", "spin", "alpha")

    def __init__(self, x, y, kind):
        self.x, self.y = x, y
        self.kind = kind
        self.max_life = self.life = _LIFE.get(kind, 1.5)
        self.size = random.uniform(6, 11)
        self.rot = random.uniform(-20, 20)
        self.spin = random.uniform(-40, 40)
        self.alpha = 1.0
        if kind == "glow":
            self.vx, self.vy = random.uniform(-4, 4), random.uniform(-9, -4)
            self.size = random.uniform(2, 4)
        elif kind == "halo":
            self.vx = self.vy = 0.0
            self.size = 10.0
            self.spin = 0.0
        elif kind == "coin":
            self.vx, self.vy = random.uniform(-12, 12), random.uniform(-34, -18)
            self.size = random.uniform(7, 10)
        elif kind == "zzz":
            self.vx, self.vy = random.uniform(2, 8), random.uniform(-13, -8)
        elif kind == "cloud":
            self.vx, self.vy = random.uniform(-7, 7), random.uniform(-9, -4)
            self.size = random.uniform(8, 14)
            self.spin = random.uniform(-10, 10)
        elif kind in ("water", "silver", "starlight", "sun", "caramel", "candy", "pearl"):
            self.vx, self.vy = random.uniform(-13, 13), random.uniform(-30, -14)
            self.size = random.uniform(4, 8)
        elif kind in FALLING:
            self.vx, self.vy = random.uniform(-9, 9), random.uniform(4, 13)
            self.size = random.uniform(5, 9)
            self.spin = random.uniform(-90, 90)
        else:
            self.vx, self.vy = random.uniform(-16, 16), random.uniform(-38, -20)

    def update(self, dt: float) -> bool:
        self.life -= dt
        if self.life <= 0:
            return False
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rot += self.spin * dt
        if self.kind == "halo":
            self.size += 62 * dt          # 金环由小到大扩散，营造庆祝光晕
        self.vy += (9 if self.kind in FALLING else 4) * dt
        r = self.life / self.max_life
        self.alpha = min(1.0, r * 2.2) * (0.35 + r * 0.65)
        return True


class ParticleSystem:
    MAX = 52

    def __init__(self):
        self.items: list[Particle] = []
        self.enabled = True
        self.brightness = 0.8
        self._glow_clock = 0.0

    def clear(self):
        self.items.clear()

    def emit(self, kind: str, count: int, cx: float, cy: float, spread: float = 34):
        if not self.enabled:
            return
        if self.brightness < 0.5:
            count = max(1, count // 2)
        for _ in range(count):
            if len(self.items) >= self.MAX:
                break
            self.items.append(Particle(cx + random.uniform(-spread, spread),
                                       cy + random.uniform(-spread * .4, spread * .4), kind))

    def ambient(self, state: str, cx: float, cy: float, dt: float):
        """闲置时少量基础环境粒子，几乎不抢视线；专注时由外部降频。"""
        if not self.enabled:
            return
        self._glow_clock += dt
        if state == "idle" and self._glow_clock > 0.85:
            self._glow_clock = 0
            self.emit("glow", 1, cx, cy + 10, 30)
        elif state == "sleepy" and self._glow_clock > 1.6:
            self._glow_clock = 0
            self.emit("zzz", 1, cx + 22, cy - 22, 4)
        elif state == "low" and self._glow_clock > 1.3:
            self._glow_clock = 0
            self.emit("drop", 1, cx + random.uniform(-10, 10), cy - 26, 6)
        elif state == "happy" and self._glow_clock > 0.6:
            self._glow_clock = 0
            self.emit("sparkle", 1, cx, cy, 28)

    def update(self, dt: float):
        self.items = [p for p in self.items if p.update(dt)]

    def draw(self, p: QPainter):
        if not self.enabled or not self.items:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        for it in self.items:
            a = it.alpha * (0.45 + 0.55 * self.brightness)
            p.save()
            p.translate(it.x, it.y)
            p.rotate(it.rot)
            p.setOpacity(max(0, min(1, a)))
            self._shape(p, it)
            p.restore()
        p.restore()

    @staticmethod
    def _star_path(s: float, points: int = 5) -> QPainterPath:
        path = QPainterPath()
        for i in range(points * 2):
            ang = -math.pi / 2 + i * math.pi / points
            r = s / 2 if i % 2 == 0 else s / 5
            pt = QPointF(math.cos(ang) * r, math.sin(ang) * r)
            path.lineTo(pt) if i else path.moveTo(pt)
        path.closeSubpath()
        return path

    @staticmethod
    def _shape(p: QPainter, it: Particle):
        s, k = it.size, it.kind
        if k == "heart":
            path = QPainterPath()
            path.moveTo(0, s * .36)
            path.cubicTo(-s * .95, -s * .2, -s * .42, -s * .85, 0, -s * .34)
            path.cubicTo(s * .42, -s * .85, s * .95, -s * .2, 0, s * .36)
            path.closeSubpath()
            p.setBrush(QBrush(QColor("#F58FA9")))
            p.setPen(Qt.NoPen)
            p.drawPath(path)
            p.setBrush(QBrush(QColor(255, 255, 255, 130)))
            p.drawEllipse(QRectF(-s * .42, -s * .52, s * .22, s * .2))
        elif k in ("star", "sparkle", "caramel", "starlight", "silver"):
            colors = {"star": "#FFD978", "sparkle": "#FFD978", "caramel": "#EEB05C",
                      "starlight": "#D3B6F2", "silver": "#E6E9F2"}
            path = ParticleSystem._star_path(s, 4 if k in ("caramel", "silver") else 5)
            p.setBrush(QBrush(QColor(colors[k])))
            p.setPen(QPen(_ca("#FFFFFF", 150), .7))
            p.drawPath(path)
            if k in ("starlight", "silver"):
                p.setBrush(QBrush(_ca("#FFFFFF", 210)))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QRectF(-.8, -.8, 1.6, 1.6))
        elif k == "drop":
            path = QPainterPath()
            path.moveTo(0, -s * .55)
            path.quadTo(s * .38, s * .05, 0, s * .5)
            path.quadTo(-s * .38, s * .05, 0, -s * .55)
            p.setBrush(QBrush(_ca("#A9B4C0", 190)))
            p.setPen(Qt.NoPen)
            p.drawPath(path)
        elif k == "zzz":
            p.setFont(QFont("Microsoft YaHei", max(6, int(s)), QFont.Bold))
            p.setPen(QColor("#9AAEC4"))
            p.drawText(QRectF(-s, -s, s * 2, s * 2), Qt.AlignCenter, "Z")
        # ---------- 10 款小羊专属 ----------
        elif k == "cloud":
            p.setBrush(QBrush(QColor(255, 255, 255, 215)))
            p.setPen(QPen(_ca("#DEE3EF", 120), .7))
            for dx, dy, r in [(-s * .3, s * .1, s * .32), (0, -s * .08, s * .42),
                              (s * .3, s * .1, s * .32)]:
                p.drawEllipse(QRectF(dx - r, dy - r, r * 2, r * 2))
        elif k == "candy":
            p.setBrush(QBrush(QColor("#FF9FC0")))
            p.setPen(QPen(_ca("#FFFFFF", 190), .8))
            p.drawRoundedRect(QRectF(-s / 2, -s / 3, s, s * .66), 2, 2)
            p.setBrush(QBrush(_ca("#FFFFFF", 190)))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(-s / 2, -1, s, 1.6))
        elif k == "water":
            p.setBrush(QBrush(_ca("#BFE3F5", 90)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s * .7, -s * .7, s * 1.4, s * 1.4))
            p.setBrush(QBrush(_ca("#EAF8FF", 235)))
            p.drawEllipse(QRectF(-s * .35, -s * .35, s * .7, s * .7))
            p.setBrush(QBrush(QColor("#FFFFFF")))
            p.drawEllipse(QRectF(-s * .2, -s * .24, s * .2, s * .2))
        elif k == "leaf":
            path = QPainterPath()
            path.moveTo(-s * .45, s * .3)
            path.quadTo(-s * .35, -s * .45, s * .45, -s * .3)
            path.quadTo(s * .1, s * .4, -s * .45, s * .3)
            p.setBrush(QBrush(QColor("#A9D48C")))
            p.setPen(QPen(_ca("#7FA863", 180), .7))
            p.drawPath(path)
            p.setPen(QPen(_ca("#FFFFFF", 160), .7))
            p.drawLine(QPointF(-s * .3, s * .18), QPointF(s * .28, -s * .22))
        elif k == "dot":
            p.setBrush(QBrush(_ca("#C99A72", 210)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s * .3, -s * .3, s * .6, s * .6))
        elif k == "petal":
            path = QPainterPath()
            path.moveTo(0, -s * .5)
            path.quadTo(s * .42, 0, 0, s * .5)
            path.quadTo(-s * .42, 0, 0, -s * .5)
            p.setBrush(QBrush(QColor("#F2D28A")))
            p.setPen(QPen(_ca("#DFB85F", 170), .7))
            p.drawPath(path)
        elif k == "sun":
            p.setBrush(QBrush(_ca("#FFDF8A", 80)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s * .75, -s * .75, s * 1.5, s * 1.5))
            p.setBrush(QBrush(QColor("#FFC95C")))
            p.drawEllipse(QRectF(-s * .38, -s * .38, s * .76, s * .76))
            p.setBrush(QBrush(_ca("#FFF8DC", 220)))
            p.drawEllipse(QRectF(-s * .2, -s * .24, s * .24, s * .24))
        # ---------- 12 生肖新增专属 ----------
        elif k == "cloudlet":
            p.setBrush(QBrush(_ca("#FFFDF6", 220)))
            p.setPen(QPen(_ca("#E9C77E", 175), .8))
            for dx, dy, r in [(-s * .34, s * .1, s * .3), (0, -s * .1, s * .4),
                              (s * .34, s * .1, s * .3)]:
                p.drawEllipse(QRectF(dx - r, dy - r, r * 2, r * 2))
            p.setBrush(QBrush(_ca("#FFFDF6", 235)))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(-s * .5, 0, s, s * .38), s * .15, s * .15)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_ca("#D9A44E", 150), .8, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(-s * .16, -s * .14, s * .32, s * .3), 30 * 16, 250 * 16)
        elif k == "pearl":
            p.setBrush(QBrush(_ca("#FFF3C4", 70)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s * .75, -s * .75, s * 1.5, s * 1.5))
            p.setBrush(QBrush(QColor("#FFFDF4")))
            p.setPen(QPen(_ca("#E7CDA0", 190), .7))
            p.drawEllipse(QRectF(-s * .4, -s * .4, s * .8, s * .8))
            p.setBrush(QBrush(_ca("#FFFFFF", 235)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s * .26, -s * .3, s * .24, s * .24))
        elif k == "feather":
            path = QPainterPath()
            path.moveTo(0, -s * .52)
            path.quadTo(s * .38, -s * .1, 0, s * .5)
            path.quadTo(-s * .38, -s * .1, 0, -s * .52)
            p.setBrush(QBrush(QColor("#F6D384")))
            p.setPen(QPen(_ca("#D9A44E", 175), .7))
            p.drawPath(path)
            p.setPen(QPen(_ca("#FFFFFF", 195), .8, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(0, -s * .45), QPointF(0, s * .42))
            for dy in (-.2, 0, .2):
                p.drawLine(QPointF(0, s * dy), QPointF(s * .22, s * (dy - .1)))
                p.drawLine(QPointF(0, s * dy), QPointF(-s * .22, s * (dy - .1)))
        elif k == "plum":
            p.setBrush(QBrush(QColor("#EE7C82")))
            p.setPen(QPen(_ca("#C95460", 170), .6))
            for a in range(0, 360, 72):
                r = math.radians(a)
                p.drawEllipse(QRectF(math.cos(r) * s * .3 - s * .24,
                                     math.sin(r) * s * .3 - s * .24, s * .48, s * .48))
            p.setBrush(QBrush(QColor("#FFE7A8")))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s * .13, -s * .13, s * .26, s * .26))
        # ---------- 情景庆祝 ----------
        elif k == "halo":
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(249, 216, 142, 190), 2.6, Qt.SolidLine, Qt.RoundCap))
            p.drawEllipse(QRectF(-s / 2, -s / 2, s, s))
            p.setPen(QPen(QColor(255, 255, 255, 130), 1.0))
            p.drawEllipse(QRectF(-s / 2 + 2.6, -s / 2 + 2.6, s - 5.2, s - 5.2))
        elif k == "coin":
            p.setBrush(QBrush(QColor("#EFC36C")))
            p.setPen(QPen(_ca("#B98336", 210), .9))
            p.drawEllipse(QRectF(-s * .45, -s * .45, s * .9, s * .9))
            p.setBrush(QBrush(_ca("#8A5B2B", 190)))
            p.drawRect(QRectF(-s * .14, -s * .14, s * .28, s * .28))
            p.setBrush(QBrush(_ca("#FFF6D6", 200)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s * .32, -s * .34, s * .2, s * .16))
        else:  # glow
            g = QColor("#FFF6D9")
            g.setAlpha(160)
            p.setBrush(QBrush(g))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(-s / 2, -s / 2, s, s))
