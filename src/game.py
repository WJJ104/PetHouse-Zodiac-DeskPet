"""核心业务逻辑：数值、状态机、奖励、成就、解锁、提醒。

所有界面通过 AppCore 的信号联动，界面之间不直接互相调用。
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from PySide6.QtCore import QObject, Signal

from config import (
    ACHIEVEMENTS, ACCESSORIES, BUBBLES, MATS, REWARD,
    INITIAL_SPECIES, SPECIES, SPECIES_MIGRATION,
    STATE_HAPPY, STATE_IDLE, STATE_LOW, STATE_SLEEPY, TOYS, ZODIAC_VARIANTS,
)
from models import Note, Pet, Settings, Task, today
from storage import Storage


def exp_to_next(level: int) -> int:
    return 40 + (level - 1) * 25


class AppCore(QObject):
    # 通用刷新信号
    pets_changed = Signal()
    tasks_changed = Signal()
    notes_changed = Signal()
    stats_changed = Signal()
    settings_changed = Signal()
    data_changed = Signal()
    # 宠物表现信号
    celebrate = Signal(str, str)          # pet_id|""(=全部), 原因
    effect = Signal(str, str, str)        # pet_id|""(=全部), 特效类型, 气泡文字
    bubble = Signal(str, str)             # pet_id|"", 文字
    achievement = Signal(str)             # 成就 id
    toast = Signal(str)                   # 主界面轻提示
    # 任务提醒信号
    remind = Signal(str)                  # 提醒文字

    def __init__(self, storage: Optional[Storage] = None):
        super().__init__()
        self.storage = storage or Storage()
        self._load_models()

    def _load_models(self) -> None:
        """把 JSON 状态载入内存模型；恢复备份时复用，避免重复初始化 QObject。"""
        st = self.storage.state
        self.settings = Settings.from_dict(st.settings)
        self.pets: list[Pet] = [Pet.from_dict(d) for d in st.pets]
        self.tasks: list[Task] = [Task.from_dict(d) for d in st.tasks]
        self.notes: list[Note] = [Note.from_dict(d) for d in st.notes]
        self.happy_until: dict[str, datetime] = {}
        self.play_until: dict[str, datetime] = {}
        self.quiet = False                # 专注中：降低移动与特效
        self._reminded_ids: set[str] = set()
        self.check_unlocks(silent=True)
        self.check_achievements(silent=True)

    # ---------------- 持久化 ----------------
    def save(self) -> None:
        st = self.storage.state
        st.pets = [p.to_dict() for p in self.pets]
        st.tasks = [t.to_dict() for t in self.tasks]
        st.notes = [n.to_dict() for n in self.notes]
        st.settings = self.settings.to_dict()
        self.storage.save()

    def backup(self, target=None):
        self.save()
        return self.storage.backup(target)

    def restore(self, src) -> bool:
        ok = self.storage.restore(src)
        if ok:
            self._load_models()
            self.data_changed.emit()
        return ok

    def reset_pets(self) -> None:
        self.storage.reset_pets()
        st = self.storage.state
        self.pets = []
        self.settings.first_run = True
        st.settings = self.settings.to_dict()
        self.save()
        self.pets_changed.emit()
        self.data_changed.emit()

    # ---------------- 宠物 ----------------
    def pet(self, pid: str) -> Optional[Pet]:
        return next((p for p in self.pets if p.id == pid), None)

    def add_pet(self, species: str, name: str = "") -> Pet:
        if species not in SPECIES:
            species = SPECIES_MIGRATION.get(species, INITIAL_SPECIES[0])
        p = Pet(species=species, name=name or SPECIES[species]["short"])
        p.equipped = {k: "无" for k in ACCESSORIES}
        p.mat = self.pets[0].mat if self.pets else "云朵垫"
        self.pets.append(p)
        self._mark_used(species)
        self.save()
        self.pets_changed.emit()
        self.celebrate.emit(p.id, "new")
        return p

    def remove_pet(self, pid: str) -> None:
        self.pets = [p for p in self.pets if p.id != pid]
        self.save()
        self.pets_changed.emit()

    def rename_pet(self, pid: str, name: str) -> None:
        p = self.pet(pid)
        if p:
            p.name = name.strip() or p.name
            self.save()
            self.pets_changed.emit()

    def switch_species(self, pid: str, species: str) -> bool:
        if species not in SPECIES:
            return False
        p = self.pet(pid)
        if not p:
            return False
        p.species = species        # 不重置等级、好感、金币
        self._mark_used(species)
        self.save()
        self.pets_changed.emit()
        self.celebrate.emit(pid, "switch")
        return True

    def _mark_used(self, species: str) -> None:
        st = self.storage.state
        if species not in st.used_species:
            st.used_species.append(species)
        self.check_achievements()

    # ---------------- 数值 ----------------
    def gain(self, exp: int, coins: int, pid: str = "", reason: str = "") -> None:
        st = self.storage.state
        st.wallet += coins
        targets = [self.pet(pid)] if pid and self.pet(pid) else self.pets
        leveled = []
        for p in targets:
            if not p:
                continue
            p.exp += exp
            while p.exp >= exp_to_next(p.level):
                p.exp -= exp_to_next(p.level)
                p.level += 1
                leveled.append(p)
        self.check_unlocks()
        self.check_achievements()
        self.save()
        self.stats_changed.emit()
        self.pets_changed.emit()
        for p in leveled:
            self.bubble.emit(p.id, f"升级啦！Lv.{p.level}")
            self.effect.emit(p.id, "star", "")
        if reason:
            self.toast.emit(reason)

    def level_progress(self, p: Pet) -> tuple[int, int]:
        return p.exp, exp_to_next(p.level)

    def pat(self, pid: str) -> None:
        p = self.pet(pid)
        if not p:
            return
        p.affection += REWARD["pat_affection"]
        self.storage.state.stats.setdefault(today(), {"tasks": 0, "focus": 0, "focus_sessions": 0})
        self.effect.emit(pid, "heart", "蹭蹭~")
        self.check_achievements()
        self.save()
        self.pets_changed.emit()

    def feed(self, pid: str) -> bool:
        p = self.pet(pid)
        if not p or self.storage.state.wallet < REWARD["feed_cost"]:
            self.toast.emit("金币不够啦，完成任务或专注可以赚金币")
            return False
        self.storage.state.wallet -= REWARD["feed_cost"]
        p.satiety = min(100, p.satiety + REWARD["feed_satiety"])
        self.happy_until[pid] = datetime.now() + timedelta(seconds=8)
        self.effect.emit(pid, "star", "好好吃！")
        self.celebrate.emit(pid, "feed")
        self.save()
        self.pets_changed.emit()
        return True

    def play_toy(self, pid: str, toy: str) -> bool:
        if toy not in self.storage.state.owned_toys:
            return False
        self.play_until[pid] = datetime.now() + timedelta(seconds=3)
        self.effect.emit(pid, "sparkle", "玩得好开心！")
        self.celebrate.emit(pid, "toy")
        return True

    def buy(self, key: str) -> bool:
        """key 形如 'hat:草莓帽' / 'toy:wreath'。"""
        st = self.storage.state
        kind, _, value = key.partition(":")
        if kind in ACCESSORIES:
            info = ACCESSORIES[kind]
            if value not in info["options"] or value == "无":
                return False
            price, need = info["price"], info["level"]
            max_lv = max((p.level for p in self.pets), default=1)
            if max_lv < need:
                self.toast.emit(f"需要宠物达到 {need} 级")
                return False
        elif kind == "toy":
            price = TOYS.get(value, {}).get("price", 0)
        else:
            return False
        fkey = f"{kind}:{value}"
        if fkey in st.owned_items or (kind == "toy" and value in st.owned_toys):
            return False
        if st.wallet < price:
            self.toast.emit("金币不足，再攒攒吧")
            return False
        st.wallet -= price
        if kind == "toy":
            st.owned_toys.append(value)
        else:
            st.owned_items.append(fkey)
        self.save()
        self.toast.emit(f"已获得 {value}！")
        self.stats_changed.emit()
        return True

    def owns(self, slot: str, option: str) -> bool:
        return option == "无" or f"{slot}:{option}" in self.storage.state.owned_items

    def equip(self, pid: str, slot: str, option: str) -> None:
        p = self.pet(pid)
        if p and slot in p.equipped and self.owns(slot, option):
            p.equipped[slot] = option
            self.save()
            self.pets_changed.emit()
            self.effect.emit(pid, "sparkle", "")

    def set_mat(self, pid: str, mat: str) -> None:
        p = self.pet(pid)
        if p and mat in MATS:
            p.mat = mat
            self.save()
            self.pets_changed.emit()

    # ---------------- 任务 ----------------
    def add_task(self, t: Task) -> None:
        self.tasks.append(t)
        self.save()
        self.tasks_changed.emit()
        self.refresh_pet_states()

    def complete_task(self, tid: str) -> None:
        t = next((x for x in self.tasks if x.id == tid), None)
        if not t or t.is_done():
            return
        if t.repeat:
            t.done_date = today()
        else:
            t.done = True
        exp, coins = REWARD.get(f"task_{t.priority}", REWARD["task_mid"])
        st = self.storage.state
        d = st.stats.setdefault(today(), {"tasks": 0, "focus": 0, "focus_sessions": 0})
        d["tasks"] = d.get("tasks", 0) + 1
        st.counters["tasks"] = st.counters.get("tasks", 0) + 1
        self.gain(exp, coins, reason=f"任务完成 +{exp}经验 +{coins}金币")
        for p in self.pets:
            self.happy_until[p.id] = datetime.now() + timedelta(seconds=7)
        self.effect.emit("", "heart", "太棒啦！")
        self.celebrate.emit("", "task")
        self.tasks_changed.emit()
        self.check_achievements()
        self.refresh_pet_states()

    def postpone_task(self, tid: str) -> None:
        t = next((x for x in self.tasks if x.id == tid), None)
        if not t:
            return
        try:
            dt = datetime.fromisoformat(t.deadline) + timedelta(days=1)
        except (ValueError, TypeError):
            dt = datetime.now() + timedelta(days=1)
        t.deadline = dt.replace(hour=max(dt.hour, 9), minute=0).isoformat(timespec="minutes")
        t.reminded = False
        self._reminded_ids.discard(tid)
        self.save()
        self.tasks_changed.emit()
        self.toast.emit("已延后一天")

    def delete_task(self, tid: str) -> None:
        self.tasks = [x for x in self.tasks if x.id != tid]
        self.save()
        self.tasks_changed.emit()
        self.refresh_pet_states()

    def today_tasks(self) -> list[Task]:
        """看板保持简单：所有未完成事项都在「今日待办」，逾期会标红并把宠物推入低落状态。"""
        return [t for t in self.tasks if not t.is_done()]

    def done_tasks(self) -> list[Task]:
        return [t for t in self.tasks if t.is_done()]

    def overdue_count(self) -> int:
        n = 0
        now = datetime.now()
        for t in self.tasks:
            if t.is_done() or not t.deadline:
                continue
            try:
                if datetime.fromisoformat(t.deadline) < now:
                    n += 1
            except ValueError:
                pass
        return n

    # ---------------- 专注 ----------------
    def set_quiet(self, on: bool) -> None:
        self.quiet = on
        self.settings_changed.emit()

    def focus_finished(self, minutes: int) -> None:
        st = self.storage.state
        d = st.stats.setdefault(today(), {"tasks": 0, "focus": 0, "focus_sessions": 0})
        d["focus"] = d.get("focus", 0) + minutes
        d["focus_sessions"] = d.get("focus_sessions", 0) + 1
        st.counters["focus_sessions"] = st.counters.get("focus_sessions", 0) + 1
        exp, coins = REWARD["focus_25"]
        exp = max(6, round(exp * minutes / 25))
        coins = max(4, round(coins * minutes / 25))
        self.gain(exp, coins, reason=f"专注完成 +{exp}经验 +{coins}金币")
        for p in self.pets:
            self.happy_until[p.id] = datetime.now() + timedelta(seconds=9)
        self.celebrate.emit("", "focus")
        self.effect.emit("", "star", "你超厉害！")
        self.bubble.emit("", "休息一下，起身喝水、远眺一会儿吧")
        self.check_achievements()

    def add_focus_minutes(self, minutes: int) -> None:
        d = self.storage.state.stats.setdefault(today(), {"tasks": 0, "focus": 0, "focus_sessions": 0})
        d["focus"] = d.get("focus", 0) + minutes
        self.save()
        self.stats_changed.emit()

    # ---------------- 便签 ----------------
    def add_note(self, text: str = "新便签") -> Note:
        n = Note(text=text)
        self.notes.append(n)
        self.save()
        self.notes_changed.emit()
        return n

    def update_note(self, nid: str, text: str) -> None:
        n = next((x for x in self.notes if x.id == nid), None)
        if n:
            n.text = text
            n.updated = datetime.now().isoformat(timespec="seconds")
            self.save()
            self.notes_changed.emit()

    def delete_note(self, nid: str) -> None:
        self.notes = [x for x in self.notes if x.id != nid]
        self.save()
        self.notes_changed.emit()

    # ---------------- 状态机 ----------------
    def pet_state(self, pid: str) -> str:
        if datetime.now() < self.happy_until.get(pid, datetime.min):
            return STATE_HAPPY
        if self.overdue_count() >= 1:
            return STATE_LOW
        hour = datetime.now().hour
        d = self.storage.state.stats.get(today(), {})
        if hour >= 23 or hour < 6 or d.get("focus", 0) >= 100:
            return STATE_SLEEPY
        return STATE_IDLE

    def refresh_pet_states(self) -> None:
        """状态由任务数据推导，无需额外信号；此方法触发一次界面刷新。"""
        self.pets_changed.emit()

    def random_bubble(self, pid: str) -> str:
        import random
        return random.choice(BUBBLES[self.pet_state(pid)])

    def celebrate_burst(self, pid: str = "") -> None:
        self.effect.emit(pid, "heart", "太棒啦！")

    # ---------------- 成就 / 解锁 ----------------
    def check_unlocks(self, silent: bool = False) -> list[str]:
        """全部形象开局可用；此处只负责把旧存档的解锁列表补齐。"""
        st = self.storage.state
        missing = [k for k in SPECIES if k not in st.unlocked_species]
        if missing:
            st.unlocked_species.extend(missing)
            self.save()
            self.data_changed.emit()
        return []

    def _active_days(self, field: str) -> int:
        """计算连续天数（含今天或昨天起始）。"""
        stats = self.storage.state.stats
        days = {date.fromisoformat(d) for d, v in stats.items() if v.get(field, 0) > 0}
        cur = date.today()
        if cur not in days:
            cur = cur - timedelta(days=1)
        n = 0
        while cur in days:
            n += 1
            cur -= timedelta(days=1)
        return n

    def achievement_progress(self, aid: str) -> bool:
        st = self.storage.state
        c = st.counters
        max_lv = max((p.level for p in self.pets), default=1)
        max_aff = max((p.affection for p in self.pets), default=0)
        checks = {
            "first_task": lambda: c.get("tasks", 0) >= 1,
            "task_10": lambda: c.get("tasks", 0) >= 10,
            "streak_3": lambda: self._active_days("tasks") >= 3,
            "streak_7": lambda: self._active_days("tasks") >= 7,
            "focus_1": lambda: c.get("focus_sessions", 0) >= 1,
            "focus_5": lambda: c.get("focus_sessions", 0) >= 5,
            "streak_focus_3": lambda: self._active_days("focus_sessions") >= 3,
            "affection_30": lambda: max_aff >= 30,
            "zodiac_first": lambda: len(set(st.used_species) & set(SPECIES)) >= 1,
            "zodiac_six": lambda: len(set(st.used_species) & set(SPECIES)) >= 6,
            "level_5": lambda: max_lv >= 5,
            "collect_zodiac": lambda: len(set(st.used_species) & set(ZODIAC_VARIANTS)) >= 12,
        }
        return bool(checks.get(aid, lambda: False)())

    def check_achievements(self, silent: bool = False) -> list[str]:
        st = self.storage.state
        got = []
        for a in ACHIEVEMENTS:
            if a["id"] not in st.achievements and self.achievement_progress(a["id"]):
                st.achievements.append(a["id"])
                got.append(a["id"])
        if got:
            self.save()
            for aid in got:
                self.achievement.emit(aid)
                if not silent:
                    a = next(x for x in ACHIEVEMENTS if x["id"] == aid)
                    self.toast.emit(f"点亮徽章「{a['name']}」，可领取 {a['reward']} 金币")
        return got

    def claim(self, aid: str) -> bool:
        st = self.storage.state
        if aid in st.claimed or aid not in st.achievements:
            return False
        a = next((x for x in ACHIEVEMENTS if x["id"] == aid), None)
        if not a:
            return False
        st.claimed.append(aid)
        st.wallet += a["reward"]
        self.save()
        self.stats_changed.emit()
        self.toast.emit(f"领取成功 +{a['reward']} 金币")
        return True

    # ---------------- 提醒 ----------------
    def check_reminders(self) -> None:
        if not self.settings.task_reminder:
            return
        now = datetime.now()
        for t in self.tasks:
            if t.is_done() or not t.deadline or t.id in self._reminded_ids:
                continue
            try:
                dt = datetime.fromisoformat(t.deadline)
            except ValueError:
                continue
            delta = (dt - now).total_seconds()
            if -60 <= delta <= 15 * 60:
                self._reminded_ids.add(t.id)
                self.remind.emit(f"「{t.title}」即将到期，加油完成它！")
                self.bubble.emit("", "快到截止时间啦~")
        # 每日打卡任务跨天重置提醒标记
        if self._reminded_ids and now.hour == 0 and now.minute < 2:
            self._reminded_ids.clear()

    # ---------------- 统计 ----------------
    def stat_today(self, key: str) -> int:
        return int(self.storage.state.stats.get(today(), {}).get(key, 0))

    def week_series(self, key: str) -> list[tuple[str, int]]:
        out = []
        for i in range(6, -1, -1):
            d = (date.today() - timedelta(days=i)).isoformat()
            out.append((d[5:], int(self.storage.state.stats.get(d, {}).get(key, 0))))
        return out

    def minigame_result(self, win: bool) -> None:
        if win:
            self.storage.state.wallet += REWARD["minigame_win"]
            self.save()
            self.toast.emit(f"赢啦！+{REWARD['minigame_win']} 金币")
            self.stats_changed.emit()
