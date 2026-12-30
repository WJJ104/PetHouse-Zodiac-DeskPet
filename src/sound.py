"""轻量提示音：优先播放 resources/sounds 下的 wav，失败时回退系统蜂鸣。"""
from __future__ import annotations

from config import SOUND_DIR

_FILES = {"notify": "notify.wav", "celebrate": "celebrate.wav"}


def play_sound(kind: str = "notify", enabled: bool = True) -> None:
    if not enabled:
        return
    try:
        import winsound
        path = SOUND_DIR / _FILES.get(kind, "notify.wav")
        if path.exists():
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        else:
            winsound.Beep(880 if kind == "notify" else 1046, 180)
    except Exception:
        pass
