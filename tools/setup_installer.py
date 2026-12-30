# -*- coding: utf-8 -*-
"""打卡小宠屋 · Windows 10/11 自解压安装向导。

载荷格式： [PyInstaller onefile exe][ZIP 数据][b"PHSETUP1"][uint64 zip 字节数]
运行时从自身尾部读回 ZIP，解压到用户选择的目录，并创建快捷方式、
开机自启项与「添加或删除程序」卸载入口。不依赖 Inno Setup。

命令行（无人值守，用于部署/自检）：
    PetHouse_Setup_1.0.0.exe --silent --dir D:\\PetHouse
        [--desktop] [--startup] [--no-register] [--run]
"""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
import winreg
import zipfile
from pathlib import Path

APP_NAME = "打卡小宠屋"
APP_VERSION = "1.0.0"
PUBLISHER = "PetHouse Studio"
EXE_NAME = "PetHouse.exe"
UNINSTALL_EXE = "Uninstall.exe"
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PetHouse"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
MAGIC = b"PHSETUP1"
FOOTER_SIZE = 16

GOLD = "#C8A24A"
DARK = "#4A3A28"
MUTED = "#8C7B68"
CREAM = "#FDF8EF"
BORDER = "#E8DCC5"
RED = "#B4453C"


# --------------------------------------------------------------------------- 载荷

def self_exe() -> Path:
    return Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve()


def load_payload() -> io.BytesIO:
    """读取附加在本 exe 尾部的 ZIP 数据。"""
    exe = self_exe()
    size = exe.stat().st_size
    if size < FOOTER_SIZE:
        raise RuntimeError("安装包不完整（文件过小）")
    with exe.open("rb") as f:
        f.seek(size - FOOTER_SIZE)
        tail = f.read(FOOTER_SIZE)
        if tail[:8] != MAGIC:
            raise RuntimeError("安装包不完整（缺少载荷标记）")
        length = int.from_bytes(tail[8:], "little")
        start = size - FOOTER_SIZE - length
        if length <= 0 or start < 0:
            raise RuntimeError("安装包不完整（载荷长度异常）")
        f.seek(start)
        data = f.read(length)
    if len(data) != length or data[:2] != b"PK":
        raise RuntimeError("安装包载荷已损坏")
    return io.BytesIO(data)


def default_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "PetHouse"


# --------------------------------------------------------------------------- 系统接入

def _ps1_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def create_shortcut(lnk: Path, exe: Path, workdir: Path, desc: str) -> bool:
    """通过 WScript.Shell COM 创建 .lnk；脚本写 UTF-8 BOM 以兼容中文路径。"""
    script = (
        "$ErrorActionPreference = 'Stop'\n"
        "$ws = New-Object -ComObject WScript.Shell\n"
        f"$s = $ws.CreateShortcut({_ps1_quote(str(lnk))})\n"
        f"$s.TargetPath = {_ps1_quote(str(exe))}\n"
        f"$s.WorkingDirectory = {_ps1_quote(str(workdir))}\n"
        f"$s.IconLocation = {_ps1_quote(str(exe) + ',0')}\n"
        f"$s.Description = {_ps1_quote(desc)}\n"
        "$s.Save()\n"
    )
    tmp = Path(tempfile.gettempdir()) / "pethouse_shortcut.ps1"
    tmp.write_bytes(b"\xef\xbb\xbf" + script.encode("utf-8"))
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(tmp)],
            capture_output=True, timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return r.returncode == 0 and lnk.exists()
    except Exception:
        return False
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


def shortcut_paths() -> tuple[Path, Path]:
    appdata = Path(os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming"))
    programs = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    desktop = Path.home() / "Desktop"
    if not desktop.is_dir():
        desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "桌面"
    return desktop / f"{APP_NAME}.lnk", programs / f"{APP_NAME}.lnk"


def write_registry(install_dir: Path, size_kb: int, startup: bool) -> None:
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_WRITE) as k:
        values = {
            "DisplayName": APP_NAME,
            "DisplayVersion": APP_VERSION,
            "Publisher": PUBLISHER,
            "InstallLocation": str(install_dir),
            "DisplayIcon": f"{install_dir / EXE_NAME},0",
            "UninstallString": f'"{install_dir / UNINSTALL_EXE}"',
        }
        for name, value in values.items():
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, size_kb)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
    if startup:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_WRITE) as k:
            winreg.SetValueEx(k, "PetHouse", 0, winreg.REG_SZ, f'"{install_dir / EXE_NAME}"')


# --------------------------------------------------------------------------- 安装逻辑

def install(payload: io.BytesIO, target: Path, desktop: bool = True,
            startup: bool = False, register: bool = True, progress=None) -> dict:
    """解压 + 建立快捷方式/注册表，返回统计信息；progress(percent, filename)。"""
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    with zipfile.ZipFile(payload) as zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        if not infos:
            raise RuntimeError("安装包载荷为空")
        count = len(infos)
        total_bytes = sum(i.file_size for i in infos)
        for idx, info in enumerate(infos, 1):
            dest = target / info.filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, dest.open("wb") as out:
                shutil.copyfileobj(src, out, 256 * 1024)
            if progress:
                progress(min(99, int(idx * 100 / count)), info.filename.replace("\\", "/"))
    exe = target / EXE_NAME
    if not exe.is_file():
        raise RuntimeError("安装内容缺少 PetHouse.exe，可能已损坏")

    desktop_lnk, menu_lnk = shortcut_paths()
    made = 0
    if register:
        if create_shortcut(menu_lnk, exe, target, APP_NAME):
            made += 1
        if desktop and create_shortcut(desktop_lnk, exe, target, APP_NAME):
            made += 1
        write_registry(target, max(1, total_bytes // 1024), startup)
    if progress:
        progress(100, "安装完成")
    return {"files": count, "bytes": total_bytes, "shortcuts": made, "dir": str(target)}


def silent_main(payload: io.BytesIO, argv: list[str]) -> int:
    def arg(name: str, default=None):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default

    target = Path(arg("--dir", str(default_dir())))
    try:
        info = install(
            payload, target,
            desktop="--desktop" in argv,
            startup="--startup" in argv,
            register="--no-register" not in argv,
            progress=lambda p, n: None,
        )
    except Exception as exc:                                  # noqa: BLE001
        print(f"[PetHouse Setup] FAILED: {exc}", file=sys.stderr)
        return 2
    print(f"[PetHouse Setup] OK  files={info['files']}  bytes={info['bytes']}  "
          f"shortcuts={info['shortcuts']}  dir={info['dir']}")
    if "--run" in argv:
        subprocess.Popen([str(target / EXE_NAME)], cwd=str(target),
                         creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
    return 0


# --------------------------------------------------------------------------- 图形界面

QSS = f"""
QWidget {{ background: {CREAM}; color: {DARK};
          font-family: 'Microsoft YaHei', 'Segoe UI', sans-serif; font-size: 13px; }}
#Header {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #FFFDF7, stop:1 #F5E9D0); border-bottom: 1px solid {BORDER}; }}
#Brand {{ font-size: 23px; font-weight: 700; color: {DARK}; letter-spacing: 1px; }}
#Sub {{ color: {GOLD}; font-size: 10px; letter-spacing: 4px; font-weight: 600; }}
#Badge {{ background: {GOLD}; color: white; border-radius: 21px;
          font-size: 17px; font-weight: 700; }}
#Title {{ font-size: 19px; font-weight: 700; color: {DARK}; }}
#Hint {{ color: {MUTED}; font-size: 12px; }}
#Line {{ background: {BORDER}; }}
QLineEdit {{ border: 1px solid {BORDER}; border-radius: 8px; padding: 8px 10px;
             background: white; selection-background-color: {GOLD}; }}
QCheckBox {{ spacing: 8px; color: {DARK}; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {BORDER};
                        border-radius: 4px; background: white; }}
QCheckBox::indicator:checked {{ background: {GOLD}; border-color: {GOLD}; }}
QPushButton {{ border: 1px solid {BORDER}; border-radius: 8px; padding: 8px 18px;
               background: white; color: {DARK}; }}
QPushButton:hover {{ border-color: {GOLD}; color: {RED}; }}
QPushButton:disabled {{ color: #BDB2A2; border-color: #EFE7D9; }}
#Primary {{ background: {RED}; color: white; border: 1px solid {RED};
            font-size: 14px; font-weight: 700; padding: 10px 30px; border-radius: 9px; }}
#Primary:hover {{ background: #C6524A; color: white; }}
QProgressBar {{ border: 1px solid {BORDER}; border-radius: 8px; background: white;
                height: 16px; text-align: center; color: {DARK}; font-size: 11px; }}
QProgressBar::chunk {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                       stop:0 #E2C469, stop:1 {GOLD}); border-radius: 7px; }}
#Card {{ background: white; border: 1px solid {BORDER}; border-radius: 12px; }}
"""


def build_gui(payload: io.BytesIO) -> int:
    from PySide6.QtCore import Qt, QThread, Signal
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import (QApplication, QCheckBox, QFileDialog, QFrame,
                                  QHBoxLayout, QLabel, QLineEdit, QProgressBar,
                                  QPushButton, QStackedWidget, QVBoxLayout, QWidget)

    try:
        icon_path = Path(getattr(sys, "_MEIPASS", "")) / "icons" / "app.ico"
        app_icon = QIcon(str(icon_path)) if icon_path.is_file() else QIcon()
    except Exception:
        app_icon = QIcon()

    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei", 9))

    class Worker(QThread):
        advanced = Signal(int, str)
        done = Signal(bool, str)

        def __init__(self, dest: Path, desktop: bool, startup: bool):
            super().__init__()
            self.dest, self.desktop, self.startup = dest, desktop, startup

        def run(self):
            try:
                install(payload, self.dest, self.desktop, self.startup, True,
                        lambda p, n: self.advanced.emit(p, n))
                self.done.emit(True, "")
            except Exception as exc:                          # noqa: BLE001
                self.done.emit(False, str(exc))

    class Wizard(QWidget):
        def __init__(self):
            super().__init__()
            self.worker = None
            self.setWindowTitle(f"{APP_NAME} 安装向导 {APP_VERSION}")
            self.setWindowIcon(app_icon)
            self.setFixedSize(680, 490)
            self.setStyleSheet(QSS)
            self.setWindowFlags(Qt.Window | Qt.WindowMinimizeButtonHint | Qt.WindowCloseButtonHint)

            root = QVBoxLayout(self)
            root.setContentsMargins(0, 0, 0, 0)
            root.setSpacing(0)

            header = QFrame(objectName="Header")
            header.setFixedHeight(96)
            hl = QHBoxLayout(header)
            hl.setContentsMargins(30, 0, 30, 0)
            hl.setSpacing(16)
            badge = QLabel("宠", objectName="Badge")
            badge.setFixedSize(42, 42)
            badge.setAlignment(Qt.AlignCenter)
            hl.addWidget(badge)
            tb = QVBoxLayout()
            tb.setSpacing(2)
            brand = QLabel(APP_NAME, objectName="Brand")
            sub = QLabel("PET HOUSE  ·  SETUP", objectName="Sub")
            tb.addWidget(brand)
            tb.addWidget(sub)
            hl.addLayout(tb)
            hl.addStretch(1)
            ver = QLabel(f"v{APP_VERSION}", objectName="Hint")
            hl.addWidget(ver)
            root.addWidget(header)

            self.stack = QStackedWidget()
            root.addWidget(self.stack, 1)
            self.stack.addWidget(self._welcome())
            self.stack.addWidget(self._progress_page())
            self.stack.addWidget(self._done_page())

        def _welcome(self):
            page = QWidget()
            v = QVBoxLayout(page)
            v.setContentsMargins(38, 26, 38, 24)
            v.setSpacing(14)
            title = QLabel("把小宠屋安到你的桌面", objectName="Title")
            hint = QLabel("12 只国风生肖小宠陪你打卡、专注、记手账。数据只存在本机，无需联网。",
                          objectName="Hint")
            hint.setWordWrap(True)
            v.addWidget(title)
            v.addWidget(hint)
            v.addSpacing(4)

            card = QFrame(objectName="Card")
            cv = QVBoxLayout(card)
            cv.setContentsMargins(18, 16, 18, 16)
            cv.setSpacing(10)
            cv.addWidget(QLabel("安装位置"))
            row = QHBoxLayout()
            self.dir_edit = QLineEdit(str(default_dir()))
            browse = QPushButton("浏览…")
            browse.clicked.connect(self._browse)
            row.addWidget(self.dir_edit, 1)
            row.addWidget(browse)
            cv.addLayout(row)
            self.cb_desktop = QCheckBox("创建桌面快捷方式")
            self.cb_desktop.setChecked(True)
            self.cb_startup = QCheckBox("开机自动启动（可在任务管理器里关闭）")
            cv.addWidget(self.cb_desktop)
            cv.addWidget(self.cb_startup)
            v.addWidget(card)
            v.addStretch(1)

            line = QFrame(objectName="Line")
            line.setFixedHeight(1)
            v.addWidget(line)
            bottom = QHBoxLayout()
            note = QLabel("约 93 MB · Windows 10 及以上 · 无需管理员权限", objectName="Hint")
            self.btn_install = QPushButton("立即安装", objectName="Primary")
            self.btn_install.clicked.connect(self._start)
            bottom.addWidget(note)
            bottom.addStretch(1)
            bottom.addWidget(self.btn_install)
            v.addLayout(bottom)
            return page

        def _progress_page(self):
            page = QWidget()
            v = QVBoxLayout(page)
            v.setContentsMargins(38, 40, 38, 30)
            v.setSpacing(16)
            t = QLabel("正在安家…", objectName="Title")
            h = QLabel("正在把小宠和它的家当搬到你的电脑，请稍候。", objectName="Hint")
            self.bar = QProgressBar()
            self.bar.setValue(0)
            self.bar.setFixedHeight(18)
            self.file_label = QLabel("准备中…", objectName="Hint")
            self.file_label.setWordWrap(True)
            v.addWidget(t)
            v.addWidget(h)
            v.addSpacing(20)
            v.addWidget(self.bar)
            v.addWidget(self.file_label)
            v.addStretch(1)
            return page

        def _done_page(self):
            page = QWidget()
            v = QVBoxLayout(page)
            v.setContentsMargins(38, 40, 38, 30)
            v.setSpacing(16)
            t = QLabel("安装完成，欢迎回家", objectName="Title")
            self.done_hint = QLabel("现在可以开始挑一只生肖小宠，让它陪你打卡啦。", objectName="Hint")
            self.done_hint.setWordWrap(True)
            self.cb_run = QCheckBox("立即启动 打卡小宠屋")
            self.cb_run.setChecked(True)
            v.addWidget(t)
            v.addWidget(self.done_hint)
            v.addSpacing(10)
            v.addWidget(self.cb_run)
            v.addStretch(1)
            bottom = QHBoxLayout()
            bottom.addStretch(1)
            self.btn_done = QPushButton("完成", objectName="Primary")
            self.btn_done.clicked.connect(self._finish)
            bottom.addWidget(self.btn_done)
            v.addLayout(bottom)
            return page

        def _browse(self):
            d = QFileDialog.getExistingDirectory(self, "选择安装位置", self.dir_edit.text())
            if d:
                self.dir_edit.setText(str(Path(d) / "PetHouse"))

        def _start(self):
            dest = Path(self.dir_edit.text().strip() or str(default_dir()))
            self.dest = dest
            self.stack.setCurrentIndex(1)
            self.worker = Worker(dest, self.cb_desktop.isChecked(), self.cb_startup.isChecked())
            self.worker.advanced.connect(self._on_progress)
            self.worker.done.connect(self._on_done)
            self.worker.start()

        def _on_progress(self, value, name):
            self.bar.setValue(value)
            self.file_label.setText(name)

        def _on_done(self, ok, err):
            if not ok:
                self.stack.setCurrentIndex(0)
                self.file_label.setText("")
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.critical(self, "安装失败", f"无法完成安装：\n{err}")
                return
            self.stack.setCurrentIndex(2)
            self.done_hint.setText(f"已安装到 {self.dest}\n现在可以开始挑一只生肖小宠，让它陪你打卡啦。")

        def _finish(self):
            if self.cb_run.isChecked():
                try:
                    subprocess.Popen([str(self.dest / EXE_NAME)], cwd=str(self.dest),
                                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
                except OSError:
                    pass
            self.close()

        def closeEvent(self, event):
            if self.worker and self.worker.isRunning():
                from PySide6.QtWidgets import QMessageBox
                if QMessageBox.question(self, "正在安装", "安装尚未完成，确定要退出吗？") != QMessageBox.Yes:
                    event.ignore()
                    return
                self.worker.terminate()
            event.accept()

    win = Wizard()
    win.show()
    return app.exec()


# --------------------------------------------------------------------------- 入口

def main() -> int:
    payload = load_payload()
    if "--silent" in sys.argv:
        return silent_main(payload, sys.argv)
    return build_gui(payload)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                  # noqa: BLE001
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"安装程序无法启动：\n{exc}", "打卡小宠屋 安装向导", 0x10)
        except Exception:
            print(exc, file=sys.stderr)
        sys.exit(1)
