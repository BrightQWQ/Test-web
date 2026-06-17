<template>
  <div class="space-y-2">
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

    <!-- 空状态：紧凑条带 -->
    <div
      v-if="!modelValue"
      ref="dropZone"
      class="group relative flex items-center gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 transition-all hover:border-primary hover:bg-primary/5"
      :class="{ 'border-primary bg-primary/5 ring-2 ring-primary/20': isDragging }"
      @dragenter.prevent="isDragging = true"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="handleDrop"
    >
      <input
        ref="fileInput"
        type="file"
        :accept="acceptTypes"
        class="hidden"
        @change="handleFileSelect"
      >
      <!-- 文件图标 -->
      <svg
        class="h-5 w-5 shrink-0 text-slate-400 group-hover:text-primary"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          v-if="fileType === 'audio'"
          stroke-linecap="round"
          stroke-linejoin="round"
          stroke-width="1.5"
          d="M9 19V6l12-3v13M9 10l12-3"
        />
        <path
          v-else
          stroke-linecap="round"
          stroke-linejoin="round"
          stroke-width="1.5"
          d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
        />
      </svg>

      <span class="flex-1 text-sm text-text-secondary truncate">
        {{ uploading ? `上传中 ${progress}%` : placeholderText }}
      </span>

      <button
        type="button"
        class="shrink-0 text-sm font-medium text-primary hover:text-primary/80 disabled:opacity-50"
        :disabled="uploading"
        @click="fileInput?.click()"
      >
        {{ uploading ? '上传中...' : '选择文件' }}
      </button>
    </div>

    <!-- 有数据状态：展开为播放器 -->
    <div
      v-else
      class="card overflow-hidden"
    >
      <div class="flex items-center justify-between px-4 py-2 border-b border-slate-100 bg-slate-50/50">
        <span class="text-sm truncate">{{ modelValue.filename || '已上传文件' }}</span>
        <button
          v-if="!disabled"
          class="text-red-500 text-xs hover:underline shrink-0 ml-2"
          @click="$emit('update:modelValue', undefined)"
        >
          删除
        </button>
      </div>
      <div class="p-2">
        <AudioWaveform
          v-if="fileType === 'audio'"
          :url="fullUrl"
        />
        <video
          v-else-if="fileType === 'video'"
          :src="fullUrl"
          controls
          class="w-full max-h-80 rounded object-contain"
        />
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
import { ref, computed } from 'vue'
import { uploadApi } from '@/api'
import AudioWaveform from '@/shared/ui/AudioWaveform.vue'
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
const isDragging = ref(false)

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

const placeholderText = computed(() => {
  if (props.fileType === 'audio') return '拖拽音频文件到此处，或点击选择'
  if (props.fileType === 'video') return '拖拽视频文件到此处，或点击选择'
  return '拖拽文件到此处，或点击选择'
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
    isDragging.value = false
  }
}

function handleFileSelect(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) uploadFile(file)
}

function handleDrop(e: DragEvent) {
  isDragging.value = false
  const file = e.dataTransfer?.files[0]
  if (file) uploadFile(file)
}
</script>
