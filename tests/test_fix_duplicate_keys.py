"""修复 dev.db 里模板 schema 的重复 field key。

历史 bug：FormDesigner 用 length+1 生成 key，删字段再加字段会撞车。
导致 template#9 和 #13 里 field_5 被 3 个不同类型字段共用，
prompt 字段被 gemini 字段写入覆盖（"默认 prompt 消失" bug 的根因）。

策略：保留第 1 个 field_5 不动，把后续重复的改名为下一个可用 field_N。
仅修模板 schema，不动 submissions.data（已损坏的无法恢复，但新加载会用新 key）。

用法：
    python tests/test_fix_duplicate_keys.py          # 干跑，只打印改动
    python tests/test_fix_duplicate_keys.py --apply  # 真正写入 dev.db
"""

import argparse
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "backend" / "dev.db"


def next_available_key(existing_keys: set[str], start: int = 1) -> str:
    """找下一个不冲突的 field_N。"""
    used_nums = set()
    for k in existing_keys:
        if k.startswith("field_"):
            suffix = k[len("field_"):]
            if suffix.isdigit():
                used_nums.add(int(suffix))
    n = start
    while n in used_nums:
        n += 1
    return f"field_{n}"


def fix_schema(schema: list) -> tuple[list, list[str]]:
    """返回 (修复后 schema, 改动记录列表)。"""
    if not isinstance(schema, list):
        return schema, []

    # 找重复 key
    key_counts = Counter(f.get("key") for f in schema if isinstance(f, dict))
    dupes = {k for k, c in key_counts.items() if c > 1}
    if not dupes:
        return schema, []

    fixed = []
    changes: list[str] = []
    # 预先把 schema 里所有 key 都视为"已占用"，避免改名时撞到后面字段
    seen: set[str] = {
        f.get("key") for f in schema
        if isinstance(f, dict) and f.get("key")
    }

    # 跟踪每个 key 已经保留了几次，只有第 1 次遇到的重复 key 保留原值
    kept_count: dict[str, int] = {}

    for f in schema:
        if not isinstance(f, dict):
            fixed.append(f)
            continue

        key = f.get("key")
        if key in dupes:
            kept_count[key] = kept_count.get(key, 0) + 1
            if kept_count[key] > 1:
                # 已经保留过这个 key 的第 1 个，后续的改名
                new_key = next_available_key(seen)
                new_field = {**f, "key": new_key}
                changes.append(
                    f'  {key} [{f.get("type")}] {f.get("label")!r} → {new_key}'
                )
                fixed.append(new_field)
                seen.add(new_key)
                continue

        fixed.append(f)

    return fixed, changes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="真正写入数据库")
    args = parser.parse_args()

    if not DB_PATH.exists():
        print(f"❌ 数据库不存在：{DB_PATH}", file=sys.stderr)
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, name, schema FROM test_templates")
    rows = cur.fetchall()

    total_changes = 0
    for tid, name, schema_raw in rows:
        try:
            schema = json.loads(schema_raw) if isinstance(schema_raw, str) else schema_raw
        except json.JSONDecodeError:
            print(f"⚠️  template#{tid} schema 不是合法 JSON，跳过")
            continue

        fixed, changes = fix_schema(schema)
        if not changes:
            continue

        print(f"\n=== template#{tid} ({name}) ===")
        for line in changes:
            print(line)
        total_changes += len(changes)

        if args.apply:
            cur.execute(
                "UPDATE test_templates SET schema = ? WHERE id = ?",
                (json.dumps(fixed, ensure_ascii=False), tid),
            )

    if total_changes == 0:
        print("\n✅ 没有发现重复 key，无需修复")
    elif args.apply:
        conn.commit()
        print(f"\n✅ 已修复 {total_changes} 处重复 key，已写入 dev.db")
    else:
        print(f"\n⚠️  发现 {total_changes} 处重复 key（干跑，未写入）")
        print("    加 --apply 参数真正执行：python tests/test_fix_duplicate_keys.py --apply")

    conn.close()


if __name__ == "__main__":
    main()
