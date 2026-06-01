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

      <!-- 提示词输入：描述音乐风格、乐器、情绪等 -->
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

      <!-- 开始生成：调用 Lyria API 生成歌曲，轮询状态最多 6 分钟 -->
      <button
        v-if="!disabled"
        type="button"
        @click="handleGenerate"
        :disabled="isGenerating"
        class="btn-primary text-sm w-full"
      >
        {{ isGenerating ? `生成中 ${progress}%...` : '开始生成' }}
      </button>

      <!-- 生成结果：音频播放器 + 下载链接 -->
      <div v-if="audioUrl" class="space-y-3">
        <div class="card p-3 space-y-2">
          <p class="text-xs font-medium text-text-secondary">生成结果</p>
          <audio :src="audioUrl" controls class="w-full" />
          <!-- 下载生成的音频文件 -->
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
import { lyriaApi } from '@/api'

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

function sleep(ms: number) {
  return new Promise(resolve => setTimeout(resolve, ms))
}

async function handleGenerate() {
  isGenerating.value = true
  progress.value = 0
  error.value = ''
  audioUrl.value = ''
  lyricsText.value = ''

  try {
    const { data } = await lyriaApi.generate({
      song_name: internalValue.value.song_name || '',
      model: internalValue.value.model || 'lyria-3-pro',
      output_format: internalValue.value.output_format || 'MP3',
      prompt: internalValue.value.prompt,
    })

    jobId.value = data.job_id

    // 轮询状态
    for (let i = 0; i < 120; i++) {
      await sleep(3000)
      const { data: status } = await lyriaApi.getStatus(data.job_id)
      progress.value = status.progress || 0

      if (status.status === 'completed') {
        audioUrl.value = status.result?.audio_url || ''
        lyricsText.value = status.result?.text || ''
        progress.value = 100
        break
      } else if (status.status === 'failed') {
        throw new Error(status.error || '生成失败')
      }
    }
  } catch (e: any) {
    error.value = e.response?.data?.detail || e.message
  } finally {
    isGenerating.value = false
  }
}
</script>
