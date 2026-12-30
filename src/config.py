"""全局常量与应用路径配置。"""
from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "打卡小宠屋"
APP_ID = "PetHouse"
APP_VERSION = "1.0.0"
ORG_NAME = "PetHouseStudio"

# 开发模式：src/../ ；打包后：PyInstaller 的 _MEIPASS
if getattr(__import__("sys"), "frozen", False):
    ROOT = Path(getattr(__import__("sys"), "_MEIPASS"))
    IS_FROZEN = True
else:
    ROOT = Path(__file__).resolve().parent.parent
    IS_FROZEN = False

RESOURCE_DIR = ROOT / "resources"
ICON_DIR = RESOURCE_DIR / "icons"
SOUND_DIR = RESOURCE_DIR / "sounds"


def data_dir() -> Path:
    """用户数据目录：%APPDATA%/PetHouse，全部离线本地存储。"""
    base = os.environ.get("APPDATA") or str(Path.home())
    p = Path(base) / APP_ID
    p.mkdir(parents=True, exist_ok=True)
    return p


DATA_FILE = data_dir() / "data.json"
BACKUP_DIR = data_dir() / "backups"

# ---------- 宠物形象：十二生肖国风潮玩 ----------
# 统一美术：3D 盲盒 Q 版、头大身小短四肢、蓬松软绒、鎏金角冠/头饰、
# 金色兽蹄、中式璎珞（翡翠绿宝石 + 珍珠 + 红花 + 红流苏）、暖粉腮红、黑葡萄大眼。
# 12 款共用一套状态动画与渲染骨架，只替换配色、耳形、头饰、花纹、尾巴与专属粒子。
ZODIAC_VARIANTS = {
    "zodiac_rat": {
        "name": "金鼠纳福", "short": "小鼠", "tag": "机灵款",
        "personality": "机灵好奇，爱到处逛，很容易被鼠标吸引",
        "fur": "#DCD8D6", "fur_light": "#F6F3F1", "fur_shade": "#B6B0B2",
        "inner_ear": "#F3BFC6", "blush": "#F7AEB8", "iris": "#4B3B42", "line": "#8C7C80",
        "ears": "big_round", "crown": "ear_ring", "pattern": "none", "tail": "thin",
        "snout": "whisker", "gem": "#4FC08D", "flower": True, "deco": "none",
        "effect": "dot", "trigger": "pat", "speed": 1.25, "night": 1.0, "curious": True,
    },
    "zodiac_ox": {
        "name": "福牛敦敦", "short": "小牛", "tag": "敦厚款",
        "personality": "憨厚稳重，走路慢悠悠，完成任务最踏实",
        "fur": "#C99A6B", "fur_light": "#E7C39B", "fur_shade": "#A87548",
        "inner_ear": "#E7AAA7", "blush": "#F5A998", "iris": "#4A352C", "line": "#7E5B42",
        "ears": "side_round", "crown": "ox_horn", "pattern": "none", "tail": "tuft",
        "snout": "muzzle", "gem": "#46B486", "flower": False, "deco": "none",
        "effect": "caramel", "trigger": "task", "speed": 0.78, "night": 1.0, "curious": False,
    },
    "zodiac_tiger": {
        "name": "虎虎生威", "short": "小虎", "tag": "元气款",
        "personality": "活泼威风，喜欢蹦跳着跑动",
        "fur": "#F5AC57", "fur_light": "#FFD398", "fur_shade": "#D98336",
        "inner_ear": "#F6C2B4", "blush": "#F69F96", "iris": "#4B352A", "line": "#8A5A34",
        "ears": "small_round", "crown": "wang", "pattern": "tiger", "tail": "stripe",
        "snout": "whisker", "gem": "#3FB58B", "flower": False, "deco": "none",
        "effect": "sun", "trigger": "happy", "speed": 1.25, "night": 1.0, "curious": False,
    },
    "zodiac_rabbit": {
        "name": "玉兔呈祥", "short": "小兔", "tag": "温柔款",
        "personality": "温柔乖巧，爱蹦跳，身边总有云絮",
        "fur": "#FFFCF6", "fur_light": "#FFFFFF", "fur_shade": "#E8DFDA",
        "inner_ear": "#F6D79A", "blush": "#F8B4BF", "iris": "#54424A", "line": "#9A8886",
        "ears": "long_gold", "crown": "none", "pattern": "none", "tail": "puff",
        "snout": "whisker", "gem": "#4ABD91", "flower": True, "deco": "none",
        "effect": "cloud", "trigger": "walk", "speed": 1.10, "night": 1.0, "curious": False,
    },
    "zodiac_dragon": {
        "name": "祥龙献瑞", "short": "小龙", "tag": "祥瑞款",
        "personality": "浪漫神气，夜里更灵动，庆祝时最闪亮",
        "fur": "#F7B874", "fur_light": "#FFE0B4", "fur_shade": "#D98A48",
        "inner_ear": "#F5C0B0", "blush": "#F79E94", "iris": "#4A322A", "line": "#8C5730",
        "ears": "small_round", "crown": "dragon_horn", "pattern": "scale", "tail": "flame",
        "snout": "whisker", "gem": "#2FB58C", "flower": True, "deco": "mane",
        "effect": "starlight", "trigger": "celebrate", "speed": 1.15, "night": 1.30, "curious": False,
    },
    "zodiac_snake": {
        "name": "灵蛇含珠", "short": "小蛇", "tag": "雅致款",
        "personality": "文静优雅，动作轻柔，爱静静打盹",
        "fur": "#FBF3E4", "fur_light": "#FFFFFF", "fur_shade": "#DFCEB4",
        "inner_ear": "#F2CFC5", "blush": "#F7B5B8", "iris": "#4E4046", "line": "#9B8876",
        "ears": "none", "crown": "snake_crown", "pattern": "scale", "tail": "coil",
        "snout": "none", "gem": "#48BE97", "flower": True, "deco": "none",
        "effect": "water", "trigger": "rest", "speed": 0.75, "night": 1.0, "curious": False,
    },
    "zodiac_horse": {
        "name": "骏马踏福", "short": "小马", "tag": "奔放款",
        "personality": "精力旺盛，爱四处探索，跑得最快",
        "fur": "#D9B489", "fur_light": "#F2D9B8", "fur_shade": "#B98A5E",
        "inner_ear": "#E8B8A9", "blush": "#F4A99B", "iris": "#4B382E", "line": "#856046",
        "ears": "point", "crown": "horse_crown", "pattern": "none", "tail": "flow",
        "snout": "muzzle", "gem": "#3DB487", "flower": False, "deco": "mane",
        "effect": "petal", "trigger": "walk", "speed": 1.42, "night": 1.0, "curious": False,
    },
    "zodiac_goat": {
        "name": "羊如意", "short": "小羊", "tag": "治愈款",
        "personality": "安静温柔，爱慢慢散步发呆",
        "fur": "#FFFDF8", "fur_light": "#FFFFFF", "fur_shade": "#E5DED6",
        "inner_ear": "#EFC6C8", "blush": "#F6B7BE", "iris": "#5A474C", "line": "#9B8C86",
        "ears": "side_round", "crown": "gold_horn", "pattern": "none", "tail": "puff",
        "snout": "none", "gem": "#3EBB8E", "flower": True, "deco": "curls",
        "effect": "cloudlet", "trigger": "walk", "speed": 0.85, "night": 1.0, "curious": False,
    },
    "zodiac_monkey": {
        "name": "灵猴献瑞", "short": "小猴", "tag": "俏皮款",
        "personality": "调皮好动，好奇心强，容易凑到鼠标边",
        "fur": "#C9A47F", "fur_light": "#E8CBA9", "fur_shade": "#A47C58",
        "inner_ear": "#F0B8AE", "blush": "#F7A6A6", "iris": "#48352E", "line": "#7E5B43",
        "ears": "big_round", "crown": "circlet", "pattern": "none", "tail": "curl",
        "snout": "muzzle", "gem": "#45BE92", "flower": False, "deco": "none",
        "effect": "pearl", "trigger": "happy", "speed": 1.30, "night": 1.0, "curious": True,
    },
    "zodiac_rooster": {
        "name": "金鸡报晓", "short": "小鸡", "tag": "早起款",
        "personality": "元气满满，最爱庆祝和报喜",
        "fur": "#FFD665", "fur_light": "#FFF0AE", "fur_shade": "#E9AB3D",
        "inner_ear": "#F7C79A", "blush": "#F8A7A0", "iris": "#4B372A", "line": "#9A7235",
        "ears": "none", "crown": "rooster_comb", "pattern": "feather", "tail": "fan",
        "snout": "beak", "gem": "#2DB489", "flower": False, "deco": "none",
        "effect": "feather", "trigger": "celebrate", "speed": 1.15, "night": 1.0, "curious": False,
    },
    "zodiac_dog": {
        "name": "瑞犬守福", "short": "小狗", "tag": "黏人款",
        "personality": "忠诚黏人，摸头时最开心",
        "fur": "#F3D8A4", "fur_light": "#FFF0C9", "fur_shade": "#D7B477",
        "inner_ear": "#EAB6A8", "blush": "#F8A9A1", "iris": "#4C3A31", "line": "#8E7048",
        "ears": "droop", "crown": "dog_crown", "pattern": "none", "tail": "fluffy",
        "snout": "muzzle", "gem": "#3DBA8B", "flower": True, "deco": "none",
        "effect": "candy", "trigger": "pat", "speed": 1.15, "night": 1.0, "curious": True,
    },
    "zodiac_pig": {
        "name": "福猪满满", "short": "小猪", "tag": "慵懒款",
        "personality": "慢悠悠爱打盹，福气满满",
        "fur": "#FBD3D3", "fur_light": "#FFE9E6", "fur_shade": "#E4AAA9",
        "inner_ear": "#F4ADB4", "blush": "#F6A5AA", "iris": "#554046", "line": "#A47E7E",
        "ears": "triangle", "crown": "ear_ring", "pattern": "none", "tail": "curl",
        "snout": "pig_nose", "gem": "#42BC90", "flower": False, "deco": "none",
        "effect": "plum", "trigger": "rest", "speed": 0.80, "night": 1.0, "curious": False,
    },
}

# 专属粒子特效的中文名（背包 / 向导展示用）
SPECIAL_EFFECTS = {
    "dot": "摸头时飘浅金小圆点", "caramel": "完成任务飘金色焦糖星光",
    "sun": "开心时冒暖黄太阳光点", "cloud": "走动时飘白色云絮",
    "starlight": "庆祝时冒银紫星光", "water": "休息时冒浅蓝水光",
    "petal": "走动时飘金色花瓣", "cloudlet": "走动时飘淡淡祥云卷",
    "pearl": "开心时冒珍珠光点", "feather": "庆祝时飘金色小绒羽",
    "candy": "摸头时飘粉色糖果碎", "plum": "休息时飘红梅花瓣",
    # 保留通用特效名，便于旧数据/自定义配置兼容
    "leaf": "走动时飘淡绿小叶子", "silver": "开心时飘银色小碎闪",
}
SPECIAL_TRIGGERS = {
    "walk": "走动", "happy": "开心", "rest": "休息",
    "task": "完成任务", "pat": "摸头", "celebrate": "庆祝",
}

# 12 生肖全部开局即可直接使用，无等级解锁门槛
SPECIES = {}
for _k, _v in ZODIAC_VARIANTS.items():
    SPECIES[_k] = {
        "name": _v["name"], "short": _v["short"], "unlock": 0,
        "desc": f"{_v['tag']} · {_v['personality']}",
        "effect": _v["effect"], "trigger": _v["trigger"], "personality": _v["personality"],
        "tag": _v["tag"],
    }

INITIAL_SPECIES = list(SPECIES)
PET_GROUPS = [
    ("十二生肖 · 瑞兽迎春（上）", list(ZODIAC_VARIANTS)[:6]),
    ("十二生肖 · 瑞兽迎春（下）", list(ZODIAC_VARIANTS)[6:]),
]

# 旧版本形象自动迁移到对应的生肖，保证老存档里的宠物不会消失
SPECIES_MIGRATION = {
    "rabbit": "zodiac_rabbit", "cat": "zodiac_tiger", "seal": "zodiac_snake",
    "squirrel": "zodiac_monkey", "sheep": "zodiac_goat", "shiba": "zodiac_dog",
    "sheep_cloud": "zodiac_goat", "sheep_peach": "zodiac_pig", "sheep_salt": "zodiac_snake",
    "sheep_caramel": "zodiac_ox", "sheep_matcha": "zodiac_rabbit", "sheep_star": "zodiac_dragon",
    "sheep_charcoal": "zodiac_rat", "sheep_spot": "zodiac_dog", "sheep_jade": "zodiac_goat",
    "sheep_sun": "zodiac_rooster",
}


# ---------- 状态 ----------
STATE_HAPPY = "happy"
STATE_IDLE = "idle"
STATE_SLEEPY = "sleepy"
STATE_LOW = "low"

STATE_SPEED = {  # 像素/秒（还会乘用户速度系数）
    STATE_HAPPY: 34.0,
    STATE_IDLE: 11.0,
    STATE_SLEEPY: 4.0,
    STATE_LOW: 5.0,
}

BUBBLES = {
    STATE_HAPPY: ["太棒啦！", "你超厉害！", "再一起加油呀", "好开心~"],
    STATE_IDLE: ["要不要看看待办？", "今天也慢慢来", "陪着你哦", "摸摸我吧~"],
    STATE_SLEEPY: ["累啦，休息一下吧", "打个盹儿…", "晚安，别熬太晚"],
    STATE_LOW: ["别拖延，我们慢慢做", "一件一件来就好", "我在这儿陪你"],
}

# ---------- 装扮 / 玩具 / 垫子 ----------
ACCESSORIES = {
    "hat": {"name": "小帽子", "slot": "hat", "level": 1, "price": 30, "options": ["无", "草莓帽", "贝雷帽", "睡帽"]},
    "scarf": {"name": "围巾", "slot": "scarf", "level": 2, "price": 40, "options": ["无", "奶白围巾", "橘纹围巾"]},
    "bow": {"name": "蝴蝶结", "slot": "bow", "level": 3, "price": 50, "options": ["无", "粉色结", "蓝色结"]},
    "cape": {"name": "小披风", "slot": "cape", "level": 6, "price": 80, "options": ["无", "星星披风"]},
}
MATS = ["无", "云朵垫", "格子垫", "荷叶垫", "星星垫"]
TOYS = {"ball": {"name": "皮球", "price": 0}, "wreath": {"name": "小花环", "price": 60}}

CATEGORIES = {"study": ("学习", "#6E9DB3"), "life": ("生活", "#E4A15C")}
PRIORITIES = {"high": ("高", "#F28482"), "mid": ("中", "#F3C977"), "low": ("低", "#8FCB9B")}

# ---------- 奖励规则 ----------
REWARD = {
    "task_high": (18, 12),
    "task_mid": (12, 8),
    "task_low": (8, 5),
    "focus_25": (20, 15),
    "feed_cost": 5,
    "pat_affection": 1,
    "feed_satiety": 22,
    "minigame_win": 3,
}

ACHIEVEMENTS = [
    {"id": "first_task", "name": "第一步", "desc": "完成第一个任务", "reward": 20},
    {"id": "task_10", "name": "小有成就", "desc": "累计完成 10 个任务", "reward": 40},
    {"id": "streak_3", "name": "连续打卡", "desc": "连续 3 天完成任务", "reward": 50},
    {"id": "streak_7", "name": "一周坚持", "desc": "连续 7 天完成任务", "reward": 100},
    {"id": "focus_1", "name": "初次专注", "desc": "完成 1 次番茄钟", "reward": 20},
    {"id": "focus_5", "name": "专注达人", "desc": "累计完成 5 次番茄钟", "reward": 60},
    {"id": "streak_focus_3", "name": "连续专注", "desc": "连续 3 天完成专注", "reward": 60},
    {"id": "affection_30", "name": "最好的朋友", "desc": "好感度达到 30", "reward": 50},
    {"id": "zodiac_first", "name": "生肖初见", "desc": "体验第一款生肖形象", "reward": 30},
    {"id": "zodiac_six", "name": "六合瑞兽", "desc": "体验过 6 款生肖形象", "reward": 60},
    {"id": "level_5", "name": "成长", "desc": "宠物达到 5 级", "reward": 40},
    {"id": "collect_zodiac", "name": "十二生肖收藏家", "desc": "集齐体验 12 款生肖形象", "reward": 150},
]

TICK_MS = 40          # 25 FPS 位置/动画更新
AUTOSAVE_MS = 15000   # 定期落盘
