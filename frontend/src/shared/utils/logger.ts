export type LogLevel = 'debug' | 'info' | 'warn' | 'error' | 'fatal'

interface LogEntry {
  timestamp: string
  level: LogLevel
  message: string
  context?: Record<string, unknown>
  error?: {
    name: string
    message: string
    stack?: string
  }
}

class WebLogger {
  private buffer: LogEntry[] = []
  private maxBufferSize = 500
  private backendUrl: string
  private flushIntervalMs = 5000 // 5s 批量上报
  private timer: ReturnType<typeof setInterval> | null = null

  // 错误去重：指纹 → 上次入 buffer 时间戳
  private reportedSignatures = new Map<string, number>()
  private dedupWindowMs = 30_000 // 同一错误 30s 内只入一次
  private maxSignatureSize = 200

  constructor(backendUrl: string) {
    this.backendUrl = backendUrl
    this.registerGlobalHandlers()
    this.timer = setInterval(() => this.flush(), this.flushIntervalMs)
  }

  // === 公共 API ===
  debug(msg: string, ctx?: Record<string, unknown>) {
    this.log('debug', msg, ctx)
  }
  info(msg: string, ctx?: Record<string, unknown>) {
    this.log('info', msg, ctx)
  }
  warn(msg: string, ctx?: Record<string, unknown>) {
    this.log('warn', msg, ctx)
  }
  error(msg: string, err?: Error | unknown, ctx?: Record<string, unknown>) {
    this.log('error', msg, ctx, err)
  }
  fatal(msg: string, err?: Error | unknown, ctx?: Record<string, unknown>) {
    this.log('fatal', msg, ctx, err)
    this.flush() // fatal 立即上报
  }

  // === 内存快照（给 UI 面板用）===
  getSnapshot(): readonly LogEntry[] {
    return Object.freeze([...this.buffer])
  }

  clear() {
    this.buffer = []
    this.reportedSignatures.clear()
  }

  destroy() {
    if (this.timer) {
      clearInterval(this.timer)
      this.timer = null
    }
  }

  // === 内部 ===
  private log(
    level: LogLevel,
    message: string,
    context?: Record<string, unknown>,
    err?: Error | unknown,
  ) {
    const error = this.normalizeError(err)

    // error/fatal 去重：30s 内同一指纹只入 buffer 一次
    // 避免 Vue 渲染周期内反复触发 errorHandler 导致日志雪崩
    if (level === 'error' || level === 'fatal') {
      if (!this.shouldReport(message, error)) {
        return
      }
    }

    const entry: LogEntry = {
      timestamp: new Date().toISOString(),
      level,
      message,
      context,
      error,
    }

    // 1. 控制台（保留原始 console 行为）
    this.toConsole(entry)

    // 2. 内存缓冲区
    this.buffer.push(entry)
    while (this.buffer.length > this.maxBufferSize) {
      this.buffer.shift()
    }
  }

  /** 同一错误指纹在 dedupWindowMs 内只允许入 buffer 一次 */
  private shouldReport(message: string, error: LogEntry['error']): boolean {
    const sig = this.signature(message, error)
    const now = Date.now()
    const last = this.reportedSignatures.get(sig)
    if (last && now - last < this.dedupWindowMs) {
      return false
    }
    this.reportedSignatures.set(sig, now)

    // 容量限制：超限时丢弃最旧的一半，避免内存泄漏
    if (this.reportedSignatures.size > this.maxSignatureSize) {
      const sorted = [...this.reportedSignatures.entries()].sort(
        (a, b) => a[1] - b[1],
      )
      const keepCount = Math.floor(this.maxSignatureSize / 2)
      this.reportedSignatures = new Map(sorted.slice(-keepCount))
    }
    return true
  }

  /** 错误指纹：message + 错误名 + stack 前 200 字符（取前缀以忽略行号微调） */
  private signature(message: string, error: LogEntry['error']): string {
    if (error) {
      const stackKey = error.stack
        ? error.stack.slice(0, 200)
        : `${error.name}:${error.message}`
      return `${message}::${stackKey}`
    }
    return message
  }

  private normalizeError(err: unknown): LogEntry['error'] | undefined {
    if (!err) return undefined
    if (err instanceof Error) {
      return {
        name: err.name,
        message: err.message,
        stack: err.stack,
      }
    }
    return {
      name: 'Unknown',
      message: String(err),
    }
  }

  private toConsole(entry: LogEntry) {
    const { level, message, context, error } = entry
    const prefix = `[${new Date(entry.timestamp).toLocaleTimeString()} ${level.toUpperCase()}]`
    const args = [prefix, message, context, error].filter(Boolean)
    switch (level) {
      case 'debug':
        console.debug(...args)
        break
      case 'info':
        console.info(...args)
        break
      case 'warn':
        console.warn(...args)
        break
      case 'error':
      case 'fatal':
        console.error(...args)
        break
    }
  }

  private async flush() {
    if (this.buffer.length === 0) return
    // 只上报 error/fatal，避免大量 debug/info 拖垮网络
    const batch = this.buffer.filter(
      (e) => e.level === 'error' || e.level === 'fatal',
    )
    if (batch.length === 0) return

    try {
      const res = await fetch(`${this.backendUrl}/batch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ batch }),
      })
      if (!res.ok) {
        console.error('[Logger] 上报响应异常', res.status)
        return
      }
      // 上报成功后从 buffer 移除已发送条目，避免每 5s 重发同一批
      const sentSet = new Set(batch)
      this.buffer = this.buffer.filter((e) => !sentSet.has(e))
    } catch (e) {
      // 上报失败不抛异常，避免循环；buffer 保留以便下次重试
      console.error('[Logger] 日志上报失败', e)
    }
  }

  // === 全局异常捕获 ===
  private registerGlobalHandlers() {
    // 1. JS 运行时错误
    window.addEventListener('error', (e) => {
      this.fatal('全局未捕获异常', e.error, {
        filename: e.filename,
        lineno: e.lineno,
        colno: e.colno,
      })
    })

    // 2. Promise 未处理 rejection
    window.addEventListener('unhandledrejection', (e) => {
      this.fatal(
        '未处理的 Promise Rejection',
        e.reason instanceof Error ? e.reason : new Error(String(e.reason)),
      )
    })

    // 3. 页面关闭前兜底发送
    window.addEventListener('beforeunload', () => {
      const batch = this.buffer.filter(
        (e) => e.level === 'error' || e.level === 'fatal',
      )
      if (batch.length === 0) return
      try {
        navigator.sendBeacon(
          `${this.backendUrl}/batch`,
          JSON.stringify({ batch }),
        )
      } catch {
        // ignore
      }
    })
  }
}

export const logger = new WebLogger(
  import.meta.env.VITE_LOG_API || '/api/logs',
)
