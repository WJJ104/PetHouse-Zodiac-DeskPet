"""模块5 背包与装扮 / 设置面板。"""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QMessageBox, QScrollArea, QSlider,
    QVBoxLayout, QWidget,
)

from config import (
    ACCESSORIES, DATA_FILE, PET_GROUPS, MATS, SPECIAL_EFFECTS, SPECIES, TOYS,
    ZODIAC_VARIANTS,
)
from pet_renderer import Pose, draw_pet
from widgets import btn, card, hbox, label, section
from PySide6.QtGui import QPainter


class SpeciesPreview(QWidget):
    """形象库中的小尺寸静态预览。"""

    clicked = Signal()

    def __init__(self, species: str, size: int = 78, locked: bool = False):
        super().__init__()
        self.species, self.size, self.locked = species, size, locked
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setBrush(Qt.NoBrush)
        p.setPen(Qt.NoPen)
        pose = Pose(t=0.5, alpha=0.35 if self.locked else 1.0)
        draw_pet(p, self.species, pose, self.size, {}, "无")

    def mousePressEvent(self, _):
        self.clicked.emit()


class BagPanel(QWidget):
    def __init__(self, core, pet_manager=None):
        super().__init__()
        self.core = core
        self.pm = pet_manager
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.host = QWidget()
        self.lay = QVBoxLayout(self.host)
        self.lay.setContentsMargins(24, 20, 24, 20)
        self.lay.setSpacing(12)
        self.scroll.setWidget(self.host)
        root.addWidget(self.scroll)
        core.pets_changed.connect(self.refresh)
        core.stats_changed.connect(self.refresh)
        core.data_changed.connect(self.refresh)
        self.refresh()

    def current_id(self) -> str:
        return self.core.pets[0].id if self.core.pets else ""

    def refresh(self):
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        st = self.core.storage.state
        head = hbox(label("宠物背包", "Title"), 12,
                    label(f"金币 {st.wallet}　·　切换形象不会重置等级、好感与金币", "Muted"), stretch=True)
        self.lay.addLayout(head)

        # ---- 形象库：十二生肖 12 款全部可直接使用 ----
        c = card()
        c.layout().addWidget(section("十二生肖形象库（12 款 · 全部可直接选用，点击预览一键切换）"))
        for gname, keys in PET_GROUPS:
            c.layout().addWidget(label(gname, "Muted"))
            g = QGridLayout()
            g.setSpacing(10)
            for i, key in enumerate(keys):
                info = SPECIES[key]
                f = QFrame()
                f.setObjectName("Card")
                f.setStyleSheet("QFrame#Card{background:#FFFCFA;}")
                v = QVBoxLayout(f)
                v.setContentsMargins(8, 8, 8, 8)
                v.setSpacing(3)
                pv = SpeciesPreview(key, 84)
                pv.clicked.connect(lambda k=key: self.on_species(k, True))
                v.addWidget(pv, 0, Qt.AlignCenter)
                n = QLabel(info["short"])
                n.setAlignment(Qt.AlignCenter)
                n.setStyleSheet("font-size:11px;font-weight:bold;color:#5B4B4B;")
                v.addWidget(n)
                vinfo = ZODIAC_VARIANTS.get(key, {})
                desc = (vinfo.get("tag", "") + " · " + vinfo.get("personality", "")) if vinfo else info["desc"]
                d = QLabel(SPECIAL_EFFECTS.get(info.get("effect", ""), "") or desc)
                d.setObjectName("Muted")
                d.setAlignment(Qt.AlignCenter)
                d.setWordWrap(True)
                v.addWidget(d)
                b = btn("切换形象")
                b.clicked.connect(lambda _=False, k=key: self.core.switch_species(self.current_id(), k))
                v.addWidget(b)
                a = btn("再添加一只")
                a.clicked.connect(lambda _=False, k=key: self.core.add_pet(k))
                v.addWidget(a)
                g.addWidget(f, i // 4, i % 4)
            c.layout().addLayout(g)
        self.lay.addWidget(c)

        # ---- 桌面上的宠物 ----
        c = card()
        c.layout().addWidget(section("桌面上的宠物（可重复添加，多只同时游走）"))
        if not self.core.pets:
            c.layout().addWidget(label("还没有宠物", "Muted"))
        for p in self.core.pets:
            row = QHBoxLayout()
            name = QLineEdit(p.name)
            name.setFixedWidth(110)
            name.editingFinished.connect(lambda pid=p.id, e=name: self.core.rename_pet(pid, e.text()))
            row.addWidget(label("●", "Section"))
            row.addWidget(name)
            row.addWidget(label(f"{SPECIES[p.species]['short']}　Lv.{p.level}　好感 {p.affection}　"
                                f"饱腹 {p.satiety}", "Muted"))
            row.addStretch(1)
            v = btn("隐藏" if p.visible else "显示")
            v.clicked.connect(lambda _=False, pid=p.id, vis=p.visible:
                              self.pm.hide_pet(pid) if vis else self.pm.show_pet(pid))
            row.addWidget(v)
            rm = btn("移除")
            rm.clicked.connect(lambda _=False, pid=p.id: self.confirm_remove(pid))
            row.addWidget(rm)
            c.layout().addLayout(row)
        self.lay.addWidget(c)

        # ---- 装扮 ----
        c = card()
        c.layout().addWidget(section("装扮（等级解锁，购买后全程显示）"))
        for slot, info in ACCESSORIES.items():
            row = QHBoxLayout()
            row.setSpacing(6)
            row.addWidget(label(info["name"] + "："))
            for opt in info["options"]:
                owned = self.core.owns(slot, opt)
                current = any(p.equipped.get(slot) == opt for p in self.core.pets)
                text = opt + ("" if owned or opt == "无" else f"  {info['price']}金")
                b = btn("✓ " + text if current else text)
                b.setToolTip(f"需要 Lv.{info['level']}" if opt != "无" else "不穿戴")
                b.clicked.connect(lambda _=False, s=slot, o=opt, ow=owned, lv=info["level"]:
                                  self.on_accessory(s, o, ow, lv))
                row.addWidget(b)
            row.addStretch(1)
            c.layout().addLayout(row)
        self.lay.addWidget(c)

        # ---- 玩具 / 垫子 ----
        c = card()
        c.layout().addWidget(section("小玩具与垫子"))
        r1 = QHBoxLayout()
        r1.addWidget(label("玩具："))
        for key, info in TOYS.items():
            owned = key in st.owned_toys
            b = btn(f"玩 {info['name']}" if owned else f"购买 {info['name']}（{info['price']}金）")
            b.clicked.connect(lambda _=False, k=key, ow=owned: self.on_toy(k, ow))
            r1.addWidget(b)
        r1.addStretch(1)
        c.layout().addLayout(r1)
        r2 = QHBoxLayout()
        r2.addWidget(label("垫子："))
        for m in MATS:
            b = btn(("✓ " if any(p.mat == m for p in self.core.pets) else "") + m)
            b.clicked.connect(lambda _=False, mm=m: self.core.set_mat(self.current_id(), mm))
            r2.addWidget(b)
        r2.addStretch(1)
        c.layout().addLayout(r2)
        self.lay.addWidget(c)
        self.lay.addStretch(1)

    def on_species(self, key: str, unlocked: bool = True):
        if not self.core.pets:
            self.core.add_pet(key)
        else:
            self.core.switch_species(self.current_id(), key)

    def on_accessory(self, slot: str, opt: str, owned: bool, level: int):
        if opt != "无" and not owned:
            if not self.core.buy(f"{slot}:{opt}"):
                return
        self.core.equip(self.current_id(), slot, opt)
        self.refresh()

    def on_toy(self, key: str, owned: bool):
        if not owned:
            self.core.buy(f"toy:{key}")
            self.refresh()
            return
        for p in self.core.pets:
            self.core.play_toy(p.id, key)

    def confirm_remove(self, pid: str):
        if QMessageBox.question(self, "移除宠物", "确定移除这只宠物吗？其等级与好感不会转移到其他宠物。",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.core.remove_pet(pid)


# ============================================================ 设置
class SettingsPanel(QWidget):
    def __init__(self, core, open_panel=None, on_first_run=None):
        super().__init__()
        self.core = core
        self.open_panel = open_panel
        self.on_first_run = on_first_run
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(12)
        scroll.setWidget(host)
        root.addWidget(scroll)
        s = core.settings
        lay.addWidget(label("设置", "Title"))

        # 宠物设置
        c = card()
        c.layout().addWidget(section("宠物设置"))
        self.cb_wander = self._check(c, "开启自动游走（关闭后宠物固定在桌面某处）", s.auto_wander,
                                     lambda v: setattr(s, "auto_wander", v))
        c.layout().addWidget(self._slider_row("移动速度", 50, 200, int(s.move_speed * 100),
                                              lambda v: setattr(s, "move_speed", v / 100)))
        self.cb_fx = self._check(c, "开启粒子特效", s.effects, lambda v: setattr(s, "effects", v))
        c.layout().addWidget(self._slider_row("特效亮度", 30, 100, int(s.effect_brightness * 100),
                                              lambda v: setattr(s, "effect_brightness", v / 100)))
        c.layout().addWidget(self._slider_row("宠物大小", 70, 140, int(s.pet_scale * 100),
                                              lambda v: setattr(s, "pet_scale", v / 100)))
        c.layout().addWidget(self._slider_row("透明度", 50, 100, int(s.opacity * 100),
                                              lambda v: setattr(s, "opacity", v / 100)))
        self._check(c, "窗口置顶", s.always_on_top, lambda v: setattr(s, "always_on_top", v))
        lay.addWidget(c)

        # 提醒设置
        c = card()
        c.layout().addWidget(section("提醒设置"))
        self._check(c, "提示音", s.sound, lambda v: setattr(s, "sound", v))
        self._check(c, "任务临近截止提醒", s.task_reminder, lambda v: setattr(s, "task_reminder", v))
        lay.addWidget(c)

        # 外观与功能
        c = card()
        c.layout().addWidget(section("外观与功能"))
        row = QHBoxLayout()
        b1 = btn("切换宠物形象", True)
        b1.clicked.connect(lambda: self.open_panel("bag") if self.open_panel else None)
        b2 = btn("更换装扮")
        b2.clicked.connect(lambda: self.open_panel("bag") if self.open_panel else None)
        row.addWidget(b1)
        row.addWidget(b2)
        row.addStretch(1)
        c.layout().addLayout(row)
        self._check(c, "启用轻量便签模块", s.notes_enabled, lambda v: setattr(s, "notes_enabled", v))
        self._check(c, "启用石头剪刀布小游戏", s.minigame_enabled, lambda v: setattr(s, "minigame_enabled", v))
        lay.addWidget(c)

        # 数据
        c = card()
        c.layout().addWidget(section("数据（全部保存在本机，无需联网）"))
        c.layout().addWidget(label(str(DATA_FILE), "Muted"))
        row = QHBoxLayout()
        b = btn("本地备份")
        b.clicked.connect(self.do_backup)
        b2 = btn("从备份恢复")
        b2.clicked.connect(self.do_restore)
        b3 = btn("重置宠物数据")
        b3.clicked.connect(self.do_reset)
        for w in (b, b2, b3):
            row.addWidget(w)
        row.addStretch(1)
        c.layout().addLayout(row)
        lay.addWidget(c)
        lay.addStretch(1)

    def _check(self, parent, text: str, value: bool, setter):
        cb = QCheckBox(text)
        cb.setChecked(bool(value))
        cb.stateChanged.connect(lambda v: (setter(v == 2), self.commit()))
        parent.layout().addWidget(cb)
        return cb

    def _slider_row(self, name, lo, hi, value, setter):
        row = QHBoxLayout()
        lab = label(name)
        lab.setFixedWidth(70)
        row.addWidget(lab)
        sl = QSlider(Qt.Horizontal)
        sl.setRange(lo, hi)
        sl.setValue(value)
        val = label(str(value))
        val.setFixedWidth(34)
        sl.valueChanged.connect(lambda v: (val.setText(str(v)), setter(v), self.commit()))
        row.addWidget(sl, 1)
        row.addWidget(val)
        w = QWidget()
        w.setLayout(row)
        return w

    def commit(self):
        self.core.save()
        self.core.settings_changed.emit()

    def do_backup(self):
        path = self.core.backup()
        QMessageBox.information(self, "备份完成", f"已备份到：\n{path}")

    def do_restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择备份文件", "", "JSON (*.json)")
        if not path:
            return
        if self.core.restore(path):
            QMessageBox.information(self, "恢复完成", "数据已恢复，部分界面将自动刷新。")
            self.core.pets_changed.emit()
            self.core.tasks_changed.emit()
            self.core.notes_changed.emit()
            self.core.settings_changed.emit()
        else:
            QMessageBox.warning(self, "恢复失败", "文件格式不正确或已损坏。")

    def do_reset(self):
        if QMessageBox.question(self, "重置宠物数据", "将清空宠物、等级、金币、装扮与徽章（任务与便签保留）。确定吗？",
                                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        self.core.reset_pets()
        QMessageBox.information(self, "已重置", "宠物数据已清空，请重新选择一只宠物。")
        if self.on_first_run:
            self.on_first_run()
