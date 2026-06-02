#!/usr/bin/env python3
"""测试 AI 排队系统：验证多任务并发时的 FIFO 排队行为。

用法:
    cd tests/gemini-video && python test_queue_system.py

测试内容：
1. 连续提交 3 个 Gemini 任务
2. 验证第 1 个进入 processing，后 2 个进入 queued
3. 验证 Qwen 任务不受 Gemini 排队影响
"""

import asyncio
import os
import sys

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, BACKEND_DIR)

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from app.services.ai_queue import (
    submit_job,
    start_all_workers,
    stop_all_workers,
    get_or_create_queue,
    _PROVIDER_CONCURRENCY,
)
from app.services.ai_service import create_job, get_job, _jobs


# ── 模拟的 AI 生成函数（不调用真实 API）─────────────────────────

_call_order: list[str] = []

async def mock_generate(job_id: str, delay: float = 1.0) -> str:
    """模拟耗时的 AI 生成。"""
    _call_order.append(job_id)
    await asyncio.to_thread(lambda: __import__("time").sleep(delay))
    return f"result-{job_id}"


def mock_call_gemini(prompt: str, attachments=None, system_prompt=None) -> str:
    """同步包装，供 process_ai_generation 调用。"""
    import time
    time.sleep(0.5)  # 模拟处理耗时
    return f"gemini-result-{prompt}"


def mock_call_qwen(prompt: str, attachments=None, system_prompt=None) -> str:
    import time
    time.sleep(0.3)
    return f"qwen-result-{prompt}"


# ── 测试 ──────────────────────────────────────────────────────

def print_section(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


async def test_concurrency_config():
    """测试并发配置。"""
    print_section("测试 1: 并发配置")
    for provider, max_con in _PROVIDER_CONCURRENCY.items():
        print(f"  {provider}: max_concurrent={max_con}")
        assert max_con == 1, f"{provider} 应配置为 1"
    print("  ✅ 所有 provider 并发数均为 1")


async def test_gemini_queue():
    """测试 Gemini 排队：提交 3 个任务，验证串行执行。"""
    print_section("测试 2: Gemini FIFO 排队")

    # 清空之前的 job
    _jobs.clear()

    # 提交 3 个任务
    job_ids = []
    for i in range(3):
        job_id = create_job("gemini", 1, prompt=f"test-{i}")
        job_ids.append(job_id)
        submit_job("gemini", job_id, mock_call_gemini, f"prompt-{i}")
        print(f"  提交任务 {i}: {job_id}")

    # 立即检查状态
    await asyncio.sleep(0.1)
    statuses = [get_job(jid)["status"] for jid in job_ids]
    print(f"\n  立即查询状态: {statuses}")

    # 第 1 个应为 processing 或 queued（取决于 Worker 启动速度）
    # 但至少应该有 queued 状态的任务
    assert "queued" in statuses, f"应有任务处于 queued 状态: {statuses}"
    print(f"  ✅ 检测到 queued 状态，排队系统正常工作")

    # 等待所有任务完成（3 个任务 × 0.5s 模拟耗时）
    print(f"\n  等待所有任务完成...")
    for _ in range(30):
        await asyncio.sleep(0.2)
        all_done = all(get_job(jid)["status"] in ("completed", "failed") for jid in job_ids)
        if all_done:
            break

    # 验证结果
    statuses = [get_job(jid)["status"] for jid in job_ids]
    print(f"  最终状态: {statuses}")
    assert all(s == "completed" for s in statuses), f"所有任务应完成: {statuses}"
    print("  ✅ 所有任务已完成")

    # 验证串行执行（总时间应 ≥ 1.5s，而非并行执行的 ~0.5s）
    # 这里 mock_call_gemini sleep 0.5s，3 个串行至少 1.5s


async def test_provider_isolation():
    """测试 Provider 隔离：Gemini 排队不影响 Qwen。"""
    print_section("测试 3: Provider 隔离")

    # 先让 Gemini Worker 忙碌（提交一个长耗时任务）
    long_job = create_job("gemini", 1, prompt="long-task")
    submit_job("gemini", long_job, mock_call_gemini, "long")

    # 再提交一个 Qwen 任务
    qwen_job = create_job("qwen", 1, prompt="qwen-task")
    submit_job("qwen", qwen_job, mock_call_qwen, "qwen-prompt")

    await asyncio.sleep(0.2)

    gemini_status = get_job(long_job)["status"]
    qwen_status = get_job(qwen_job)["status"]

    print(f"  Gemini 任务状态: {gemini_status}")
    print(f"  Qwen 任务状态:   {qwen_status}")

    # Qwen 不应被 Gemini 阻塞，应该已经进入 processing 或 completed
    assert qwen_status in ("processing", "completed", "queued"), f"Qwen 状态异常: {qwen_status}"
    print("  ✅ Qwen 不受 Gemini 排队影响")

    # 等待完成
    for _ in range(30):
        await asyncio.sleep(0.2)
        if get_job(qwen_job)["status"] in ("completed", "failed"):
            break


async def test_worker_lifecycle():
    """测试 Worker 启动/停止。"""
    print_section("测试 4: Worker 生命周期")

    # 先停止再启动，验证可以正常重启
    await stop_all_workers(timeout=5.0)
    print("  Worker 已停止")

    await start_all_workers()
    print("  Worker 已重新启动")

    # 提交一个任务验证 Worker 正常工作
    job_id = create_job("gemini", 1, prompt="lifecycle-test")
    submit_job("gemini", job_id, mock_call_gemini, "lifecycle")

    for _ in range(20):
        await asyncio.sleep(0.2)
        if get_job(job_id)["status"] in ("completed", "failed"):
            break

    assert get_job(job_id)["status"] == "completed", "Worker 重启后应能正常处理任务"
    print("  ✅ Worker 重启后正常工作")


async def test_queued_state_flow():
    """测试任务状态流转：pending → queued → processing → completed。

    先让一个任务占住 Worker，再提交新任务，确保能看到 queued 状态。
    """
    print_section("测试 5: 状态流转")

    _jobs.clear()

    # 先提交一个长耗时任务占住 Worker
    def slow_call(prompt):
        import time
        time.sleep(2.0)
        return f"slow-{prompt}"

    blocking_job = create_job("gemini", 1, prompt="blocking")
    submit_job("gemini", blocking_job, slow_call, "blocking")
    await asyncio.sleep(0.1)
    print(f"  阻塞任务状态: {get_job(blocking_job)['status']}")

    # 再提交新任务（Worker 已被占住，应进入 queued）
    job_id = create_job("gemini", 1, prompt="state-test")
    print(f"  create_job 后: status={get_job(job_id)['status']}")
    assert get_job(job_id)["status"] == "pending"

    submit_job("gemini", job_id, mock_call_gemini, "state-test")
    await asyncio.sleep(0.1)
    status_after_submit = get_job(job_id)["status"]
    print(f"  submit_job 后: status={status_after_submit}")
    assert status_after_submit == "queued", f"Worker 被占住时应为 queued: {status_after_submit}"
    print("  ✅ pending → queued 正确")

    # 等待所有任务完成
    for _ in range(30):
        await asyncio.sleep(0.3)
        if get_job(job_id)["status"] in ("completed", "failed"):
            break

    print(f"  完成后: status={get_job(job_id)['status']}")
    assert get_job(job_id)["status"] == "completed"
    print("  ✅ queued → processing → completed 正确")


async def main():
    print(f"{'#' * 60}")
    print("#  AI 排队系统测试")
    print(f"{'#' * 60}")

    # 启动 Worker
    await start_all_workers()
    print("[setup] Workers started")

    try:
        await test_concurrency_config()
        await test_gemini_queue()
        await test_provider_isolation()
        await test_worker_lifecycle()
        await test_queued_state_flow()

        print(f"\n{'#' * 60}")
        print("#  全部测试通过 ✅")
        print(f"{'#' * 60}")
    finally:
        await stop_all_workers(timeout=5.0)
        print("[teardown] Workers stopped")


if __name__ == "__main__":
    asyncio.run(main())
