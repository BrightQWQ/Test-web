#!/usr/bin/env python3
"""
后端启动诊断脚本
在项目根目录运行：python start_backend.py
"""

import subprocess
import sys
import os


def check_dependencies():
    """检查关键依赖是否安装"""
    required = {
        "fastapi": "fastapi",
        "uvicorn": "uvicorn",
        "sqlalchemy": "sqlalchemy",
        "aiosqlite": "aiosqlite",
        "dashscope": "dashscope",
    }

    missing = []
    for module, pkg in required.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(pkg)

    if missing:
        return (
            False,
            f"缺少依赖: {', '.join(missing)}",
            "pip install -r backend/requirements.txt",
        )
    return True, "依赖检查通过", None


def check_database_schema():
    """检查数据库表结构是否与模型一致"""
    db_path = "backend/dev.db"
    if not os.path.exists(db_path):
        return True, "数据库不存在，启动时会自动创建", None

    try:
        import sqlite3

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(test_tasks)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()

        required = {
            "id",
            "title",
            "description",
            "template_id",
            "status",
            "assignees",
            "repeatable",
            "deadline",
            "created_by",
            "created_at",
            "updated_at",
        }
        missing = required - columns

        if missing:
            return (
                False,
                f"数据库表结构过旧，缺少字段: {', '.join(missing)}",
                "Remove-Item backend/dev.db -Force  (然后重新运行本脚本)",
            )
        return True, "数据库表结构正常", None
    except Exception as e:
        return False, f"检查数据库失败: {e}", None


def check_env():
    """检查环境变量配置"""
    env_path = "backend/.env"
    if not os.path.exists(env_path):
        return (
            False,
            "backend/.env 不存在",
            "cp .env.example backend/.env  (然后编辑配置)",
        )

    with open(env_path, encoding="utf-8") as f:
        content = f.read()

    warnings = []
    if "your-secret-key-change-in-production" in content:
        warnings.append("SECRET_KEY 还是默认值")
    if "your-qwen-api-key-here" in content:
        warnings.append("QWEN_API_KEY 未配置 (Qwen 功能将不可用)")

    if warnings:
        return True, f"环境变量警告: {'; '.join(warnings)}", None
    return True, "环境变量配置正常", None


def main():
    print("=" * 56)
    print("  AI Music Test Platform — 后端启动诊断")
    print("=" * 56)

    checks = [
        ("依赖检查", check_dependencies),
        ("数据库检查", check_database_schema),
        ("环境变量检查", check_env),
    ]

    all_pass = True
    fix_commands = []

    for name, check_fn in checks:
        ok, msg, fix = check_fn()
        status = "OK " if ok else "ERR"
        print(f"  [{status}] {name}: {msg}")
        if not ok:
            all_pass = False
            if fix:
                fix_commands.append(fix)

    print("-" * 56)

    if not all_pass:
        print("  发现错误，请按以下命令修复后再启动:")
        for cmd in fix_commands:
            print(f"    > {cmd}")
        print("=" * 56)
        sys.exit(1)

    print("  预检查通过，正在启动后端...")
    print("  (按 Ctrl+C 停止)")
    print("=" * 56)

    try:
        subprocess.run(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--reload"],
            cwd="backend",
            check=True,
        )
    except subprocess.CalledProcessError as e:
        print(f"\n  后端启动失败 (退出码: {e.returncode})")
        print("  请查看上方报错信息进行排查")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n  后端已停止")


if __name__ == "__main__":
    main()
