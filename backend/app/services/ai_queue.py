"""AI 生成服务排队系统。

每个 provider（gemini / qwen / lyria）拥有独立的 asyncio.Queue 和 Semaphore，
由常驻 Worker 协程消费。每个 provider 同时只处理 1 个任务，其余在队列中 FIFO 排队。

在 FastAPI lifespan 中启动 Worker，应用生命周期内持续运行。
"""

import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

from app.services.ai_service import update_job_status

# ── 配置 ──────────────────────────────────────────────────────

_PROVIDER_CONCURRENCY: Dict[str, int] = {
    "gemini": 1,
    "qwen": 1,
    "lyria": 1,
}


# ── 数据结构 ──────────────────────────────────────────────────

@dataclass
class QueuedJob:
    """队列中的任务单元。"""

    job_id: str
    provider: str
    generate_fn: Callable
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)


# ── 队列与信号量 ──────────────────────────────────────────────

class ProviderQueue:
    """单个 Provider 的队列 + 并发控制。"""

    def __init__(self, provider: str, max_concurrent: int):
        self.provider = provider
        self.queue: asyncio.Queue[QueuedJob] = asyncio.Queue()
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self._worker_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """启动 Worker 协程。"""
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(
                self._worker_loop(),
                name=f"ai_worker_{self.provider}",
            )

    async def stop(self, timeout: float = 30.0) -> None:
        """优雅停止 Worker。"""
        if self._worker_task and not self._worker_task.done():
            self._worker_task.cancel()
            try:
                await asyncio.wait_for(self._worker_task, timeout=timeout)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                pass
        self._worker_task = None

    def enqueue(self, job: QueuedJob) -> None:
        """将任务放入队列，并更新状态为 queued。"""
        update_job_status(job.job_id, "queued")
        self.queue.put_nowait(job)

    async def _worker_loop(self) -> None:
        """Worker 主循环：从队列取任务，用信号量控制串行执行。"""
        while True:
            try:
                job = await self.queue.get()
            except asyncio.CancelledError:
                break

            async with self.semaphore:
                await self._run_job(job)

            self.queue.task_done()

    async def _run_job(self, job: QueuedJob) -> None:
        """实际执行单个任务。"""
        from app.services.ai_service import process_ai_generation

        try:
            await process_ai_generation(
                job.job_id,
                job.provider,
                job.generate_fn,
                *job.args,
                **job.kwargs,
            )
        except Exception as exc:
            # process_ai_generation 内部已捕获并更新 failed，
            # 这里作为最后一道防线
            update_job_status(job.job_id, "failed", error=f"Worker error: {exc}")


# ── 全局队列管理器 ────────────────────────────────────────────

_queues: Dict[str, ProviderQueue] = {}


def get_or_create_queue(provider: str) -> ProviderQueue:
    """获取或创建指定 provider 的队列。"""
    if provider not in _queues:
        concurrency = _PROVIDER_CONCURRENCY.get(provider, 1)
        _queues[provider] = ProviderQueue(provider, concurrency)
    return _queues[provider]


def submit_job(
    provider: str,
    job_id: str,
    generate_fn: Callable,
    *args: Any,
    **kwargs: Any,
) -> None:
    """提交任务到对应 provider 的队列。

    调用后任务状态从 pending 变为 queued，等待 Worker 按 FIFO 顺序执行。
    """
    queue = get_or_create_queue(provider)
    queued_job = QueuedJob(
        job_id=job_id,
        provider=provider,
        generate_fn=generate_fn,
        args=args,
        kwargs=kwargs,
    )
    queue.enqueue(queued_job)


async def start_all_workers() -> None:
    """启动所有 provider 的 Worker 协程。

    在 FastAPI lifespan startup 中调用。
    """
    for provider in _PROVIDER_CONCURRENCY:
        queue = get_or_create_queue(provider)
        await queue.start()


async def stop_all_workers(timeout: float = 30.0) -> None:
    """停止所有 Worker 协程。

    在 FastAPI lifespan shutdown 中调用。
    """
    tasks = []
    for queue in _queues.values():
        tasks.append(queue.stop(timeout=timeout))
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
