<template>
  <div class="space-y-2">
    <label v-if="label" class="block text-sm font-medium text-text-primary">
      {{ label }}
      <span v-if="required" class="text-red-500">*</span>
    </label>

    <div
      v-if="!modelValue"
      class="border-2 border-dashed border-slate-300 rounded-lg p-8 text-center hover:border-primary transition-colors"
      @dragover.prevent
      @drop.prevent="handleDrop"
    >
      <input
        type="file"
        :accept="acceptTypes"
        class="hidden"
        ref="fileInput"
        @change="handleFileSelect"
      />
      <p class="text-sm text-text-secondary mb-2">拖拽文件到此处，或</p>
      <button type="button" @click="fileInput?.click()" class="btn-primary text-sm" :disabled="disabled || uploading">
        {{ uploading ? `上传中 ${progress}%` : '选择文件' }}
      </button>
      <p class="text-xs text-text-secondary mt-2">支持 {{ acceptTypes }}，最大 100MB</p>
    </div>

    <div v-else class="card p-4">
      <div class="flex items-center justify-between mb-2">
        <span class="text-sm truncate">{{ modelValue.filename || '已上传文件' }}</span>
        <button v-if="!disabled" @click="$emit('update:modelValue', undefined)" class="text-red-500 text-xs hover:underline">删除</button>
      </div>
      <div v-if="fileType === 'audio'" class="space-y-2">
        <div ref="waveContainer" class="w-full rounded bg-slate-50 cursor-pointer" />
        <div class="flex items-center gap-3">
          <button
            type="button"
            @click="togglePlay"
            class="w-8 h-8 flex items-center justify-center rounded-full bg-primary text-white text-xs hover:bg-sky-600 transition-colors"
          >
            {{ isPlaying ? '⏸' : '▶' }}
          </button>
          <span class="text-xs text-text-secondary">
            {{ formatTime(currentTime) }} / {{ formatTime(duration) }}
          </span>
        </div>
      </div>
      <video v-else-if="fileType === 'video'" :src="modelValue.url" controls class="w-full rounded" />
    </div>

    <p v-if="description" class="text-xs text-text-secondary">{{ description }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onUnmounted, nextTick } from 'vue'
import WaveSurfer from 'wavesurfer.js'
import { uploadApi } from '@/api'
import type { UploadResponse } from '@/types'

const props = defineProps<{
  modelValue?: UploadResponse
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
  fileType?: 'audio' | 'video'
}>()

const emit = defineEmits<{
  'update:modelValue': [value: UploadResponse | undefined]
}>()

const fileInput = ref<HTMLInputElement | null>(null)
const uploading = ref(false)
const progress = ref(0)
const waveContainer = ref<HTMLDivElement | null>(null)
const isPlaying = ref(false)
const currentTime = ref(0)
const duration = ref(0)
let waveSurfer: WaveSurfer | null = null

const acceptTypes = computed(() => {
  if (props.fileType === 'audio') return 'audio/*'
  if (props.fileType === 'video') return 'video/*'
  return 'audio/*,video/*'
})

function destroyWaveSurfer() {
  if (waveSurfer) {
    waveSurfer.destroy()
    waveSurfer = null
  }
  isPlaying.value = false
  currentTime.value = 0
  duration.value = 0
}

async function initWaveSurfer() {
  destroyWaveSurfer()
  if (!waveContainer.value || !props.modelValue?.url) return

  await nextTick()

  waveSurfer = WaveSurfer.create({
    container: waveContainer.value,
    waveColor: '#bae6fd',
    progressColor: '#0ea5e9',
    cursorColor: '#1e293b',
    barWidth: 2,
    barGap: 1,
    barRadius: 2,
    height: 80,
    url: props.modelValue.url,
  })

  waveSurfer.on('ready', () => {
    duration.value = waveSurfer?.getDuration() || 0
  })

  waveSurfer.on('play', () => {
    isPlaying.value = true
  })

  waveSurfer.on('pause', () => {
    isPlaying.value = false
  })

  waveSurfer.on('timeupdate', (time: number) => {
    currentTime.value = time
  })

  waveSurfer.on('interaction', () => {
    waveSurfer?.play()
  })
}

function togglePlay() {
  if (!waveSurfer) return
  waveSurfer.playPause()
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

watch(
  () => props.modelValue?.url,
  (url) => {
    if (url && props.fileType === 'audio') {
      initWaveSurfer()
    } else {
      destroyWaveSurfer()
    }
  },
  { immediate: true }
)

onUnmounted(() => {
  destroyWaveSurfer()
})

async function uploadFile(file: File) {
  uploading.value = true
  progress.value = 0
  try {
    const { data } = await uploadApi.upload(file, (percent) => {
      progress.value = percent
    })
    emit('update:modelValue', data)
  } catch (e) {
    alert('上传失败')
  } finally {
    uploading.value = false
  }
}

function handleFileSelect(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) uploadFile(file)
}

function handleDrop(e: DragEvent) {
  const file = e.dataTransfer?.files[0]
  if (file) uploadFile(file)
}
</script>
