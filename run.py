"""开发模式启动：python run.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from main import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
