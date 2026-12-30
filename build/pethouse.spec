# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（onedir，便于 Inno Setup 制作安装包、启动更快）。

用法：在项目根目录执行  python -m PyInstaller --noconfirm --clean build/pethouse.spec
产物：dist/PetHouse/PetHouse.exe + resources/
"""
from pathlib import Path

PROJ = Path(SPECPATH).parent
SRC = PROJ / "src"
RES = PROJ / "resources"

a = Analysis(
    [str(SRC / "main.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[
        (str(RES / "icons"), "resources/icons"),
        (str(RES / "sounds"), "resources/sounds"),
    ],
    hiddenimports=[
        "PySide6.QtCore", "PySide6.QtGui", "PySide6.QtWidgets",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "PySide6.QtQml", "PySide6.QtWebEngineWidgets"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PetHouse",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,               # 关闭 UPX，避免杀软误报与学生机环境兼容问题
    console=False,           # 无控制台黑窗
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(RES / "icons" / "app.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PetHouse",
)
