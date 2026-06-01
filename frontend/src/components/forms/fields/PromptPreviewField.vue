<template>
  <!-- Prompt 预览字段：只读展示 Prompt 内容，支持一键复制 -->
  <div class="space-y-1">
    <label v-if="label" class="block text-sm font-medium text-text-primary">
      {{ label }}
    </label>
    <div class="bg-slate-50 border border-slate-200 rounded-lg p-4">
      <div class="flex items-center gap-2 mb-2">
        <span class="text-accent">✨</span>
        <span class="text-xs font-medium text-accent">prompt预览</span>
      </div>
      <div class="relative">
        <pre class="text-sm text-text-primary whitespace-pre-wrap font-mono bg-white p-3 rounded border border-slate-100 break-all">{{ promptText || '暂无 Prompt 内容' }}</pre>
        <!-- 复制按钮：点击将 Prompt 文本写入剪贴板 -->
        <button
          v-if="promptText"
          type="button"
          @click="copyPrompt"
          class="absolute top-2 right-2 text-xs px-2 py-1 rounded bg-slate-100 text-text-secondary hover:bg-primary hover:text-white transition-colors"
        >
          {{ copied ? '已复制' : '复制' }}
        </button>
      </div>
    </div>
    <p v-if="description" class="text-xs text-text-secondary">{{ description }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

defineProps<{
  modelValue?: string
  label?: string
  description?: string
  disabled?: boolean
  promptText?: string
}>()

const copied = ref(false)
let copyTimer: ReturnType<typeof setTimeout> | null = null

function copyPrompt() {
  const text = document.querySelector('pre')?.textContent || ''
  navigator.clipboard.writeText(text).then(() => {
    copied.value = true
    if (copyTimer) clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copied.value = false
    }, 2000)
  })
}
</script>
