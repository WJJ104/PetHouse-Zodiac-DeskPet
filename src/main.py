"""应用入口：单实例、启动选宠向导、装配核心/宠物管理/主面板。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import QSharedMemory
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from config import APP_NAME, APP_VERSION
from dialogs import PetPickerDialog
from game import AppCore
from main_window import MainWindow
from pet_manager import PetManager


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setQuitOnLastWindowClosed(False)   # 关面板后宠物与托盘继续存在

    guard = QSharedMemory("PetHouse_SingleInstance_Guard_v1")
    if not guard.create(1):
        QMessageBox.information(None, APP_NAME, "打卡小宠屋已经在运行啦，看看桌面或系统托盘~")
        return 0

    core = AppCore()
    pm = PetManager(core)

    def choose_pet():
        dlg = PetPickerDialog()
        dlg.exec()
        sp, name = dlg.result()   # 关闭向导时按当前选中的形象创建
        core.add_pet(sp, name)
        core.settings.first_run = False
        core.save()

    win = MainWindow(core, pm, on_first_run=choose_pet)
    pm.open_panel.connect(win.open_panel)

    if core.settings.first_run or not core.pets:
        choose_pet()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
