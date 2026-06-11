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
      await fetch(`${this.backendUrl}/batch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ batch }),
      })
    } catch (e) {
      // 上报失败不抛异常，避免循环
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
