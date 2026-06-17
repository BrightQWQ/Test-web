<template>
  <div class="log-panel dy-card dy-bg-base-100 dy-shadow-xl">
    <div class="dy-card-body">
      <h2 class="dy-card-title text-sm">
        实时日志
      </h2>
      <div
        ref="scroller"
        class="log-container dy-mockup-code dy-text-xs"
      >
        <div
          v-for="(entry, idx) in logs"
          :key="idx"
          class="log-line"
          :class="`level-${entry.level}`"
        >
          <span class="log-time">{{ formatTime(entry.timestamp) }}</span>
          <span class="log-level">{{ entry.level.toUpperCase() }}</span>
          <span class="log-msg">{{ entry.message }}</span>
        </div>
        <div
          v-if="logs.length === 0"
          class="dy-text-gray-500 dy-italic"
        >
          暂无日志...
        </div>
      </div>
      <div class="dy-card-actions dy-justify-end">
        <button
          class="dy-btn dy-btn-xs dy-btn-ghost"
          @click="clear"
        >
          清空
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { logger } from '@/shared/utils/logger'
import type { LogLevel } from '@/shared/utils/logger'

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

const logs = ref<LogEntry[]>([])
const scroller = ref<HTMLDivElement>()
let timer: ReturnType<typeof setInterval>

onMounted(() => {
  timer = setInterval(() => {
    logs.value = logger.getSnapshot() as LogEntry[]
    nextTick(() => {
      if (scroller.value) {
        scroller.value.scrollTop = scroller.value.scrollHeight
      }
    })
  }, 500)
})

onUnmounted(() => {
  clearInterval(timer)
})

function clear() {
  logger.clear()
  logs.value = []
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString()
}
</script>

<style scoped>
.log-panel {
  max-height: 400px;
}
.log-container {
  max-height: 300px;
  overflow-y: auto;
  padding: 0.5rem;
}
.log-line {
  display: flex;
  gap: 0.5rem;
  font-family: monospace;
  white-space: pre-wrap;
  word-break: break-all;
}
.log-time {
  color: #888;
  min-width: 4.5rem;
}
.log-level {
  min-width: 2.5rem;
  font-weight: bold;
}
.level-debug .log-level {
  color: #06b6d4;
}
.level-info .log-level {
  color: #22c55e;
}
.level-warn .log-level {
  color: #eab308;
}
.level-error .log-level,
.level-fatal .log-level {
  color: #ef4444;
}
</style>
