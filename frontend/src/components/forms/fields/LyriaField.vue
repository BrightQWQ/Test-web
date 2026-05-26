<template>
  <div class="space-y-2">
    <label v-if="label" class="block text-sm font-medium text-text-primary">
      {{ label }}
      <span v-if="required" class="text-red-500">*</span>
    </label>

    <div class="space-y-4">
      <!-- 歌名 -->
      <div>
        <label class="block text-xs font-medium text-text-secondary mb-1">歌名</label>
        <input
          v-model="internalValue.song_name"
          :disabled="disabled || isGenerating"
          class="input text-sm"
          placeholder="为歌曲命名（用于输出文件名）"
        />
      </div>

      <!-- 模型 + 输出格式 -->
      <div class="grid grid-cols-2 gap-3">
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">模型</label>
          <select v-model="internalValue.model" :disabled="disabled || isGenerating" class="input text-sm">
            <option value="">请选择</option>
            <option value="lyria-3-pro">lyria-3-pro（完整歌曲）</option>
          </select>
        </div>
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">输出格式</label>
          <select v-model="internalValue.output_format" :disabled="disabled || isGenerating" class="input text-sm">
            <option value="">请选择</option>
            <option value="MP3">MP3</option>
            <option value="WAV">WAV</option>
          </select>
        </div>
      </div>

      <!-- 提示词 -->
      <div>
        <label class="block text-xs font-medium text-text-secondary mb-1">
          提示词输入
          <span v-if="required" class="text-red-500">*</span>
        </label>
        <textarea
          v-model="internalValue.prompt"
          :disabled="disabled || isGenerating"
          rows="4"
          class="input text-sm resize-none"
          placeholder="描述你想生成的音乐风格、乐器、情绪、BPM 等..."
        />
      </div>

      <!-- 生成按钮 -->
      <button
        v-if="!disabled"
        type="button"
        @click="handleGenerate"
        :disabled="isGenerating"
        class="btn-primary text-sm w-full"
      >
        {{ isGenerating ? `生成中 ${progress}%...` : '开始生成' }}
      </button>

      <!-- 生成结果 -->
      <div v-if="audioUrl" class="space-y-3">
        <div class="card p-3 space-y-2">
          <p class="text-xs font-medium text-text-secondary">生成结果</p>
          <audio :src="audioUrl" controls class="w-full" />
          <a v-if="audioUrl" :href="audioUrl" download class="text-sm text-primary hover:underline">下载音频</a>
        </div>
        <div v-if="lyricsText" class="bg-slate-50 rounded p-3">
          <p class="text-xs font-medium text-text-secondary mb-1">歌词/描述</p>
          <pre class="text-xs whitespace-pre-wrap">{{ lyricsText }}</pre>
        </div>
      </div>

      <!-- 错误提示 -->
      <p v-if="error" class="text-sm text-red-500">{{ error }}</p>
    </div>

    <p v-if="description" class="text-xs text-text-secondary">{{ description }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'

const props = defineProps<{
  modelValue?: Record<string, any>
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: Record<string, any>]
}>()

const internalValue = computed({
  get: () => props.modelValue || {},
  set: (val) => emit('update:modelValue', val),
})

const isGenerating = ref(false)
const progress = ref(0)
const audioUrl = ref('')
const lyricsText = ref('')
const error = ref('')
const jobId = ref('')

const canGenerate = computed(() => {
  return internalValue.value.prompt?.trim()
})

async function handleGenerate() {
  console.log('[Lyria] ========== 按钮被点击 ==========')
  console.log('[Lyria] 开始生成', {
    song_name: internalValue.value.song_name,
    model: internalValue.value.model,
    output_format: internalValue.value.output_format,
    prompt: internalValue.value.prompt,
  })
  isGenerating.value = true
  progress.value = 0
  error.value = ''
  audioUrl.value = ''
  lyricsText.value = ''

  try {
    const token = localStorage.getItem('token')
    console.log('[Lyria] token:', token ? '已设置' : '未设置')

    console.log('[Lyria] 发送请求')
    const res = await fetch('/api/lyria/generate', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('token') || ''}`,
      },
      body: JSON.stringify({
        song_name: internalValue.value.song_name || '',
        model: internalValue.value.model || 'lyria-3-pro',
        output_format: internalValue.value.output_format || 'MP3',
        prompt: internalValue.value.prompt,
      }),
    })

    console.log('[Lyria] 响应状态:', res.status)
    if (!res.ok) {
      const data = await res.json()
      console.error('[Lyria] 响应错误:', data)
      throw new Error(data.detail || '生成失败')
    }

    const { job_id } = await res.json()
    console.log('[Lyria] 任务ID:', job_id)
    jobId.value = job_id

    // 轮询状态
    const poll = setInterval(async () => {
      try {
        console.log('[Lyria] 轮询状态...')
        const statusRes = await fetch(`/api/lyria/status/${job_id}`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token') || ''}`,
          },
        })
        const data = await statusRes.json()
        console.log('[Lyria] 状态:', data.status, '进度:', data.progress)
        progress.value = data.progress || 0

        if (data.status === 'completed') {
          clearInterval(poll)
          isGenerating.value = false
          audioUrl.value = data.result?.audio_url || ''
          lyricsText.value = data.result?.text || ''
          progress.value = 100
          console.log('[Lyria] 完成:', audioUrl.value)
        } else if (data.status === 'failed') {
          clearInterval(poll)
          isGenerating.value = false
          error.value = data.error || '生成失败'
          console.error('[Lyria] 失败:', error.value)
        }
      } catch (e: any) {
        clearInterval(poll)
        isGenerating.value = false
        error.value = e.message
        console.error('[Lyria] 轮询异常:', e)
      }
    }, 3000)
  } catch (e: any) {
    isGenerating.value = false
    error.value = e.message
    console.error('[Lyria] 生成异常:', e)
  }
}
</script>
