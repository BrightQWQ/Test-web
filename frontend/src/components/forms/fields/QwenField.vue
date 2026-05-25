<template>
  <div class="space-y-3">
    <label v-if="label" class="block text-sm font-medium text-text-primary">
      {{ label }}
      <span v-if="required" class="text-red-500">*</span>
    </label>

    <!-- Prompt 输入 -->
    <textarea
      v-model="prompt"
      :disabled="disabled || generating"
      rows="3"
      class="input resize-none text-sm"
      placeholder="输入 Prompt，调用 Qwen 进行测试..."
    />

    <!-- 操作按钮 -->
    <div class="flex items-center gap-3">
      <button
        type="button"
        @click="callQwen"
        :disabled="disabled || !prompt.trim() || generating"
        class="btn-primary text-sm"
      >
        {{ buttonText }}
      </button>
      <span v-if="statusText" class="text-xs" :class="statusClass">{{ statusText }}</span>
    </div>

    <!-- 生成结果 -->
    <div v-if="resultContent" class="bg-slate-50 border border-slate-200 rounded-lg p-4">
      <div class="flex items-center justify-between mb-2">
        <span class="text-xs font-medium text-text-secondary">Qwen 回复</span>
        <span v-if="modelName" class="text-xs text-text-secondary">{{ modelName }}</span>
      </div>
      <p class="text-sm text-text-primary whitespace-pre-wrap leading-relaxed">{{ resultContent }}</p>
    </div>

    <!-- 错误提示 -->
    <p v-if="errorMsg" class="text-xs text-red-500">{{ errorMsg }}</p>

    <p v-if="description" class="text-xs text-text-secondary">{{ description }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { aiApi } from '@/api'

const props = defineProps<{
  modelValue?: { prompt?: string; response?: string; model?: string }
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: { prompt?: string; response?: string; model?: string }]
}>()

const prompt = ref(props.modelValue?.prompt || '')
const generating = ref(false)
const resultContent = ref(props.modelValue?.response || '')
const modelName = ref(props.modelValue?.model || '')
const errorMsg = ref('')
const statusText = ref('')

const buttonText = computed(() => {
  if (generating.value) return '生成中...'
  return '调用 Qwen'
})

const statusClass = computed(() => {
  if (statusText.value.includes('失败')) return 'text-red-500'
  if (statusText.value.includes('完成')) return 'text-accent'
  return 'text-primary'
})

async function callQwen() {
  if (!prompt.value.trim()) return

  generating.value = true
  errorMsg.value = ''
  statusText.value = '任务启动中...'
  resultContent.value = ''
  modelName.value = ''

  try {
    const { data: genRes } = await aiApi.generate({ prompt: prompt.value.trim() })
    const jobId = genRes.job_id

    statusText.value = '生成中...'

    // 轮询查询结果
    const result = await pollStatus(jobId)

    if (result.content) {
      resultContent.value = result.content
      modelName.value = result.model || ''
      statusText.value = '生成完成'
      emit('update:modelValue', {
        prompt: prompt.value,
        response: result.content,
        model: result.model,
      })
    } else if (result.error) {
      errorMsg.value = result.error
      statusText.value = '生成失败'
    }
  } catch (e: any) {
    errorMsg.value = e.response?.data?.detail || '调用失败'
    statusText.value = '调用失败'
  } finally {
    generating.value = false
  }
}

async function pollStatus(jobId: string, maxAttempts = 60): Promise<{ content?: string; model?: string; error?: string }> {
  for (let i = 0; i < maxAttempts; i++) {
    await new Promise((r) => setTimeout(r, 1000))
    const { data } = await aiApi.getStatus(jobId)

    if (data.status === 'completed' && data.result) {
      return {
        content: data.result.content,
        model: data.result.model,
      }
    }
    if (data.status === 'failed') {
      return { error: data.error || '生成失败' }
    }

    statusText.value = `生成中 ${data.progress || 0}%`
  }
  return { error: '生成超时，请稍后查询' }
}
</script>
