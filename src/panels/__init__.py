"""主面板功能页面。"""
from .tasks_focus import TaskPanel, FocusPanel
from .notes_stats import NotesPanel, StatsPanel
from .bag_settings import BagPanel, SettingsPanel
from .achievements_game import AchievementPanel, MiniGamePanel

__all__ = [
    "TaskPanel", "FocusPanel", "NotesPanel", "StatsPanel",
    "BagPanel", "SettingsPanel", "AchievementPanel", "MiniGamePanel",
]
