"""十二生肖国风潮玩矢量渲染：QPainter 逐帧绘制，无需图片序列，资源占用极低。

统一美术风格（与「羊如意」参考图一致）：
  · 3D 盲盒 Q 版：头大身小、短四肢、圆润软萌、蓬松柔和绒毛质感
  · 黑葡萄大眼 + 双层高光 + 睫毛 + 暖粉腮红
  · 鎏金角冠 / 头饰：12 类，每款专属
  · 金色兽蹄 / 爪：四只短腿末端
  · 中式华丽璎珞：金边红云肩、翡翠绿宝石、珍珠串、红色小花、红流苏
  · 额前祥云纹、头侧绒花等小装饰

设计坐标为 100x100 虚拟画布，绘制时整体缩放到实际窗口尺寸。
所有动画（眨眼/呼吸/迈步/蹦跳/蜷睡/低头/歪头/甩尾）由 Pose 参数驱动。
12 款生肖共用同一骨架，仅替换配色、耳形、头饰、花纹、尾巴与专属粒子特效。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QRadialGradient

from config import STATE_HAPPY, STATE_IDLE, STATE_LOW, STATE_SLEEPY, ZODIAC_VARIANTS

GOLD = "#D9A44E"
GOLD_DARK = "#A9742C"
GOLD_LIGHT = "#FBE3A6"
RED = "#DE5A54"
RED_DARK = "#B43C43"
JADE = "#3EBB8E"


def zodiac_style(key: str) -> dict:
    """返回某款生肖的美术/性格配置；未知 key 回落到羊如意。"""
    return ZODIAC_VARIANTS.get(key, ZODIAC_VARIANTS["zodiac_goat"])


@dataclass
class Pose:
    t: float = 0.0
    state: str = STATE_IDLE
    blink: float = 0.0            # 0 睁眼 / 1 闭眼
    breathe: float = 0.0          # -1..1
    step: float = 0.0             # 迈步相位
    moving: bool = False
    facing: int = 1               # 1 向右 / -1 向左
    tilt: float = 0.0             # 朝光标歪头 -1..1
    alpha: float = 1.0
    sleeping: bool = False
    playing: bool = False
    toy: str = "ball"


# ---------------------------------------------------------------- 基础绘制
def _c(hex_color: str, alpha: int = 255) -> QColor:
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c


def _mix(a: str, b: str, t: float) -> str:
    ca, cb = QColor(a), QColor(b)
    return QColor(round(ca.red() * (1 - t) + cb.red() * t),
                  round(ca.green() * (1 - t) + cb.green() * t),
                  round(ca.blue() * (1 - t) + cb.blue() * t)).name()


def _pen(color: str, w: float = 1.5, alpha: int = 255) -> QPen:
    return QPen(_c(color, alpha), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _ellipse(p: QPainter, x, y, w, h, fill, line=None, lw=1.4, alpha=255):
    p.setBrush(QBrush(_c(fill, alpha)))
    p.setPen(_pen(line, lw) if line else Qt.NoPen)
    p.drawEllipse(QRectF(x - w / 2, y - h / 2, w, h))


def _ellipse_grad(p: QPainter, x, y, w, h, light, base, shade, line=None, lw=1.2):
    """3D 软绒质感：左上受光、右下阴影的径向渐变 + 柔和圆润描边。"""
    g = QRadialGradient(QPointF(x - w * .20, y - h * .26), max(w, h) * .82)
    g.setColorAt(0.0, _c(light))
    g.setColorAt(0.52, _c(base))
    g.setColorAt(1.0, _c(shade))
    p.setBrush(QBrush(g))
    p.setPen(QPen(_c(line, 135), lw) if line else Qt.NoPen)
    p.drawEllipse(QRectF(x - w / 2, y - h / 2, w, h))


def _path_fill(p: QPainter, path: QPainterPath, fill, line=None, lw=1.4, alpha=255):
    p.setBrush(QBrush(_c(fill, alpha)))
    p.setPen(_pen(line, lw) if line else Qt.NoPen)
    p.drawPath(path)


def _soft_highlight(p: QPainter, x, y, w, h):
    p.setBrush(QBrush(_c("#FFFFFF", 58)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QRectF(x - w / 2, y - h / 2, w, h))


def _curl(p: QPainter, x, y, r, base, light, shade, line, spin=0.0):
    """一枚卷毛簇：受光小球 + 淡螺旋卷纹，构成参考图里的云绒质感。

    纯色 + 高光代替逐簇径向渐变，避免每帧创建上百个 QGradient，保证 25FPS 流畅。
    """
    _ellipse(p, x, y, r * 2, r * 2, base, line, lw=.6)
    p.setBrush(QBrush(_c(light, 170)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QRectF(x - r * .82, y - r * .86, r * 1.28, r * 1.12))
    path = QPainterPath()
    for i in range(12):
        u = i / 11
        a = spin + u * 4.0
        rr = r * .62 * (1 - .66 * u)
        px, py = x + math.cos(a) * rr, y + math.sin(a) * rr
        if i == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_c(line, 48), max(.5, r * .11), Qt.SolidLine, Qt.RoundCap))
    p.drawPath(path)
    p.setBrush(QBrush(_c("#FFFFFF", 80)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QRectF(x - r * .42, y - r * .52, r * .48, r * .34))


def _wool_mass(p: QPainter, cx, cy, rx, ry, base, light, shade, line,
               n: int = 12, bulge: float = .30, phase: float = 0.0):
    """用一圈毛簇堆出蓬松云绒团：底衬渐变 + 边缘毛簇 + 内部卷纹。"""
    _ellipse_grad(p, cx, cy, rx * 1.88, ry * 1.88, light, base, shade, line, lw=1.0)
    base_r = min(rx, ry) * bulge
    for i in range(n):
        a = 2 * math.pi * i / n + phase
        edge = .91 + .045 * math.sin(i * 2.7 + phase * 3)
        x = cx + rx * math.cos(a) * edge
        y = cy + ry * math.sin(a) * edge
        r = base_r * (1 + .13 * math.sin(i * 2.1 + phase))
        _curl(p, x, y, r, base, light, shade, line, spin=a + phase)
    for dx, dy, s in [(-.42, -.30, .74), (.40, -.24, .66), (-.28, .34, .60), (.34, .36, .55)]:
        _curl(p, cx + rx * dx, cy + ry * dy, base_r * s,
              base, light, shade, line, spin=dx * 3 + dy)


def _smooth_mass(p: QPainter, cx, cy, rx, ry, st: dict):
    """顺滑绒毛 / 温润鳞片质感（不卷毛的生肖用）。"""
    _ellipse_grad(p, cx, cy, rx * 2, ry * 2, st["fur_light"], st["fur"], st["fur_shade"],
                  st["line"], lw=1.0)
    _soft_highlight(p, cx - rx * .3, cy - ry * .38, rx * .85, ry * .55)


# ---------------------------------------------------------------- 鎏金部件
def _gold_stroke(p: QPainter, path: QPainterPath, w: float = 5.0):
    """鎏金描边：外发光 + 暗金立体边 + 主金 + 内侧高光。"""
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_c("#FFE9A8", 42), w * 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)
    p.setPen(QPen(_c(GOLD_DARK), w * 1.32, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)
    p.setPen(QPen(_c(GOLD), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)
    p.setPen(QPen(_c(GOLD_LIGHT, 220), max(.9, w * .32), Qt.SolidLine, Qt.RoundCap))
    p.drawPath(path)


def _horn_spiral() -> QPainterPath:
    path = QPainterPath()
    for i in range(33):
        u = i / 32
        a = math.pi + u * 4.9
        r = 13.0 * (1 - .76 * u)
        x, y = math.cos(a) * r, math.sin(a) * r * .88
        if i == 0:
            path.moveTo(x, y)
        else:
            path.lineTo(x, y)
    return path


def _gold_horn(p: QPainter, cx, cy, sign, st):
    """螺旋大弯金角（羊如意）。"""
    p.save()
    p.translate(cx, cy)
    p.scale(sign, 1)
    path = _horn_spiral()
    _gold_stroke(p, path, 6.2)
    p.setPen(QPen(_c("#8C5C25", 125), .8, Qt.SolidLine, Qt.RoundCap))
    for j in range(1, 7):
        u = j / 7
        a = math.pi + u * 4.9
        r = 13.0 * (1 - .76 * u)
        x, y = math.cos(a) * r, math.sin(a) * r * .88
        p.drawLine(QPointF(x - 1.5, y - 1.6), QPointF(x + 1.5, y + 1.6))
    p.setBrush(QBrush(_c("#FFF7DC", 205)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QRectF(-13.8, -2.4, 3.4, 3.0))
    p.restore()


def _gold_hoof(p: QPainter, x, y, w, h):
    """踏福金蹄：暗金底 + 主金 + 顶部高光。"""
    p.setBrush(QBrush(_c(GOLD_DARK, 210)))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(x - w / 2 - .5, y - h / 2, w + 1, h + 1.4), 2.2, 2.2)
    p.setBrush(QBrush(_c(GOLD)))
    p.drawRoundedRect(QRectF(x - w / 2, y - h / 2, w, h), 1.8, 1.8)
    p.setBrush(QBrush(_c("#FFF3C8", 195)))
    p.drawRoundedRect(QRectF(x - w / 2 + 1, y - h / 2 + .7, w * .38, h * .35), .8, .8)


def _gem(p: QPainter, x, y, w, h, gem: str):
    """翡翠绿宝石：金托 + 渐变主石 + 双高光。"""
    _ellipse_grad(p, x, y, w + 3.2, h + 3.2, GOLD_LIGHT, GOLD, GOLD_DARK, GOLD_DARK, lw=.8)
    _ellipse_grad(p, x, y, w, h, "#FFFFFF", gem, _mix(gem, "#176E52", .50))
    _ellipse(p, x - w * .2, y - h * .25, w * .26, h * .28, "#FFFFFF", alpha=225)
    _ellipse(p, x + w * .22, y + h * .22, w * .14, h * .14, "#FFFFFF", alpha=150)


def _tassel(p: QPainter, x, y, sway: float = 0.0, scale: float = 1.0):
    """红流苏：金珠 + 短绳 + 穗子。"""
    _ellipse(p, x, y, 3.0 * scale, 3.0 * scale, GOLD_LIGHT, GOLD_DARK, .6)
    p.setPen(QPen(_c(RED_DARK), 1.3 * scale, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(x, y + 1), QPointF(x + sway, y + 4 * scale))
    p.setBrush(QBrush(_c(RED)))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(x + sway - 2.0 * scale, y + 4 * scale,
                             4.0 * scale, 8.0 * scale), 1.5 * scale, 1.5 * scale)
    p.setBrush(QBrush(_c("#F48C80", 190)))
    p.drawRect(QRectF(x + sway - .5 * scale, y + 4.5 * scale, 1.0 * scale, 6.5 * scale))


def _flower(p: QPainter, x, y, pose: Pose, size: float = 1.0):
    """头侧 / 璎珞上的红色小花 + 金蕊 + 绿叶。"""
    y += math.sin(pose.t * 1.5) * .6
    for a in range(0, 360, 60):
        r = math.radians(a)
        _ellipse(p, x + math.cos(r) * 3.8 * size, y + math.sin(r) * 3.8 * size,
                 6.4 * size, 6.4 * size, "#F2706A", RED_DARK, .5)
    _ellipse(p, x, y, 4.0 * size, 4.0 * size, GOLD_LIGHT, GOLD_DARK, .6)


def _forehead_mark(p: QPainter, x, y, color: str):
    """额头浅金祥云纹。"""
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_c(color, 200), 1.1, Qt.SolidLine, Qt.RoundCap))
    path = QPainterPath()
    path.moveTo(x - 5, y + 1)
    path.quadTo(x - 3.5, y - 2.4, x - .6, y - .4)
    path.quadTo(x + 1.6, y - 3, x + 4.6, y + .4)
    p.drawPath(path)
    p.drawArc(QRectF(x - 1.8, y + .4, 3.6, 2.6), 200 * 16, 140 * 16)
    _ellipse(p, x, y - 3.2, 2.4, 2.4, _mix(color, "#FFFFFF", .4))


def _jewelry(p: QPainter, st: dict, pose: Pose, y: float = 62.0):
    """中式华丽璎珞：金边红云肩 + 珍珠串 + 翡翠主石 + 红花 + 三束红流苏。"""
    gem = st.get("gem", JADE)
    # 红色云肩项圈
    path = QPainterPath()
    path.moveTo(32, y - 1)
    path.quadTo(38, y + 4, 43, y + 3)
    path.quadTo(50, y + 9, 57, y + 3)
    path.quadTo(62, y + 4, 68, y - 1)
    path.quadTo(62, y + 7, 50, y + 8)
    path.quadTo(38, y + 7, 32, y - 1)
    path.closeSubpath()
    _path_fill(p, path, RED, GOLD_DARK, 1.2)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_c(GOLD_LIGHT), 1.5, Qt.SolidLine, Qt.RoundCap))
    inner = QPainterPath()
    inner.moveTo(33, y)
    inner.quadTo(50, y + 8.5, 67, y)
    p.drawPath(inner)
    # 珍珠串
    for px, py, r in [(35.5, y + 1.8, 1.6), (39, y + 3.6, 1.4), (42.5, y + 5, 1.3),
                      (57.5, y + 5, 1.3), (61, y + 3.6, 1.4), (64.5, y + 1.8, 1.6)]:
        _ellipse(p, px, py, r * 2, r * 2, "#FFFDF4", GOLD_DARK, .5)
        _ellipse(p, px - r * .3, py - r * .35, r * .7, r * .7, "#FFFFFF")
    # 中央翡翠主石
    _gem(p, 50, y + 6.6, 9.0, 9.6, gem)
    # 两侧红花
    _flower(p, 39, y + 2.4, pose, .78)
    _flower(p, 61, y + 2.4, pose, .78)
    # 三束红流苏
    sway = math.sin(pose.t * 1.8) * 1.0
    _tassel(p, 40, y + 7, sway * .7, .78)
    _tassel(p, 50, y + 12.5, sway, .95)
    _tassel(p, 60, y + 7, sway * .7, .78)


# ---------------------------------------------------------------- 垫子 / 落地阴影
def draw_mat(p: QPainter, mat: str, pose: Pose, pal: dict):
    if mat == "无":
        return
    if mat == "云朵垫":
        for cx, cy, r in [(38, 87, 11), (50, 84, 14), (63, 87, 11)]:
            _ellipse(p, cx, cy, r * 2, r * 1.55, "#FFFFFF", "#DFE7F2", 1.2)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(_c("#EAF1FA")))
        p.drawRoundedRect(QRectF(27, 87, 46, 6), 3, 3)
    elif mat == "格子垫":
        p.setBrush(QBrush(_c("#FBE9E4")))
        p.setPen(_pen("#E3C4BC", 1.2))
        p.drawRoundedRect(QRectF(24, 84, 52, 9), 4, 4)
        p.setPen(_pen("#EFD2CB", 0.9))
        for i in range(1, 5):
            p.drawLine(QPointF(24 + i * 10.4, 84.5), QPointF(24 + i * 10.4, 92.5))
        p.drawLine(QPointF(24.5, 88.5), QPointF(75.5, 88.5))
    elif mat == "荷叶垫":
        path = QPainterPath()
        path.moveTo(24, 88)
        path.quadTo(50, 78, 76, 88)
        path.quadTo(50, 98, 24, 88)
        _path_fill(p, path, "#CFE8C9", "#9FCB9B", 1.3)
        p.setPen(_pen("#A9D2A4", 0.9))
        p.drawLine(QPointF(50, 87), QPointF(50, 93))
    elif mat == "星星垫":
        path = QPainterPath()
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = 27 if i % 2 == 0 else 13
            pt = QPointF(50 + math.cos(a) * r, 88 + math.sin(a) * r * 0.4)
            if i == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)
        path.closeSubpath()
        _path_fill(p, path, "#FFF0C9", "#EBD08C", 1.3)


def draw_ground_shadow(p: QPainter, pal: dict):
    p.setBrush(QBrush(_c(pal["line"], 30)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QRectF(32, 89, 36, 6))


# ---------------------------------------------------------------- 12 类耳形
def _zodiac_ears(p: QPainter, st: dict, pose: Pose, cy: float):
    kind = st["ears"]
    if kind == "none":
        return
    fur, light, shade = st["fur"], st["fur_light"], st["fur_shade"]
    inner, line = st["inner_ear"], st["line"]
    droop = 1 if (pose.state == STATE_LOW or pose.sleeping) else 0

    if kind in ("big_round", "small_round"):
        size = 20 if kind == "big_round" else 14
        off = 24 if kind == "big_round" else 22
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * off, cy - 15 + droop)
            p.rotate(sign * (10 + droop * 6) + math.sin(pose.t * 2 + sign) * 1.5)
            _ellipse_grad(p, 0, 0, size, size * .92, light, fur, shade, line)
            _ellipse_grad(p, 0, 0, size * .62, size * .58, "#FFFFFF", inner,
                          _mix(inner, "#B98B93", .45))
            _soft_highlight(p, -2, -2, size * .3, size * .2)
            p.restore()
    elif kind == "side_round":
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * 25, cy + 1 + droop * 2)
            p.rotate(sign * (20 + droop * 8) + math.sin(pose.t * 2 + sign) * 2)
            _ellipse_grad(p, 0, 0, 19, 11, light, fur, shade, line)
            _ellipse_grad(p, 0, 0, 12, 6.5, "#FFFFFF", inner, _mix(inner, "#B98B93", .45))
            _soft_highlight(p, -2, -2, 7, 3)
            p.restore()
    elif kind == "long_gold":
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * 14, cy - 13)
            p.rotate(sign * (7 + droop * 1.6) + math.sin(pose.t * 2 + sign) * 1.6)
            path = QPainterPath()
            path.moveTo(-5, 8)
            path.cubicTo(-12, -10, -9, -33, 0, -35)
            path.cubicTo(9, -33, 9, -10, 5, 8)
            path.closeSubpath()
            _path_fill(p, path, light, line, 1.3)
            inner_path = QPainterPath()
            inner_path.moveTo(-2.6, 4)
            inner_path.cubicTo(-6.5, -11, -5, -28, 0, -30)
            inner_path.cubicTo(5, -28, 4, -11, 2.4, 4)
            _path_fill(p, inner_path, "#F6D79A", GOLD_DARK, .9)
            p.setPen(QPen(_c(GOLD_LIGHT, 190), 1.0))
            p.drawLine(QPointF(0, -29), QPointF(0, 2))
            p.restore()
    elif kind == "point":
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * 18, cy - 18)
            p.rotate(sign * (12 + droop * 5))
            path = QPainterPath()
            path.moveTo(-6, 6)
            path.quadTo(-5, -13, 0, -17)
            path.quadTo(7, -10, 6, 6)
            path.closeSubpath()
            _path_fill(p, path, fur, line, 1.2)
            ip = QPainterPath()
            ip.moveTo(-2.6, 3)
            ip.quadTo(-2, -9, 0, -12)
            ip.quadTo(3, -7, 2.6, 3)
            _path_fill(p, ip, inner)
            p.restore()
    elif kind == "droop":
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * 22, cy - 8)
            p.rotate(sign * (16 + droop * 6) + math.sin(pose.t * 1.6 + sign) * 2)
            path = QPainterPath()
            path.moveTo(-6, -8)
            path.cubicTo(-12, 2, -11, 20, 0, 22)
            path.cubicTo(11, 20, 11, 2, 6, -8)
            path.closeSubpath()
            _path_fill(p, path, shade, line, 1.2)
            _ellipse_grad(p, 0, 8, 8, 15, "#FFFFFF", inner, _mix(inner, "#B98B93", .4))
            p.restore()
    elif kind == "triangle":
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * 19, cy - 15)
            p.rotate(sign * (16 + droop * 5))
            path = QPainterPath()
            path.moveTo(-8, 6)
            path.lineTo(-4, -16)
            path.lineTo(9, -3)
            path.closeSubpath()
            _path_fill(p, path, fur, line, 1.2)
            ip = QPainterPath()
            ip.moveTo(-3.6, 2)
            ip.lineTo(-2, -9)
            ip.lineTo(4, -2)
            _path_fill(p, ip, inner)
            p.restore()


# ---------------------------------------------------------------- 12 类鎏金角冠 / 头饰
def _zodiac_crown(p: QPainter, st: dict, pose: Pose, cy: float):
    kind = st["crown"]
    if kind == "none":
        return
    top = cy - 22
    if kind == "gold_horn":
        for sign in (-1, 1):
            _gold_horn(p, 50 + sign * 24, top - 1, sign, st)
        return
    if kind == "ox_horn":
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * 22, top + 1)
            p.scale(sign, 1)
            path = QPainterPath()
            path.moveTo(0, 4)
            path.cubicTo(9, 3, 16, -4, 16, -14)
            path.cubicTo(16, -19, 13, -21, 11, -19)
            _gold_stroke(p, path, 4.6)
            p.restore()
        return
    if kind == "dragon_horn":
        for sign in (-1, 1):
            p.save()
            p.translate(50 + sign * 18, top + 2)
            p.scale(sign, 1)
            for ang, length in [(-8, 16), (2, 12)]:
                path = QPainterPath()
                path.moveTo(0, 4)
                path.cubicTo(length * .35, -2, length * .6, -12 - ang, length * .8, -20 - ang)
                _gold_stroke(p, path, 3.4)
                p.setPen(QPen(_c(GOLD_LIGHT), 2.6, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(length * .52, -11), QPointF(length * .52 + 6, -17))
            p.restore()
        return
    if kind == "ear_ring":
        for sign in (-1, 1):
            x = 50 + sign * 25
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_c(GOLD), 2.4, Qt.SolidLine, Qt.RoundCap))
            p.drawEllipse(QRectF(x - 3.4, top + 5, 6.8, 6.8))
            _gem(p, x, top + 4, 4.2, 4.2, st["gem"])
            _tassel(p, x, top + 10, math.sin(pose.t * 1.5) * .6, .62)
        return
    if kind == "wang":
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_c(GOLD_DARK), 3.4, Qt.SolidLine, Qt.RoundCap))
        for dy, half in [(top + 3, 6), (top + 7, 5), (top + 11, 7.5)]:
            p.drawLine(QPointF(50 - half, dy), QPointF(50 + half, dy))
        p.setPen(QPen(_c(GOLD_LIGHT), 1.6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(50, top + 2), QPointF(50, top + 12))
        return
    if kind in ("snake_crown", "horse_crown", "circlet", "dog_crown", "rooster_comb"):
        if kind == "rooster_comb":
            for dx, h in [(-5, 9), (0, 15), (5, 10)]:
                path = QPainterPath()
                path.moveTo(50 + dx - 3.4, top + 8)
                path.quadTo(50 + dx - 1, top + 8 - h, 50 + dx + 1.5, top + 8 - h)
                path.quadTo(50 + dx + 4, top + 8 - h * .6, 50 + dx + 3.4, top + 8)
                path.closeSubpath()
                _path_fill(p, path, GOLD, GOLD_DARK, 1.2)
                p.setBrush(QBrush(_c(GOLD_LIGHT, 180)))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QRectF(50 + dx - 1, top + 8 - h + 2, 2, h * .45))
            return
        # 各式金冠 / 紧箍：弧形金带 + 尖齿 + 中央翡翠
        band = QPainterPath()
        band.moveTo(31, top + 9)
        band.quadTo(50, top - 3, 69, top + 9)
        _gold_stroke(p, band, 4.2)
        if kind == "snake_crown":
            for dx, h in [(-13, 9), (-6, 13), (0, 16), (6, 13), (13, 9)]:
                path = QPainterPath()
                path.moveTo(50 + dx - 3, top + 6)
                path.quadTo(50 + dx, top + 6 - h, 50 + dx + 3, top + 6)
                path.closeSubpath()
                _path_fill(p, path, GOLD, GOLD_DARK, 1.0)
        elif kind == "horse_crown":
            for dx, h in [(-9, 8), (0, 14), (9, 8)]:
                path = QPainterPath()
                path.moveTo(50 + dx - 3, top + 6)
                path.quadTo(50 + dx, top + 6 - h, 50 + dx + 3, top + 6)
                path.closeSubpath()
                _path_fill(p, path, GOLD, GOLD_DARK, 1.0)
        elif kind == "circlet":
            path = QPainterPath()
            path.moveTo(43, top + 6)
            path.quadTo(50, top - 6, 57, top + 6)
            _gold_stroke(p, path, 3.4)
            _forehead_mark(p, 50, top + 9, GOLD)
        elif kind == "dog_crown":
            for sign in (-1, 1):
                _flower(p, 50 + sign * 15, top + 6, pose, .9)
        _gem(p, 50, top + 5, 6.4, 6.8, st["gem"])
        for sign in (-1, 1):
            _ellipse(p, 50 + sign * 10, top + 8, 2.8, 2.8, "#FFFDF4", GOLD_DARK, .5)
        return


# ---------------------------------------------------------------- 花纹 / 鬃毛
def _zodiac_pattern(p: QPainter, st: dict, pose: Pose, cy: float):
    kind = st["pattern"]
    if kind == "tiger":
        p.setBrush(QBrush(_c("#59392A", 205)))
        p.setPen(Qt.NoPen)
        for dx, dy, w, h in [(38, 69, 7, 2.4), (62, 72, 6, 2.2), (36, 78, 5, 2),
                             (64, 80, 5.5, 2), (50, 83, 6, 2)]:
            p.drawRoundedRect(QRectF(dx - w / 2, dy - h / 2, w, h), 1.2, 1.2)
    elif kind == "scale":
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_c(_mix(st["fur_shade"], "#8A6238", .5), 125), .85,
                      Qt.SolidLine, Qt.RoundCap))
        for row, yy in enumerate((70, 76, 82)):
            for i in range(5):
                xx = 36 + i * 7 + (row % 2) * 3.5
                p.drawArc(QRectF(xx - 3.5, yy - 3, 7, 6), 10 * 16, 160 * 16)
    elif kind == "feather":
        p.setBrush(QBrush(_c(_mix(st["fur_light"], "#FFFFFF", .5), 165)))
        p.setPen(_pen(_mix(st["fur_shade"], "#B8863C", .4), .8, 150))
        for row, yy in enumerate((70, 77, 84)):
            for i in range(4):
                xx = 38 + i * 8 + (row % 2) * 4
                path = QPainterPath()
                path.moveTo(xx, yy - 3)
                path.quadTo(xx + 4, yy, xx, yy + 4)
                path.quadTo(xx - 4, yy, xx, yy - 3)
                p.drawPath(path)


def _zodiac_mane(p: QPainter, st: dict, pose: Pose, cy: float):
    kind = st.get("deco")
    if kind == "mane":
        sw = math.sin(pose.t * 1.4) * 1.2
        for sign in (-1, 1):
            for i in range(4):
                x = 50 + sign * (20 + i * 2.2)
                y = cy - 12 + i * 8 + sw
                _ellipse_grad(p, x, y, 9 - i, 13 - i * 1.4,
                              st["fur_light"], _mix(st["fur_light"], "#FFFFFF", .55),
                              st["fur_shade"], st["line"], lw=.7)
    elif kind == "curls":
        # 羊如意额前云卷刘海
        for dx, r in [(-12, 4.6), (0, 5.4), (12, 4.6)]:
            _curl(p, 50 + dx, cy - 19, r, st["fur"], st["fur_light"],
                  st["fur_shade"], st["line"], spin=dx * .2)


def _zodiac_forehead(p: QPainter, st: dict, cy: float):
    """额前祥云纹 / 虎额王字纹（在头部之后绘制，保证清晰可见）。"""
    if st["crown"] in ("none", "ear_ring", "dog_crown", "gold_horn"):
        _forehead_mark(p, 50, cy - 14, GOLD)


# ---------------------------------------------------------------- 尾巴
def _zodiac_tail(p: QPainter, st: dict, pose: Pose):
    kind = st["tail"]
    fur, light, shade, line = st["fur"], st["fur_light"], st["fur_shade"], st["line"]
    sw = math.sin(pose.step * 1.5) * (6 if pose.state == STATE_HAPPY else 2.6)
    if kind in ("thin", "tuft", "curl"):
        path = QPainterPath()
        if kind == "curl":
            path.moveTo(28, 74)
            path.cubicTo(14, 80 + sw, 12, 58 + sw, 22, 57 + sw)
            path.cubicTo(28, 56 + sw, 27, 64 + sw, 23, 63 + sw)
        else:
            path.moveTo(28, 74)
            path.cubicTo(12, 80 + sw, 9, 58 + sw, 20, 48 + sw)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_c(GOLD_DARK, 170), 3.4 if kind != "thin" else 2.4,
                      Qt.SolidLine, Qt.RoundCap))
        p.drawPath(path)
        p.setPen(QPen(_c(_mix(fur, GOLD_LIGHT, .35)), 2.2 if kind != "thin" else 1.5,
                      Qt.SolidLine, Qt.RoundCap))
        p.drawPath(path)
        if kind == "tuft":
            _ellipse_grad(p, 20, 48 + sw, 8, 10, light, fur, shade, line)
    elif kind == "stripe":
        path = QPainterPath()
        path.moveTo(29, 75)
        path.cubicTo(14, 84 + sw, 13, 54 + sw, 27, 49 + sw)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_c(GOLD_DARK), 8.0, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(path)
        p.setPen(QPen(_c(fur), 6.2, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(path)
        p.setPen(QPen(_c("#6B432C", 190), 2.0, Qt.SolidLine, Qt.RoundCap))
        for u in (.22, .48, .74):
            path2 = QPainterPath()
            path2.moveTo(29 - 16 * u, 75 - 26 * u)
            path2.lineTo(29 - 16 * u - 3, 75 - 26 * u - 3)
            p.drawPath(path2)
    elif kind == "puff":
        _wool_mass(p, 24, 72 + sw * .3, 6.2, 6.2, fur, light, shade, line, n=8, bulge=.40)
    elif kind == "flame":
        path = QPainterPath()
        path.moveTo(28, 76)
        path.cubicTo(10, 82 + sw, 12, 52 + sw, 26, 44 + sw)
        path.cubicTo(20, 56 + sw, 32, 62 + sw, 32, 72)
        path.closeSubpath()
        _path_fill(p, path, GOLD, GOLD_DARK, 1.4)
        p.setBrush(QBrush(_c(GOLD_LIGHT, 190)))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(18, 56 + sw, 6, 12))
    elif kind == "coil":
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_c(GOLD_DARK, 170), 12, Qt.SolidLine, Qt.RoundCap))
        ell = QPainterPath()
        ell.addEllipse(QRectF(20, 66, 44, 24))
        p.drawPath(ell)
        p.setPen(QPen(_c(light), 10, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(ell)
        p.setPen(QPen(_c(shade, 120), 1.0, Qt.SolidLine, Qt.RoundCap))
        for i in range(7):
            x = 26 + i * 5.4
            p.drawLine(QPointF(x, 68), QPointF(x + 2, 87))
    elif kind == "flow":
        path = QPainterPath()
        path.moveTo(29, 74)
        path.cubicTo(12, 86 + sw, 8, 48 + sw, 22, 42 + sw)
        path.cubicTo(18, 56 + sw, 28, 62 + sw, 32, 70)
        path.closeSubpath()
        _path_fill(p, path, _mix(light, "#FFFFFF", .4), line, 1.3)
        _soft_highlight(p, 18, 58 + sw, 6, 16)
    elif kind == "fan":
        for a in range(-42, 43, 21):
            r = math.radians(a)
            x, y = 25 + math.cos(r + math.pi) * 13, 66 + math.sin(r + math.pi) * 13
            path = QPainterPath()
            path.moveTo(30, 74)
            path.quadTo(x - 3, y - 4, x, y)
            path.quadTo(x + 4, y - 2, 30, 74)
            _path_fill(p, path, GOLD_LIGHT if a % 42 else GOLD, GOLD_DARK, 1.0)
    elif kind == "fluffy":
        _wool_mass(p, 22, 67 + sw * .3, 9, 8, light, "#FFFFFF", shade, line, n=9, bulge=.34)


# ---------------------------------------------------------------- 五官
def _zodiac_eyes(p: QPainter, st: dict, pose: Pose, cy: float):
    dark = _mix(st["iris"], "#181016", .62)
    closed = pose.blink > .6 or pose.sleeping
    ey = cy + 1
    for sign in (-1, 1):
        cx = 50 + sign * 13.0
        if closed:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_c(dark), 2.2, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(cx - 5.2, ey - 4, 10.4, 9), 20 * 16, 140 * 16)
        else:
            h = 11.2 * (1 - pose.blink * .85)
            _ellipse_grad(p, cx, ey, 10.0, h, _mix(dark, "#9C8790", .30), dark, "#191217")
            _ellipse(p, cx - 1.9, ey - 2.7, 3.8, 4.2, "#FFFFFF")
            _ellipse(p, cx + 2.3, ey + 2.8, 1.9, 2.0, "#FFFFFF", alpha=215)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_c(dark, 205), 1.05, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(cx - 5.4, ey - 6.2, 10.8, 8), 25 * 16, 130 * 16)
            p.setPen(QPen(_c(dark, 215), 1.05, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx + sign * 4.6, ey - 5.1), QPointF(cx + sign * 6.9, ey - 7.0))
            p.drawLine(QPointF(cx + sign * 2.8, ey - 6.0), QPointF(cx + sign * 4.2, ey - 8.0))
    p.setBrush(QBrush(_c(st["blush"], 150)))
    p.setPen(Qt.NoPen)
    for sign in (-1, 1):
        p.drawEllipse(QRectF(50 + sign * 20 - 5, cy + 8.5, 10, 5.8))


def _zodiac_snout(p: QPainter, st: dict, pose: Pose, cy: float):
    kind = st["snout"]
    dark = _mix(st["iris"], "#4A343A", .60)
    my = cy + 12
    if kind == "muzzle":
        _ellipse_grad(p, 50, my + 1, 19, 11, "#FFFFFF",
                      _mix(st["fur_light"], "#FFFFFF", .55), _mix(st["fur_shade"], "#FFFFFF", .4))
        for sign in (-1, 1):
            _ellipse(p, 50 + sign * 3.4, my - 1, 2.4, 2.0, _mix(dark, "#9B7575", .35), alpha=215)
    elif kind == "pig_nose":
        _ellipse_grad(p, 50, my, 12, 8, "#FFE2DF", "#F4A9AC", "#D9848B", "#B9767C", lw=.8)
        for sign in (-1, 1):
            _ellipse(p, 50 + sign * 2.5, my, 1.8, 3.0, "#C87D85")
    elif kind == "beak":
        path = QPainterPath()
        path.moveTo(45.5, my - 1)
        path.quadTo(50, my - 3, 54.5, my - 1)
        path.quadTo(50, my + 5, 45.5, my - 1)
        _path_fill(p, path, "#F2804F", "#C85E39", 1.0)
        p.setBrush(QBrush(_c("#FFC79B", 175)))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(48, my - 1.6, 4, 1.8))
    else:
        _ellipse(p, 50, my - .5, 3.8, 2.7, _mix(st["iris"], "#C98B8E", .45), alpha=215)
    if kind == "whisker":
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_c(st["line"], 150), .8, Qt.SolidLine, Qt.RoundCap))
        for sign in (-1, 1):
            for dy in (-2, 1.5):
                p.drawLine(QPointF(50 + sign * 15, my + dy),
                           QPointF(50 + sign * 25, my + dy * 1.8 - 1))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_c(dark, 220), 1.3, Qt.SolidLine, Qt.RoundCap))
    if pose.sleeping:
        p.drawArc(QRectF(47, my + 3, 6, 4), 190 * 16, 160 * 16)
    elif pose.state == STATE_HAPPY:
        p.setBrush(QBrush(_c("#E98A94", 230)))
        path = QPainterPath()
        path.moveTo(46, my + 3)
        path.quadTo(50, my + 9.5, 54, my + 3)
        path.quadTo(50, my + 5, 46, my + 3)
        p.drawPath(path)
    elif pose.state == STATE_LOW:
        p.drawArc(QRectF(47, my + 5, 6, 4), 20 * 16, 140 * 16)
    else:
        p.drawArc(QRectF(46, my + 2, 4, 4), 200 * 16, 140 * 16)
        p.drawArc(QRectF(50, my + 2, 4, 4), 200 * 16, 140 * 16)


# ---------------------------------------------------------------- 装扮
def draw_accessories(p: QPainter, pose: Pose, pal: dict, eq: dict):
    line = pal["line"]
    if eq.get("cape") == "星星披风":
        path = QPainterPath()
        path.moveTo(36, 60)
        path.quadTo(50, 64, 64, 60)
        path.lineTo(69, 84)
        path.quadTo(50, 90, 31, 84)
        path.closeSubpath()
        _path_fill(p, path, "#A9B8F0", "#7E90D8", 1.3)
        p.setBrush(QBrush(_c("#FFF3B8")))
        p.setPen(Qt.NoPen)
        for x, y in [(40, 72), (56, 77), (48, 83)]:
            star = QPainterPath()
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                r = 2.6 if i % 2 == 0 else 1.2
                pt = QPointF(x + math.cos(a) * r, y + math.sin(a) * r)
                if i == 0:
                    star.moveTo(pt)
                else:
                    star.lineTo(pt)
            star.closeSubpath()
            p.drawPath(star)
    scarf = eq.get("scarf")
    if scarf and scarf != "无":
        col = "#FFF3E3" if scarf == "奶白围巾" else "#F6B87C"
        p.setBrush(QBrush(_c(col)))
        p.setPen(_pen(line, 1.1))
        p.drawRoundedRect(QRectF(37, 60, 26, 7), 3, 3)
        path = QPainterPath()
        path.moveTo(60, 64)
        path.lineTo(65, 64)
        path.lineTo(63, 74)
        path.lineTo(57, 73)
        path.closeSubpath()
        _path_fill(p, path, col, line, 1.0)
    bow = eq.get("bow")
    if bow and bow != "无":
        col = "#F6A6BC" if bow == "粉色结" else "#9CC6EF"
        for sign in (-1, 1):
            path = QPainterPath()
            path.moveTo(50 + sign * 20, 31)
            path.lineTo(50 + sign * 29, 26)
            path.lineTo(50 + sign * 29, 37)
            path.closeSubpath()
            _path_fill(p, path, col, line, 1.0)
        _ellipse(p, 70, 31.5, 5, 5, col, line, 1.0)
    hat = eq.get("hat")
    if hat == "草莓帽":
        path = QPainterPath()
        path.moveTo(34, 30)
        path.quadTo(50, 5, 66, 30)
        path.closeSubpath()
        _path_fill(p, path, "#F49AA9", "#D97C8E", 1.3)
        p.setBrush(QBrush(_c("#FFFFFF")))
        p.setPen(Qt.NoPen)
        for x, y in [(43, 25), (55, 19), (59, 27)]:
            p.drawEllipse(QRectF(x - 1.4, y - 1.4, 2.8, 2.8))
        p.setBrush(QBrush(_c("#8FCB9B")))
        p.drawEllipse(QRectF(47, 11, 7, 4))
        p.setPen(_pen(line, 1.0))
        p.drawLine(QPointF(50, 14), QPointF(50, 9))
        p.setPen(_pen(line, 1.2))
        p.drawLine(QPointF(32, 30), QPointF(68, 30))
    elif hat == "贝雷帽":
        _ellipse(p, 50, 22, 34, 15, "#B9A6DE", "#8E7CBB", 1.3)
        _ellipse(p, 54, 15, 5, 5, "#8E7CBB")
        p.setPen(_pen(line, 1.2))
        p.drawLine(QPointF(34, 29), QPointF(66, 29))
    elif hat == "睡帽":
        path = QPainterPath()
        path.moveTo(34, 30)
        path.quadTo(52, 9, 66, 17)
        path.quadTo(58, 23, 66, 30)
        path.closeSubpath()
        _path_fill(p, path, "#AFCAF0", "#88A6D6", 1.3)
        _ellipse(p, 66, 16, 8, 8, "#FFFFFF", "#88A6D6", 1.1)
        p.setPen(_pen(line, 1.2))
        p.drawLine(QPointF(33, 30), QPointF(67, 30))


def draw_toy(p: QPainter, pose: Pose):
    if not pose.playing:
        return
    bx = 78 + math.sin(pose.t * 6) * 4
    by = 80 - abs(math.sin(pose.t * 6)) * 10
    if pose.toy == "ball":
        _ellipse_grad(p, bx, by, 13, 13, "#FFE1E7", "#F6A9B8", "#D98A9C", "#D98A9C")
        p.setBrush(Qt.NoBrush)
        p.setPen(_pen("#FFFFFF", 1.2))
        p.drawArc(QRectF(bx - 6, by - 6, 12, 12), 30 * 16, 120 * 16)
    else:
        p.setBrush(Qt.NoBrush)
        p.setPen(_pen("#EFA9C0", 3))
        p.drawEllipse(QRectF(bx - 8, by - 8, 16, 16))
        for a in range(0, 360, 60):
            r = math.radians(a)
            _ellipse(p, bx + math.cos(r) * 9, by + math.sin(r) * 9, 5, 5, "#FBC9D8")


# ---------------------------------------------------------------- 十二生肖统一骨架
def draw_zodiac_body(p: QPainter, key: str, pose: Pose, eq: dict):
    st = zodiac_style(key)
    fur, light, shade, line = st["fur"], st["fur_light"], st["fur_shade"], st["line"]
    fluffy = st.get("deco") == "curls" or key in ("zodiac_goat", "zodiac_rabbit", "zodiac_dog")
    head_dy = 2 if pose.sleeping else 0
    swing = math.sin(pose.step) * 3 if pose.moving else 0

    _zodiac_tail(p, st, pose)

    for sign in (-1, 1):                                              # 后腿 + 金蹄
        lx = 50 + sign * 13 + sign * swing * .3
        _ellipse_grad(p, lx, 86, 12, 9, light, fur, shade, line)
        _gold_hoof(p, lx, 89.6, 8.4, 3.6)

    body_y = 76 if not pose.sleeping else 79
    ry = 16.5 if not pose.sleeping else 13
    if fluffy:
        _wool_mass(p, 50, body_y, 22, ry, fur, light, shade, line, n=13, bulge=.25, phase=.3)
    else:
        _smooth_mass(p, 50, body_y, 22, ry, st)
    _ellipse(p, 50, body_y + 4, 23, ry * 1.02,
             _mix(st["fur_light"], "#FFFFFF", .55), alpha=200)
    _soft_highlight(p, 44, body_y - 7, 20, 11)

    for sign in (-1, 1):                                              # 前爪 + 金蹄
        p.save()
        p.translate(50 + sign * 21, 75)
        p.rotate(sign * (7 + swing))
        _ellipse_grad(p, 0, 5, 9, 11, light, fur, shade, line)
        _gold_hoof(p, 0, 9.5, 7.2, 3.4)
        p.restore()

    _zodiac_pattern(p, st, pose, 41 + head_dy)

    p.save()
    cy = 41 + head_dy
    p.translate(50, cy)
    p.rotate(pose.tilt * 8 + (4 if pose.state == STATE_LOW else 0))
    p.translate(-50, -cy)

    if fluffy:
        _wool_mass(p, 50, cy, 26, 22, fur, light, shade, line, n=13, bulge=.24, phase=.4)
    else:
        _smooth_mass(p, 50, cy, 26, 22, st)
    _zodiac_ears(p, st, pose, cy)
    _ellipse_grad(p, 50, cy + 3, 44, 35, "#FFFFFF",
                  _mix(fur, "#FFFFFF", .62), _mix(shade, "#FFFFFF", .35))
    _soft_highlight(p, 38, cy - 8, 17, 10)

    _zodiac_crown(p, st, pose, cy)                                    # 鎏金角冠 / 头饰
    _zodiac_mane(p, st, pose, cy)
    _zodiac_forehead(p, st, cy)

    _zodiac_eyes(p, st, pose, cy)
    _zodiac_snout(p, st, pose, cy)

    if st.get("flower"):
        _flower(p, 70, cy - 7, pose, .9)

    _jewelry(p, st, pose, 60 + head_dy)
    p.save()
    p.translate(0, -4)
    draw_accessories(p, pose, {"line": line}, eq)
    p.restore()
    p.restore()


# ---------------------------------------------------------------- 主绘制
def draw_pet(p: QPainter, sp: str, pose: Pose, size: float,
             equipped: dict | None = None, mat: str = "无"):
    """在 (0,0,size,size) 区域内绘制一只生肖宠物。"""
    if sp not in ZODIAC_VARIANTS:
        sp = "zodiac_goat"
    pal = {"line": ZODIAC_VARIANTS[sp]["line"]}
    eq = equipped or {}
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.setOpacity(max(0.0, min(1.0, pose.alpha)))
    p.scale(size / 100.0, size / 100.0)

    draw_mat(p, mat, pose, pal)
    draw_ground_shadow(p, pal)

    # 整体动画变换（12 款共用同一套状态动画）
    bounce = 0.0
    if pose.state == STATE_HAPPY and pose.moving:
        bounce = -5.5 * abs(math.sin(pose.step * 1.5))
    elif pose.moving:
        bounce = -1.2 * abs(math.sin(pose.step))
    squash = 0.10 if pose.sleeping else (-0.05 if bounce < -3 else 0.0)
    breath = 0.018 * pose.breathe
    p.translate(50, 80)
    p.scale(pose.facing * (1 + squash + breath), 1 - squash * .7 - breath)
    if pose.state == STATE_HAPPY:
        p.rotate(math.sin(pose.t * 5) * 3)
    p.translate(-50, -80)
    p.translate(0, bounce)

    draw_zodiac_body(p, sp, pose, eq)
    draw_toy(p, pose)
    p.restore()
