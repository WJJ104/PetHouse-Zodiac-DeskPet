"""数据模型：全部可 JSON 序列化，便于本地存储。"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date, datetime
from typing import Any
import uuid

from config import MATS, SPECIES, SPECIES_MIGRATION


def uid() -> str:
    return uuid.uuid4().hex[:10]


def today() -> str:
    return date.today().isoformat()


@dataclass
class Pet:
    id: str = field(default_factory=uid)
    name: str = "团子"
    species: str = "zodiac_goat"
    level: int = 1
    exp: int = 0
    satiety: int = 70
    affection: int = 0
    x: int = -1                 # -1 表示首次由程序放置
    y: int = -1
    visible: bool = True
    wanders: bool = True
    equipped: dict = field(default_factory=lambda: {"hat": "无", "scarf": "无", "bow": "无", "cape": "无"})
    mat: str = "云朵垫"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Pet":
        valid = {f for f in cls.__dataclass_fields__}
        obj = cls(**{k: v for k, v in d.items() if k in valid})
        for slot in ("hat", "scarf", "bow", "cape"):
            obj.equipped.setdefault(slot, "无")
        if obj.mat not in MATS:
            obj.mat = "无"
        if obj.species not in SPECIES:
            # 旧版形象（经典 6 款 / 10 款小羊盲盒）自动迁移到对应生肖
            obj.species = SPECIES_MIGRATION.get(obj.species, "zodiac_goat")
        return obj


@dataclass
class Task:
    id: str = field(default_factory=uid)
    title: str = ""
    deadline: str = ""          # "YYYY-MM-DDTHH:MM" 或 ""
    priority: str = "mid"
    repeat: bool = False        # 每日打卡
    note: str = ""
    category: str = "study"
    done: bool = False
    done_date: str = ""         # 每日打卡任务按天记录完成状态
    reminded: bool = False
    created_date: str = field(default_factory=today)

    def is_done(self) -> bool:
        return self.done_date == today() if self.repeat else self.done

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        valid = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in valid})


@dataclass
class Note:
    id: str = field(default_factory=uid)
    text: str = "新便签"
    updated: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Note":
        valid = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in valid})


@dataclass
class Settings:
    auto_wander: bool = True
    move_speed: float = 1.0           # 0.5 ~ 2.0
    effects: bool = True
    effect_brightness: float = 0.8    # 0.3 ~ 1.0
    pet_scale: float = 1.0            # 0.7 ~ 1.4
    opacity: float = 1.0              # 0.5 ~ 1.0
    always_on_top: bool = True
    sound: bool = True
    task_reminder: bool = True
    notes_enabled: bool = True
    minigame_enabled: bool = True
    first_run: bool = True

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Settings":
        obj = cls()
        for k, v in (d or {}).items():
            if hasattr(obj, k):
                setattr(obj, k, v)
        return obj


@dataclass
class AppState:
    version: str = "1.0.0"
    wallet: int = 60
    pets: list = field(default_factory=list)             # list[dict]
    tasks: list = field(default_factory=list)            # list[dict]
    notes: list = field(default_factory=list)            # list[dict]
    settings: dict = field(default_factory=dict)
    unlocked_species: list = field(default_factory=lambda: [k for k, v in SPECIES.items() if v["unlock"] == 0])
    used_species: list = field(default_factory=list)     # 体验过的形象（生肖收藏成就）
    owned_items: list = field(default_factory=list)      # 已购买的装扮 key
    owned_toys: list = field(default_factory=lambda: ["ball"])
    achievements: list = field(default_factory=list)     # 已点亮 id
    claimed: list = field(default_factory=list)          # 已领取奖励 id
    stats: dict = field(default_factory=dict)            # {date: {"tasks": n, "focus": minutes, "focus_sessions": n}}
    counters: dict = field(default_factory=lambda: {"tasks": 0, "focus_sessions": 0})

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "AppState":
        valid = {f for f in cls.__dataclass_fields__}
        obj = cls(**{k: v for k, v in (d or {}).items() if k in valid})
        initial = [k for k, v in SPECIES.items() if v["unlock"] == 0]
        obj.unlocked_species = list(dict.fromkeys(initial + [k for k in (obj.unlocked_species or []) if k in SPECIES]))
        obj.used_species = [k for k in (obj.used_species or []) if k in SPECIES]
        if "ball" not in obj.owned_toys:
            obj.owned_toys.append("ball")
        return obj


def default_state() -> AppState:
    return AppState()
