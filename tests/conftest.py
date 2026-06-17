"""Pytest 全局共享夹具与路径设置。

本文件由 pytest 在收集任何测试用例之前自动导入执行，作用：
1. 把 backend/ 加入 sys.path，让测试可以直接 `from app.xxx import yyy`
2. 在 Windows 上强制 stdout/stderr 使用 UTF-8，避免中文输出报错
"""

import os
import sys
from pathlib import Path

# 项目根目录（D:\uwu）
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"

# 把 backend 加入 sys.path（与原脚本式测试一致）
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Windows 控制台 UTF-8
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

# 让任何测试都能通过 os.environ 拿到这些路径常量
os.environ.setdefault("ROOT_DIR", str(ROOT_DIR))
os.environ.setdefault("BACKEND_DIR", str(BACKEND_DIR))
