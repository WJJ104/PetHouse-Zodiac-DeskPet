"""生成十二生肖 12 款形象的可视化预览图 resources/pet_preview.png（离屏，无窗口）。

顺序与 config.PET_GROUPS 一致：瑞兽迎春（上）6 款 → 瑞兽迎春（下）6 款。
不同分组用极淡底色区分；名称与专属特效见 config.py / README.md。

    python tools/gen_preview.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from config import PET_GROUPS  # noqa: E402
from pet_renderer import Pose, draw_pet  # noqa: E402

CELL, COLS = 200, 4
TINTS = ["#FFFBF8", "#FFF7FA", "#F8FAF6"]


def main():
    app = QApplication([])
    keys = [k for _, group in PET_GROUPS for k in group]
    rows = (len(keys) + COLS - 1) // COLS
    img = QImage(COLS * CELL, rows * CELL + 20, QImage.Format_ARGB32)
    img.fill(QColor("#FFFBF8"))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    # 分组极淡底色带
    offsets = [0]
    for _, group in PET_GROUPS[:-1]:
        offsets.append(offsets[-1] + len(group))
    for i, (_, group) in enumerate(PET_GROUPS):
        start = offsets[i]
        for j in range(start, start + len(group)):
            x, y = (j % COLS) * CELL, (j // COLS) * CELL + 20
            p.setBrush(QColor(TINTS[i]))
            p.setPen(QColor(TINTS[i]))
            p.drawRect(x, y, CELL, CELL)
    p.setPen(QColor("#F2DDE3"))
    p.drawLine(0, 18, img.width(), 18)
    for i, key in enumerate(keys):
        x, y = (i % COLS) * CELL, (i // COLS) * CELL + 20
        p.save()
        p.translate(x + (CELL - 180) / 2, y + 4)
        draw_pet(p, key, Pose(t=1.0), 180, {}, "云朵垫")
        p.restore()
    p.end()
    out = ROOT / "resources" / "pet_preview.png"
    img.save(str(out))
    print("生成预览:", out, img.width(), "x", img.height(), "共", len(keys), "款")


if __name__ == "__main__":
    main()
