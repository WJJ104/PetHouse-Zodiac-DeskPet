# -*- coding: utf-8 -*-
"""生成 Windows .exe 安装包（不需要 Inno Setup）。

流程：
  1) PyInstaller 把 tools/setup_installer.py 打成 onefile 安装向导
  2) PyInstaller 把 tools/uninstaller.py 打成轻量卸载器
  3) 把 dist/PetHouse + 卸载器压成 ZIP，追加到安装向导 exe 尾部
  4) 输出 release/PetHouse_Setup_1.0.0.exe

用法（项目根目录）：  python build/make_installer.py
"""
from __future__ import annotations

import hashlib
import io
import subprocess
import sys
import zipfile
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
WORK = PROJ / "build" / "setupwork"
RELEASE = PROJ / "release"
APPDIR = PROJ / "dist" / "PetHouse"
ICON = PROJ / "resources" / "icons" / "app.ico"
OUT = RELEASE / "PetHouse_Setup_1.0.0.exe"
MAGIC = b"PHSETUP1"


def log(text: str) -> None:
    print(f"[make_installer] {text}", flush=True)


def pack(script: Path, name: str, extra: list[str] | None = None) -> Path:
    cmd = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
        "--name", name, "--icon", str(ICON),
        "--distpath", str(WORK),
        "--workpath", str(WORK / f"_tmp_{name}"),
        "--specpath", str(WORK),
        "--log-level", "WARN",
    ]
    if extra:
        cmd += extra
    cmd.append(str(script))
    log(f"打包 {name} …")
    r = subprocess.run(cmd, cwd=str(PROJ))
    if r.returncode != 0:
        raise SystemExit(f"PyInstaller 打包 {name} 失败 (code={r.returncode})")
    target = WORK / f"{name}.exe"
    if not target.is_file():
        raise SystemExit(f"未找到打包结果 {target}")
    log(f"  -> {target.name}  {target.stat().st_size / 1048576:.1f} MB")
    return target


def build_zip(uninstall_exe: Path) -> bytes:
    if not APPDIR.is_dir():
        raise SystemExit(f"缺少已构建的程序目录：{APPDIR}，请先运行 PyInstaller 主程序打包")
    buf = io.BytesIO()
    count = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(APPDIR.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(APPDIR).as_posix())
                count += 1
        z.write(uninstall_exe, "Uninstall.exe")
        count += 1
    data = buf.getvalue()
    log(f"载荷压缩完成：{count} 个文件，{len(data) / 1048576:.1f} MB")
    return data


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    RELEASE.mkdir(parents=True, exist_ok=True)

    setup_exe = pack(PROJ / "tools" / "setup_installer.py", "PetHouseSetup",
                     ["--add-data", f"{ICON};icons"])
    uninstall_exe = pack(PROJ / "tools" / "uninstaller.py", "Uninstall")
    payload = build_zip(uninstall_exe)

    log("写入自解压安装包 …")
    with OUT.open("wb") as f:
        f.write(setup_exe.read_bytes())
        f.write(payload)
        f.write(MAGIC + len(payload).to_bytes(8, "little"))

    # 自检：PE 头 + 尾部载荷 + ZIP 完整性
    with OUT.open("rb") as f:
        if f.read(2) != b"MZ":
            raise SystemExit("生成的 exe 缺少 PE 头")
        f.seek(-16, 2)
        tail = f.read(16)
        if tail[:8] != MAGIC:
            raise SystemExit("尾部载荷标记写入失败")
        n = int.from_bytes(tail[8:], "little")
        f.seek(OUT.stat().st_size - 16 - n)
        blob = f.read(n)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"ZIP 校验失败：{bad}")
        names = z.namelist()
    if "PetHouse.exe" not in names or "Uninstall.exe" not in names:
        raise SystemExit("载荷缺少主程序或卸载器")

    sha = hashlib.sha256(OUT.read_bytes()).hexdigest()[:16]
    log("=" * 62)
    log(f"安装包已生成：{OUT}")
    log(f"大小 {OUT.stat().st_size / 1048576:.1f} MB · 文件 {len(names)} 个 · SHA256 前16位 {sha}")
    log("=" * 62)
    return 0


if __name__ == "__main__":
    sys.exit(main())
