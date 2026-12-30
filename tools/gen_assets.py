"""生成打包所需资源（仅用 Python 标准库，无第三方依赖）：

    resources/icons/app.ico   标准 32 位 BMP 格式 ICO（PyInstaller / Inno Setup / Windows 均可识别）
    resources/icons/app.png   64x64 应用图标
    resources/icons/tray.png  32x32 托盘图标
    resources/sounds/notify.wav       轻提示音
    resources/sounds/celebrate.wav    完成庆祝音

用法：python tools/gen_assets.py
"""
from __future__ import annotations

import math
import struct
import wave
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICON_DIR = ROOT / "resources" / "icons"
SOUND_DIR = ROOT / "resources" / "sounds"
ICON_DIR.mkdir(parents=True, exist_ok=True)
SOUND_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- 像素画「羊如意」
def pixel(x: int, y: int, n: int) -> tuple[int, int, int, int]:
    """返回 RGBA；n 为画布尺寸，逻辑坐标统一按 64 设计。

    国风潮玩风格：暖金圆底 + 鎏金大弯羊角 + 云绒白毛 + 黑葡萄大眼 + 翡翠玉坠。
    """
    s = n / 64.0
    x, y = x / s, y / s

    def ell(cx, cy, rx, ry):
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1

    def ring(cx, cy, r, lo, hi):
        d = ((x - cx) / r) ** 2 + ((y - cy) / r) ** 2
        return lo < d <= hi

    col = (0, 0, 0, 0)
    # 暖金圆底 + 细金边
    if ell(32, 32, 31, 31):
        col = (255, 246, 228, 255)
    if ring(32, 32, 31, .86, 1.0):
        col = (224, 187, 118, 255)
    # 鎏金螺旋大弯角（两侧 C 形）
    for cx in (17, 47):
        if ring(cx, 23, 10, .40, 1.0) and y < 33:
            col = (169, 116, 44, 255)
        if ring(cx, 23, 10, .52, .82) and y < 33:
            col = (217, 168, 82, 255)
        if ring(cx, 23, 10, .58, .70) and y < 26:
            col = (251, 227, 166, 255)
    # 云绒头部：一圈小绒球 + 主圆
    for cx, cy, r in [(20, 23, 7), (32, 19, 8), (44, 23, 7), (14, 35, 6.5),
                      (50, 35, 6.5), (20, 48, 7), (44, 48, 7), (32, 51, 7)]:
        if ell(cx, cy, r, r):
            col = (255, 253, 248, 255)
    if ell(32, 35, 21, 19):
        col = (255, 253, 248, 255)
    # 软垂耳
    for cx in (12, 52):
        if ell(cx, 37, 7.5, 4.5):
            col = (255, 250, 246, 255)
        if ell(cx, 37, 4, 2.4):
            col = (239, 198, 200, 255)
    # 光滑脸罩
    if ell(32, 36, 17, 14):
        col = (255, 255, 252, 255)
    # 暖粉腮红
    for cx in (20, 44):
        if ell(cx, 41, 5, 2.8):
            col = (246, 183, 190, 225)
    # 黑葡萄大眼 + 双层高光 + 上眼睑
    for cx in (25, 39):
        if ell(cx, 34, 3.1, 4.0):
            col = (45, 33, 38, 255)
        if ell(cx - 1, 32.5, 1.2, 1.4):
            col = (255, 255, 255, 255)
        if ell(cx + 1.2, 36, .7, .8):
            col = (255, 255, 255, 225)
    # 小鼻与微笑
    if ell(32, 40, 2, 1.5):
        col = (201, 139, 142, 255)
    if ring(32, 42, 3, .55, .85) and y > 42:
        col = (138, 96, 96, 210)
    # 金边翡翠玉坠 + 红流苏
    if ell(32, 55, 5.2, 5.2):
        col = (217, 168, 82, 255)
    if ell(32, 55, 3.6, 3.6):
        col = (62, 187, 142, 255)
    if ell(30.8, 53.8, 1.0, 1.0):
        col = (255, 255, 255, 235)
    if 30.5 < x < 33.5 and 59 < y < 63:
        col = (222, 90, 84, 255)
    return col


def rgba_rows(n: int) -> list[bytes]:
    rows = []
    for y in range(n):
        row = bytearray()
        for x in range(n):
            row.extend(pixel(x, y, n))
        rows.append(bytes(row))
    return rows


def write_png(path: Path, n: int):
    raw = b"".join(b"\x00" + r for r in rgba_rows(n))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


def write_ico(path: Path, n: int = 64):
    """标准 BMP(DIB) 格式 32 位 ICO，兼容性最好。"""
    rows = rgba_rows(n)
    xor = bytearray()
    for y in range(n - 1, -1, -1):   # DIB 自下而上
        r, g, b, a = 0, 0, 0, 0
        for x in range(n):
            pr, pg, pb, pa = rows[y][x * 4:x * 4 + 4]
            xor.extend((pb, pg, pr, pa))
    # AND 掩码：全 0 = 不透明，每行按 4 字节对齐
    stride = ((n + 31) // 32) * 4
    and_mask = bytes(stride * n)
    dib = struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0, len(xor) + len(and_mask), 0, 0, 0, 0)
    image = dib + bytes(xor) + and_mask
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", n, n, 0, 0, 1, 32, len(image), 22)
    path.write_bytes(header + entry + image)


# ---------------------------------------------------------------- 提示音
def tone(freq: float, dur: float, vol: float = 0.34, sr: int = 22050):
    out = []
    count = int(dur * sr)
    for i in range(count):
        t = i / sr
        env = min(1.0, t / 0.008) * math.exp(-3.2 * t / dur)
        v = (math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(4 * math.pi * freq * t)) * vol * env
        out.append(max(-32767, min(32767, int(v * 32767))))
    return out


def write_wav(path: Path, samples: list[int], sr: int = 22050):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", s) for s in samples))


def main():
    write_ico(ICON_DIR / "app.ico", 64)
    write_png(ICON_DIR / "app.png", 64)
    write_png(ICON_DIR / "tray.png", 32)
    write_wav(SOUND_DIR / "notify.wav", tone(880, .16) + [0] * 2200 + tone(1046, .20))
    seq = []
    for f, d in [(659, .12), (784, .12), (988, .12), (1319, .28)]:
        seq += tone(f, d, .30) + [0] * 330
    write_wav(SOUND_DIR / "celebrate.wav", seq)
    for p in sorted(list(ICON_DIR.glob("*")) + list(SOUND_DIR.glob("*"))):
        print(f"  {p.relative_to(ROOT)}  {p.stat().st_size} B")


if __name__ == "__main__":
    print("生成资源：")
    main()
