<template>
  <div class="space-y-4">
    <label
      v-if="label"
      class="block text-sm font-medium text-text-primary"
    >
      {{ label }}
      <span
        v-if="required"
        class="text-red-500"
      >*</span>
    </label>

    <!-- ===== 当前编辑区 ===== -->
    <div class="card">
      <div class="p-4 space-y-4">
        <!-- 歌名 -->
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">歌名</label>
          <input
            :value="songName"
            :disabled="disabled || isGenerating"
            class="input text-sm"
            placeholder="为歌曲命名（用于输出文件名）"
            @input="updateField('song_name', ($event.target as HTMLInputElement).value)"
          >
        </div>

        <!-- 模型 + 输出格式 -->
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-medium text-text-secondary mb-1">模型</label>
            <select
              :value="modelVal"
              :disabled="disabled || isGenerating"
              class="input text-sm"
              @change="updateField('model', ($event.target as HTMLSelectElement).value)"
            >
              <option value="">
                请选择
              </option>
              <option value="lyria-3-pro">
                lyria-3-pro（完整歌曲）
              </option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-text-secondary mb-1">输出格式</label>
            <select
              :value="outputFormat"
              :disabled="disabled || isGenerating"
              class="input text-sm"
              @change="updateField('output_format', ($event.target as HTMLSelectElement).value)"
            >
              <option value="">
                请选择
              </option>
              <option value="MP3">
                MP3
              </option>
              <option value="WAV">
                WAV
              </option>
            </select>
          </div>
        </div>

        <!-- 提示词输入 -->
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">
            提示词输入
            <span
              v-if="required"
              class="text-red-500"
            >*</span>
          </label>
          <textarea
            :value="promptVal"
            :disabled="disabled || isGenerating"
            rows="4"
            class="input text-sm resize-none"
            placeholder="描述你想生成的音乐风格、乐器、情绪、BPM 等..."
            @input="updateField('prompt', ($event.target as HTMLTextAreaElement).value)"
          />
        </div>

        <!-- 当前版本列表 -->
        <div
          v-if="displayVersions.length"
          class="space-y-3"
        >
          <div
            v-for="(version, idx) in displayVersions"
            :key="version.created_at || idx"
            class="bg-slate-50 rounded-lg p-3 space-y-3 border border-slate-100"
          >
            <div class="flex items-center justify-between">
              <span class="text-xs font-medium text-text-secondary">版本 {{ displayVersions.length - idx }}</span>
              <button
                v-if="!disabled"
                type="button"
                class="text-xs text-red-500 hover:underline"
                @click="removeVersion(originalIndex(idx))"
              >
                删除
              </button>
            </div>
            <AudioWaveform :url="version.audio_url" />
            <details
              v-if="version.text"
              class="bg-white rounded-lg group border border-slate-100"
            >
              <summary class="text-xs font-medium py-2 px-3 cursor-pointer list-none flex items-center justify-between select-none">
                <span>歌词/描述</span>
                <svg
                  class="w-3.5 h-3.5 text-text-secondary transition-transform group-open:rotate-180"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M19 9l-7 7-7-7"
                  />
                </svg>
              </summary>
              <div class="px-3 pb-3">
                <pre class="text-xs whitespace-pre-wrap break-all">{{ version.text }}</pre>
              </div>
            </details>
            <a
              :href="version.audio_url"
              download
              class="text-sm text-primary hover:underline"
            >下载音频</a>
          </div>
        </div>

        <!-- 错误提示 -->
        <p
          v-if="error"
          class="text-sm text-red-500"
        >
          {{ error }}
        </p>
      </div>

      <!-- 底部操作栏：格式塔内聚 -->
      <div
        v-if="!disabled"
        class="flex items-center gap-2 px-4 py-3 border-t border-slate-100 bg-slate-50/50 rounded-b-lg"
      >
        <button
          type="button"
          :disabled="isGenerating || !canGenerate"
          class="btn-primary text-sm flex-1"
          @click="handleGenerate"
        >
          {{ buttonText }}
        </button>
        <button
          v-if="canKeep"
          type="button"
          class="btn-accent text-sm flex-1"
          @click="keepCurrent"
        >
          保留本次结果
        </button>
      </div>
    </div>

    <!-- ===== 已保留的会话列表 ===== -->
    <div
      v-if="sessions.length"
      class="space-y-3"
    >
      <div class="text-xs font-medium text-text-secondary px-1">
        已保留记录（{{ sessions.length }}）
      </div>
      <div
        v-for="(session, sIdx) in sessions"
        :key="sIdx"
        class="card p-3 space-y-3"
      >
        <details class="group">
          <summary class="cursor-pointer list-none flex items-center justify-between select-none">
            <div class="flex items-center gap-2 min-w-0">
              <span class="text-xs font-medium text-text-secondary shrink-0">#{{ sIdx + 1 }}</span>
              <span class="text-sm truncate">{{ session.song_name || '未命名' }}</span>
            </div>
            <svg
              class="w-4 h-4 text-text-secondary transition-transform group-open:rotate-180 shrink-0"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M19 9l-7 7-7-7"
              />
            </svg>
          </summary>

          <div class="mt-3 space-y-3">
            <div class="space-y-1">
              <div
                v-if="session.song_name"
                class="text-xs"
              >
                <span class="text-text-secondary">歌名：</span>{{ session.song_name }}
              </div>
              <div class="text-xs">
                <span class="text-text-secondary">模型：</span>{{ session.model }}
              </div>
              <div class="text-xs">
                <span class="text-text-secondary">格式：</span>{{ session.output_format }}
              </div>
              <div class="text-xs">
                <span class="text-text-secondary">提示词：</span>
                <p class="whitespace-pre-wrap break-all">
                  {{ session.prompt }}
                </p>
              </div>
            </div>

            <!-- 该会话的版本列表 -->
            <div
              v-for="(version, vIdx) in session.versions"
              :key="vIdx"
              class="bg-slate-50 rounded-lg p-3 space-y-2 border border-slate-100"
            >
              <span class="text-xs font-medium text-text-secondary">版本 {{ vIdx + 1 }}</span>
              <AudioWaveform :url="version.audio_url" />
              <details
                v-if="version.text"
                class="bg-white rounded-lg group border border-slate-100"
              >
                <summary class="text-xs font-medium py-2 px-3 cursor-pointer list-none flex items-center justify-between select-none">
                  <span>歌词/描述</span>
                  <svg
                    class="w-3.5 h-3.5 text-text-secondary transition-transform group-open:rotate-180"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      stroke-linecap="round"
                      stroke-linejoin="round"
                      stroke-width="2"
                      d="M19 9l-7 7-7-7"
                    />
                  </svg>
                </summary>
                <div class="px-3 pb-3">
                  <pre class="text-xs whitespace-pre-wrap break-all">{{ version.text }}</pre>
                </div>
              </details>
              <a
                :href="version.audio_url"
                download
                class="text-sm text-primary hover:underline"
              >下载音频</a>
            </div>
          </div>
        </details>
      </div>
    </div>

    <p
      v-if="description"
      class="text-xs text-text-secondary"
    >
      {{ description }}
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { lyriaApi } from '@/api'
import AudioWaveform from '@/shared/ui/AudioWaveform.vue'

interface LyriaVersion {
  audio_url: string
  text: string
  created_at: string
}

interface LyriaSession {
  song_name: string
  model: string
  output_format: string
  prompt: string
  versions: LyriaVersion[]
}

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

/** 当前表单值（带默认值） */
const current = computed(() => ({
  song_name: '',
  model: 'lyria-3-pro',
  output_format: 'MP3',
  prompt: '',
  versions: [] as LyriaVersion[],
  sessions: [] as LyriaSession[],
  ...props.modelValue,
}))

const songName = computed(() => current.value.song_name)
const modelVal = computed(() => current.value.model)
const outputFormat = computed(() => current.value.output_format)
const promptVal = computed(() => current.value.prompt)
const sessions = computed(() => current.value.sessions || [])

function updateField(key: string, val: string) {
  emit('update:modelValue', { ...current.value, [key]: val })
}

/** 从 modelValue 解析当前版本列表 */
const rawVersions = computed(() => {
  const val = current.value
  if (val.versions && Array.isArray(val.versions)) {
    return val.versions as LyriaVersion[]
  }
  if (val.audio_url) {
    return [{ audio_url: val.audio_url, text: val.text || '', created_at: '' }]
  }
  return []
})

const displayVersions = computed(() => [...rawVersions.value].reverse())

function originalIndex(displayIdx: number) {
  return rawVersions.value.length - 1 - displayIdx
}

const isGenerating = ref(false)
const progress = ref(0)
const error = ref('')

const canGenerate = computed(() => current.value.prompt?.trim().length > 0)

const canKeep = computed(() => {
  return rawVersions.value.length > 0
})

const buttonText = computed(() => {
  if (isGenerating.value) return `生成中 ${progress.value}%...`
  return rawVersions.value.length > 0 ? '再次生成' : '开始生成'
})

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

async function handleGenerate() {
  if (!canGenerate.value) return

  isGenerating.value = true
  progress.value = 0
  error.value = ''

  try {
    const { data } = await lyriaApi.generate({
      song_name: current.value.song_name || '',
      model: current.value.model || 'lyria-3-pro',
      output_format: current.value.output_format || 'MP3',
      prompt: current.value.prompt,
    })

    const jobId = data.job_id

    for (let i = 0; i < 120; i++) {
      await sleep(3000)
      const { data: status } = await lyriaApi.getStatus(jobId)
      progress.value = status.progress || 0

      if (status.status === 'completed') {
        const resultAudio = status.result?.audio_url || ''
        const resultText = status.result?.text || ''
        progress.value = 100

        const newVersion: LyriaVersion = {
          audio_url: resultAudio,
          text: resultText,
          created_at: new Date().toISOString(),
        }

        const next = { ...current.value }

        if (!next.versions) {
          delete next.audio_url
          delete next.text
        }

        next.versions = [...(next.versions || []), newVersion]
        emit('update:modelValue', next)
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

function removeVersion(originalIdx: number) {
  const next = { ...current.value }
  if (next.versions && Array.isArray(next.versions)) {
    next.versions = next.versions.filter((_, i) => i !== originalIdx)
    if (next.versions.length === 0) {
      delete next.versions
    }
    emit('update:modelValue', next)
  }
}

/** 保留当前结果，清空编辑区 */
function keepCurrent() {
  const next = { ...current.value }

  const session: LyriaSession = {
    song_name: next.song_name || '',
    model: next.model || 'lyria-3-pro',
    output_format: next.output_format || 'MP3',
    prompt: next.prompt || '',
    versions: next.versions ? [...next.versions] : [],
  }

  next.sessions = [...(next.sessions || []), session]

  // 清空当前编辑区
  next.song_name = ''
  next.model = 'lyria-3-pro'
  next.output_format = 'MP3'
  next.prompt = ''
  delete next.versions
  delete next.audio_url
  delete next.text

  emit('update:modelValue', next)
}
</script>
