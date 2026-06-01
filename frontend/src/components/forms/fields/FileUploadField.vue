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
      <!-- 选择文件按钮：点击打开系统文件选择器，支持拖拽上传 -->
      <button type="button" @click="fileInput?.click()" class="btn-primary text-sm" :disabled="disabled || uploading">
        {{ uploading ? `上传中 ${progress}%` : '选择文件' }}
      </button>
      <p class="text-xs text-text-secondary mt-2">支持 {{ acceptTypes }}，最大 100MB</p>
    </div>

    <div v-else class="card p-4">
      <div class="flex items-center justify-between mb-2">
        <span class="text-sm truncate">{{ modelValue.filename || '已上传文件' }}</span>
        <!-- 删除已上传的文件 -->
        <button v-if="!disabled" @click="$emit('update:modelValue', undefined)" class="text-red-500 text-xs hover:underline">删除</button>
      </div>
      <audio
        v-if="fileType === 'audio'"
        ref="audioEl"
        :src="fullUrl"
        controls
        class="w-full"
        @play="isPlaying = true"
        @pause="isPlaying = false"
        @timeupdate="onTimeUpdate"
        @loadedmetadata="onLoadedMetadata"
      />
      <video v-else-if="fileType === 'video'" :src="fullUrl" controls class="w-full max-h-96 rounded object-contain" />
    </div>

    <p v-if="description" class="text-xs text-text-secondary">{{ description }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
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
const audioEl = ref<HTMLAudioElement | null>(null)
const isPlaying = ref(false)
const currentTime = ref(0)
const duration = ref(0)

const fullUrl = computed(() => {
  if (!props.modelValue?.url) return ''
  return props.modelValue.url.startsWith('http')
    ? props.modelValue.url
    : window.location.origin + props.modelValue.url
})

const acceptTypes = computed(() => {
  if (props.fileType === 'audio') return 'audio/*'
  if (props.fileType === 'video') return 'video/*'
  return 'audio/*,video/*'
})

function onTimeUpdate() {
  if (audioEl.value) {
    currentTime.value = audioEl.value.currentTime
  }
}

function onLoadedMetadata() {
  if (audioEl.value) {
    duration.value = audioEl.value.duration
  }
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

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
