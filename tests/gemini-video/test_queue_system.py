"""AI 排队系统测试：验证多任务并发时的 FIFO 排队行为与 Provider 隔离。

关键约束：start_all_workers / stop_all_workers / 业务逻辑必须在同一 event loop
内执行（asyncio.Queue 在首次 await 时绑定 loop），因此每个测试用例都用
asyncio.run() 包裹完整生命周期，并通过 ai_queue_session 上下文管理器统一启停。
"""

import asyncio
import contextlib
import time

from app.services.ai_queue import (
    submit_job,
    start_all_workers,
    stop_all_workers,
    _PROVIDER_CONCURRENCY,
)
from app.services.ai_service import create_job, get_job


@contextlib.asynccontextmanager
async def ai_queue_session():
    """在当前 event loop 内启停 AI Worker。

    asyncio.Queue 在首次 await 时绑定到当前 loop，跨 asyncio.run() 调用会抛
    "bound to a different event loop"。因此必须把 start/stop 与业务逻辑放在
    同一个 asyncio.run() 内。
    """
    await start_all_workers()
    try:
        yield
    finally:
        await stop_all_workers(timeout=5.0)


def mock_call_gemini(prompt: str, attachments=None, system_prompt=None) -> str:
    time.sleep(0.5)
    return f"gemini-result-{prompt}"


def mock_call_qwen(prompt: str, attachments=None, system_prompt=None) -> str:
    time.sleep(0.3)
    return f"qwen-result-{prompt}"


def test_concurrency_config():
    """所有 provider 并发数应为 1，保证严格串行避免 API 限流。"""
    for provider, max_con in _PROVIDER_CONCURRENCY.items():
        assert max_con == 1, f"{provider} 应配置为 1，实际为 {max_con}"


def test_gemini_queue_serializes():
    """连续提交 3 个 Gemini 任务，至少一个应进入 queued 状态。"""

    async def _run():
        async with ai_queue_session():
            job_ids = []
            for i in range(3):
                job_id = create_job("gemini", 1, prompt=f"test-{i}")
                job_ids.append(job_id)
                submit_job("gemini", job_id, mock_call_gemini, f"prompt-{i}")

            await asyncio.sleep(0.1)
            statuses = [get_job(jid)["status"] for jid in job_ids]
            assert "queued" in statuses, f"应有任务处于 queued 状态: {statuses}"

            for _ in range(60):
                await asyncio.sleep(0.2)
                if all(get_job(jid)["status"] in ("completed", "failed") for jid in job_ids):
                    break

            statuses = [get_job(jid)["status"] for jid in job_ids]
            assert all(s == "completed" for s in statuses), f"所有任务应完成: {statuses}"

    asyncio.run(_run())


def test_provider_isolation():
    """Gemini 排队不应影响 Qwen Worker。"""

    async def _run():
        async with ai_queue_session():
            long_job = create_job("gemini", 1, prompt="long-task")
            submit_job("gemini", long_job, mock_call_gemini, "long")

            qwen_job = create_job("qwen", 1, prompt="qwen-task")
            submit_job("qwen", qwen_job, mock_call_qwen, "qwen-prompt")

            await asyncio.sleep(0.2)
            qwen_status = get_job(qwen_job)["status"]
            assert qwen_status in ("processing", "completed", "queued"), f"Qwen 状态异常: {qwen_status}"

            for _ in range(60):
                await asyncio.sleep(0.2)
                if get_job(qwen_job)["status"] in ("completed", "failed"):
                    break
            assert get_job(qwen_job)["status"] == "completed"

    asyncio.run(_run())


def test_worker_lifecycle():
    """Worker 停止→重启后应仍能正常处理任务。"""

    async def _run():
        async with ai_queue_session():
            pass
        # 在同一 event loop 内再启停一次
        await start_all_workers()
        try:
            job_id = create_job("gemini", 1, prompt="lifecycle-test")
            submit_job("gemini", job_id, mock_call_gemini, "lifecycle")

            for _ in range(60):
                await asyncio.sleep(0.2)
                if get_job(job_id)["status"] in ("completed", "failed"):
                    break

            assert get_job(job_id)["status"] == "completed", "Worker 重启后应能正常处理任务"
        finally:
            await stop_all_workers(timeout=5.0)

    asyncio.run(_run())


def test_queued_state_flow():
    """状态流转：pending → queued → processing → completed。"""

    async def _run():
        async with ai_queue_session():
            def slow_call(prompt):
                time.sleep(2.0)
                return f"slow-{prompt}"

            blocking_job = create_job("gemini", 1, prompt="blocking")
            submit_job("gemini", blocking_job, slow_call, "blocking")
            await asyncio.sleep(0.1)
            assert get_job(blocking_job)["status"] in ("processing", "queued")

            job_id = create_job("gemini", 1, prompt="state-test")
            assert get_job(job_id)["status"] == "pending"

            submit_job("gemini", job_id, mock_call_gemini, "state-test")
            await asyncio.sleep(0.1)
            assert get_job(job_id)["status"] == "queued", "Worker 被占住时应为 queued"

            for _ in range(60):
                await asyncio.sleep(0.3)
                if get_job(job_id)["status"] in ("completed", "failed"):
                    break
            assert get_job(job_id)["status"] == "completed"

    asyncio.run(_run())
