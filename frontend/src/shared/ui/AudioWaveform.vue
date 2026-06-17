<template>
  <div class="space-y-3">
    <div
      ref="containerRef"
      class="w-full"
    />

    <div class="flex items-center gap-3">
      <button
        type="button"
        :disabled="!isReady"
        class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-white hover:opacity-90 disabled:opacity-40 disabled:cursor-not-allowed transition-opacity"
        @click="togglePlay"
      >
        <svg
          v-if="isPlaying"
          class="w-4 h-4"
          fill="currentColor"
          viewBox="0 0 24 24"
        >
          <rect
            x="6"
            y="4"
            width="4"
            height="16"
          />
          <rect
            x="14"
            y="4"
            width="4"
            height="16"
          />
        </svg>
        <svg
          v-else
          class="w-4 h-4"
          fill="currentColor"
          viewBox="0 0 24 24"
        >
          <path d="M8 5v14l11-7z" />
        </svg>
        {{ isPlaying ? '暂停' : '播放' }}
      </button>

      <span class="text-xs text-text-secondary font-mono">
        {{ formatTime(currentTime) }} / {{ formatTime(duration) }}
      </span>

      <span
        v-if="error"
        class="text-xs text-red-500"
      >{{ error }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted } from 'vue'
import WaveSurfer from 'wavesurfer.js'

const props = defineProps<{
  url: string
}>()

const containerRef = ref<HTMLElement | null>(null)
const waveSurfer = ref<WaveSurfer | null>(null)
const isReady = ref(false)
const isPlaying = ref(false)
const currentTime = ref(0)
const duration = ref(0)
const error = ref('')

function formatTime(seconds: number): string {
  if (!seconds || isNaN(seconds)) return '00:00'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
}

function createWaveSurfer(url: string) {
  if (!containerRef.value) return
  destroyWaveSurfer()

  error.value = ''
  isReady.value = false
  currentTime.value = 0
  duration.value = 0

  const ws = WaveSurfer.create({
    container: containerRef.value,
    waveColor: 'rgb(var(--color-primary-rgb) / 0.35)',
    progressColor: 'rgb(var(--color-primary-rgb))',
    cursorColor: '#EF4444',
    cursorWidth: 2,
    barWidth: 2,
    barGap: 1,
    barRadius: 2,
    height: 80,
    url,
  })

  ws.on('ready', () => {
    isReady.value = true
    duration.value = ws.getDuration()
  })

  ws.on('play', () => {
    isPlaying.value = true
  })

  ws.on('pause', () => {
    isPlaying.value = false
  })

  ws.on('timeupdate', (time: number) => {
    currentTime.value = time
  })

  ws.on('error', (err: Error | string) => {
    error.value = typeof err === 'string' ? err : err?.message || '音频加载失败'
    isReady.value = false
  })

  waveSurfer.value = ws
}

function destroyWaveSurfer() {
  if (waveSurfer.value) {
    waveSurfer.value.destroy()
    waveSurfer.value = null
  }
}

function togglePlay() {
  waveSurfer.value?.playPause()
}

onMounted(() => {
  if (props.url) createWaveSurfer(props.url)
})

onUnmounted(() => {
  destroyWaveSurfer()
})

watch(() => props.url, (newUrl) => {
  if (newUrl) createWaveSurfer(newUrl)
})
</script>
