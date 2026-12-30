"""多宠物管理：桌面上可重复添加宠物，多个窗口同时存在、互不干扰。"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from pet_window import PetWindow


class PetManager(QObject):
    open_panel = Signal(str)

    def __init__(self, core):
        super().__init__()
        self.core = core
        self.windows: dict[str, PetWindow] = {}
        core.pets_changed.connect(self.sync)
        core.settings_changed.connect(self.refresh_all)
        self.sync()

    def sync(self):
        wanted = {p.id for p in self.core.pets if p.visible}
        for pid in list(self.windows):
            if pid not in wanted:
                w = self.windows.pop(pid)
                w.close()
                w.deleteLater()
        for p in self.core.pets:
            if p.id in wanted and p.id not in self.windows:
                w = PetWindow(self.core, p)
                w.open_panel.connect(self.open_panel)
                w.request_hide.connect(self.hide_pet)
                self.windows[p.id] = w
        for pid, w in self.windows.items():
            w.apply_settings()

    def refresh_all(self):
        for w in self.windows.values():
            w.apply_settings()

    def hide_pet(self, pid: str):
        p = self.core.pet(pid)
        if p:
            p.visible = False
            self.core.save()
            self.core.pets_changed.emit()

    def show_pet(self, pid: str):
        p = self.core.pet(pid)
        if p:
            p.visible = True
            self.core.save()
            self.core.pets_changed.emit()

    def hide_all(self):
        for w in self.windows.values():
            w.hide()

    def show_all(self):
        for w in self.windows.values():
            w.show()

    def celebrate_all(self):
        for w in self.windows.values():
            w.fade_in()
