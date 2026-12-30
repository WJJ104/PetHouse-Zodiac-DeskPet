"""离屏冒烟测试：不弹窗，验证各模块可构造、核心流程可跑通、无异常。

    python tools/smoke_test.py
使用临时数据文件，不会影响真实用户数据。
"""
from __future__ import annotations

import os
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from config import (  # noqa: E402
    ACHIEVEMENTS, INITIAL_SPECIES, SPECIAL_EFFECTS, SPECIES,
    SPECIES_MIGRATION, ZODIAC_VARIANTS,
)
from dialogs import PetPickerDialog, ReminderPopup  # noqa: E402
from game import AppCore  # noqa: E402
from main_window import MainWindow  # noqa: E402
from models import Task  # noqa: E402
from pet_manager import PetManager  # noqa: E402
from storage import Storage  # noqa: E402


def run():
    tmp = Path(tempfile.gettempdir()) / "pethouse_smoke" / "data.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    if tmp.exists():
        tmp.unlink()
    core = AppCore(Storage(tmp))
    pm = PetManager(core)
    win = MainWindow(core, pm)

    # 启动向导与提醒弹窗
    dlg = PetPickerDialog()
    assert dlg.result()[0] in INITIAL_SPECIES
    dlg.close()
    pop = ReminderPopup("冒烟测试提醒", False)
    pop.close()

    # 多宠物
    p1 = core.add_pet("zodiac_goat", "团子")
    p2 = core.add_pet("zodiac_tiger", "小虎")
    assert len(pm.windows) == 2, list(pm.windows)
    core.switch_species(p1.id, "zodiac_snake")
    assert core.pet(p1.id).species == "zodiac_snake"
    # 旧版形象自动迁移，老存档不丢宠物
    assert core.add_pet("rabbit").species == "zodiac_rabbit"
    core.remove_pet(core.pets[-1].id)
    assert all(v in SPECIES for v in SPECIES_MIGRATION.values())
    core.rename_pet(p1.id, "小云")
    assert core.pet(p1.id).name == "小云"

    # 任务
    t = Task(title="冒烟任务", priority="high", deadline="2030-01-01T21:00")
    core.add_task(t)
    assert len(core.today_tasks()) == 1
    core.postpone_task(t.id)
    core.complete_task(t.id)
    assert core.stat_today("tasks") == 1
    assert core.storage.state.counters["tasks"] == 1
    core.add_task(Task(title="删除我", priority="low"))
    tid = core.tasks[-1].id
    core.delete_task(tid)

    # 专注 / 便签 / 交互
    core.set_quiet(True)
    core.add_focus_minutes(25)
    core.focus_finished(25)
    core.set_quiet(False)
    n = core.add_note("记个要点")
    core.update_note(n.id, "改过的要点")
    core.delete_note(n.id)
    core.pat(p1.id)
    assert core.feed(p1.id)
    core.play_toy(p1.id, "ball")

    # 装扮 / 玩具 / 垫子
    assert core.buy("hat:草莓帽")
    core.equip(p1.id, "hat", "草莓帽")
    assert core.pet(p1.id).equipped["hat"] == "草莓帽"
    core.gain(0, 100)
    assert core.buy("toy:wreath")
    core.set_mat(p1.id, "星星垫")

    # 升级解锁 / 成就 / 领取
    core.gain(1200, 0)
    assert core.pet(p1.id).level >= 8
    assert all(k in core.storage.state.unlocked_species for k in SPECIES)
    core.check_achievements()
    for a in ACHIEVEMENTS:
        if a["id"] in core.storage.state.achievements:
            core.claim(a["id"])
    assert core.storage.state.achievements, "至少应点亮部分成就"

    # ---- 十二生肖 12 款全部可用：切换 / 渲染 / 专属特效 / 情景光效 ----
    assert len(ZODIAC_VARIANTS) == 12 and len(SPECIES) == 12
    assert len(INITIAL_SPECIES) == 12 and all(v["unlock"] == 0 for v in SPECIES.values())
    assert len(dlg.cards) == 12
    assert all(k in core.storage.state.unlocked_species for k in SPECIES)
    w = pm.windows[p1.id]
    for key in ZODIAC_VARIANTS:
        assert core.switch_species(p1.id, key), key
        assert core.pet(p1.id).species == key
        assert w._special_style()["effect"] in SPECIAL_EFFECTS
        for trig in ("walk", "happy", "rest", "task", "pat", "celebrate"):
            w.special_emit(trig, 2)
        w.repaint()
    # 情景庆祝特效（完成任务 / 升级 / 切换形象）
    for reason in ("task", "focus", "feed", "toy", "new", "switch"):
        w._on_celebrate(p1.id, reason)
    w._on_effect(p1.id, "star", "")
    w.repaint()
    assert "collect_zodiac" in core.storage.state.achievements, "集齐 12 生肖应点亮收藏家"
    from particles import ParticleSystem, SCENE_KINDS, SPECIAL_KINDS
    ps = ParticleSystem()
    for kind in SPECIAL_KINDS + SCENE_KINDS:
        ps.emit(kind, 2, 50, 50, 5)
    ps.update(0.1)
    from PySide6.QtGui import QImage, QPainter
    img = QImage(200, 200, QImage.Format_ARGB32)
    img.fill(0)
    qp = QPainter(img)
    ps.draw(qp)          # 12 种专属 + 2 种情景粒子全部可绘制
    qp.end()

    # 设置与数据
    core.settings.auto_wander = False
    core.settings_changed.emit()
    core.check_reminders()
    assert core.week_series("focus")
    b = core.backup(tmp.parent / "backup.json")
    assert b.exists()
    assert core.restore(b)

    # 所有页面 + 宠物窗口绘制
    for key in ("tasks", "focus", "notes", "stats", "bag", "achievements", "minigame", "settings"):
        win.open_panel(key)
    for w in pm.windows.values():
        w.repaint()
        w.say("冒烟测试")
        w.repaint()
    pm.hide_pet(p2.id)
    pm.show_pet(p2.id)
    core.remove_pet(p2.id)
    assert len(pm.windows) == 1
    core.save()
    win.close()
    print("SMOKE TEST OK: 所有模块构造与核心流程通过；数据文件", tmp)


if __name__ == "__main__":
    app = QApplication([])
    try:
        run()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    QTimer.singleShot(0, app.quit)
