<template>
  <!-- 预置媒体字段：只读展示管理员上传的媒体文件（视频/音频） -->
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

    <div
      v-if="presetFile"
      class="card p-4 space-y-2"
    >
      <div class="flex items-center justify-between">
        <span class="text-sm truncate">{{ presetFile.filename }}</span>
      </div>
      <video
        v-if="presetFile.type?.startsWith('video/')"
        :src="fullUrl(presetFile.url)"
        controls
        class="w-full max-h-64 rounded"
      />
      <AudioWaveform
        v-else-if="presetFile.type?.startsWith('audio/')"
        :url="fullUrl(presetFile.url)"
        class="w-full"
      />
      <div
        v-else
        class="text-sm text-text-secondary"
      >
        不支持的文件类型: {{ presetFile.type }}
      </div>
    </div>

    <p
      v-else
      class="text-sm text-text-secondary"
    >
      管理员尚未上传预置媒体
    </p>

    <p
      v-if="description"
      class="text-xs text-text-secondary"
    >
      {{ description }}
    </p>
  </div>
</template>

<script setup lang="ts">
import AudioWaveform from '@/shared/ui/AudioWaveform.vue'

const props = defineProps<{
  label?: string
  required?: boolean
  description?: string
  presetFile?: { url: string; type: string; filename: string }
}>()

function fullUrl(url: string): string {
  if (!url) return ''
  return url.startsWith('http') ? url : window.location.origin + url
}
</script>
