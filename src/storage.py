"""本地 JSON 存储：原子写入、自动备份、导入导出、重置。"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from config import BACKUP_DIR, DATA_FILE
from models import AppState, default_state


class Storage:
    def __init__(self, path: Path = DATA_FILE):
        self.path = Path(path)
        self.state: AppState = default_state()
        self.load()

    def load(self) -> AppState:
        if self.path.exists():
            try:
                with self.path.open("r", encoding="utf-8") as f:
                    self.state = AppState.from_dict(json.load(f))
            except (json.JSONDecodeError, OSError, TypeError, ValueError):
                # 损坏时保留现场后回退到默认数据
                broken = self.path.with_suffix(".broken.json")
                try:
                    shutil.copy2(self.path, broken)
                except OSError:
                    pass
                self.state = default_state()
        return self.state

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(self.state.to_dict(), f, ensure_ascii=False, indent=2)
        tmp.replace(self.path)

    def backup(self, target: Path | None = None) -> Path:
        """生成本地备份文件并返回路径。"""
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = Path(target) if target else BACKUP_DIR / f"pethouse_backup_{stamp}.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.suffix.lower() != ".json":
            dest = dest.with_suffix(".json")
        self.save()
        shutil.copy2(self.path, dest)
        return dest

    def restore(self, src: Path) -> bool:
        try:
            with Path(src).open("r", encoding="utf-8") as f:
                data = json.load(f)
            AppState.from_dict(data)  # 校验结构
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return False
        self.state = AppState.from_dict(data)
        self.save()
        return True

    def reset_pets(self) -> None:
        """重置宠物数据（保留任务/便签/统计）。"""
        self.state.pets = []
        self.state.wallet = 60
        self.state.unlocked_species = []
        self.state.owned_items = []
        self.state.owned_toys = ["ball"]
        self.state.achievements = []
        self.state.claimed = []
        self.state.used_species = []
        from config import INITIAL_SPECIES
        self.state.unlocked_species = list(INITIAL_SPECIES)
        self.save()
