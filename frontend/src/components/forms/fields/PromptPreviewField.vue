<template>
  <div class="space-y-1">
    <label v-if="label" class="block text-sm font-medium text-text-primary">
      {{ label }}
    </label>
    <div class="bg-slate-50 border border-slate-200 rounded-lg p-4">
      <div class="flex items-center gap-2 mb-2">
        <span class="text-accent">✨</span>
        <span class="text-xs font-medium text-accent">AI Prompt 预览</span>
      </div>
      <pre class="text-sm text-text-primary whitespace-pre-wrap font-mono bg-white p-3 rounded border border-slate-100">{{ modelValue || '暂无 Prompt 内容' }}</pre>
    </div>
    <p v-if="description" class="text-xs text-text-secondary">{{ description }}</p>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  modelValue?: string
  label?: string
  description?: string
  disabled?: boolean
}>()
</script>
