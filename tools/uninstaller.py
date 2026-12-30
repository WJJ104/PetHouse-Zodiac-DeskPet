# -*- coding: utf-8 -*-
"""打卡小宠屋 · 轻量卸载器（不依赖 Qt / 第三方库）。

安装时放在程序目录，由「添加或删除程序」或开始菜单调用。
先把自身复制到临时目录再执行清理，避免 exe 被占用导致目录删不干净。
注意：用户数据保存在 %APPDATA%\\PetHouse，卸载时保留。
"""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import winreg
from pathlib import Path

APP_NAME = "打卡小宠屋"
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PetHouse"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_LNK = "PetHouse"


def msg(text: str, title: str = APP_NAME, flags: int = 0x40) -> int:
    try:
        return ctypes.windll.user32.MessageBoxW(0, text, title, flags)
    except Exception:
        return 0


def shortcut_paths() -> list[Path]:
    appdata = Path(os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming"))
    home = Path.home()
    out = [
        home / "Desktop" / f"{APP_NAME}.lnk",
        home / "桌面" / f"{APP_NAME}.lnk",
        appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{APP_NAME}.lnk",
        appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / f"{APP_NAME}.lnk",
    ]
    return out


def do_uninstall(target: Path) -> bool:
    ok = True
    for lnk in shortcut_paths():
        try:
            if lnk.is_file():
                lnk.unlink()
        except OSError:
            ok = False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_WRITE) as k:
            try:
                winreg.DeleteValue(k, STARTUP_LNK)
            except FileNotFoundError:
                pass
    except OSError:
        pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REG_KEY)
    except OSError:
        pass
    try:
        if target.is_dir():
            shutil.rmtree(target, ignore_errors=False)
    except OSError:
        ok = False
    return ok and not target.exists()


def arg(name: str, default: str = "") -> str:
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else default


def main() -> int:
    install_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent

    if "--worker" in sys.argv:
        target = Path(arg("--target", str(install_dir)))
        ok = do_uninstall(target)
        if not "--quiet" in sys.argv:
            msg("打卡小宠屋已卸载完成。\n你的打卡记录仍保留在本机，随时可以重新安装。" if ok
                else "部分文件未能删除，请关闭程序后手动删除安装目录。",
                "卸载完成" if ok else "卸载提示", 0x40 if ok else 0x30)
        return 0 if ok else 1

    if "--yes" not in sys.argv:
        if msg(f"确定要卸载 {APP_NAME} 吗？\n\n安装目录：{install_dir}\n打卡数据不会被删除。",
               "卸载 打卡小宠屋", 0x24) != 6:
            return 0

    tmp = Path(tempfile.gettempdir()) / "PetHouseUninstall.exe"
    try:
        shutil.copy2(sys.executable, tmp)
    except OSError as exc:
        msg(f"卸载器无法启动：{exc}", "卸载失败", 0x10)
        return 1
    args = [str(tmp), "--worker", "--target", str(install_dir)]
    if "--quiet" in sys.argv:
        args.append("--quiet")
    subprocess.Popen(args, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
