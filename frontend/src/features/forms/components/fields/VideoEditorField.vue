<template>
  <div class="space-y-2">
    <label v-if="label" class="block text-sm font-medium text-text-primary">
      {{ label }}
      <span v-if="required" class="text-red-500">*</span>
    </label>

    <!-- 视频上传区：支持拖拽或点击选择视频文件 -->
    <div v-if="!videoUrl" class="space-y-2">
      <div
        class="border-2 border-dashed border-slate-300 rounded-lg p-8 text-center hover:border-primary transition-colors"
        @dragover.prevent
        @drop.prevent="handleDrop"
      >
        <input
          type="file"
          accept="video/*"
          class="hidden"
          ref="fileInput"
          @change="handleFileSelect"
        />
        <p class="text-sm text-text-secondary mb-2">拖拽视频到此处，或</p>
        <button type="button" @click="fileInput?.click()" class="btn-primary text-sm" :disabled="uploading">
          {{ uploading ? `上传中 ${progress}%` : '选择视频' }}
        </button>
        <p class="text-xs text-text-secondary mt-2">支持 MP4/MOV/WEBM/AVI</p>
      </div>
    </div>

    <!-- 视频编辑区：播放器 + 时间轴 + 剪辑控制 -->
    <div v-else class="space-y-3">
      <!-- 视频播放器 -->
      <div class="relative rounded-lg overflow-hidden bg-black">
        <video
          ref="videoEl"
          :src="videoUrl"
          class="w-full max-h-96"
          @loadedmetadata="onLoadedMetadata"
          @timeupdate="onTimeUpdate"
          controls
        />
      </div>

      <!-- 剪辑控制 -->
      <div v-if="duration > 0" class="bg-slate-50 border border-slate-200 rounded-lg p-4 space-y-3">
        <!-- 音频处理模式选择：提交后由服务器执行音频滤镜 -->
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="text-sm font-medium">音频处理</span>
            <select
              v-model="audioMode"
              @change="save"
              :disabled="disabled"
              class="input text-sm py-1"
            >
              <option value="keep">保留原声</option>
              <option value="mute">静音（去掉声音）</option>
              <option value="video_black">视频黑屏（只保留声音）</option>
            </select>
          </div>
          <span class="text-xs text-text-secondary">
            {{ segments.length }} 段 / 总时长 {{ formatTime(totalSegmentDuration) }}
          </span>
        </div>

        <!-- 时间轴 -->
        <div
          class="relative h-12 bg-slate-200 rounded overflow-hidden select-none"
          @mousedown="onTimelineMouseDown"
          ref="timelineEl"
        >
          <!-- 删除区域（斜线纹理） -->
          <div class="absolute inset-0 opacity-20"
            style="background-image: repeating-linear-gradient(45deg, transparent, transparent 6px, #64748b 6px, #64748b 7px);"
          />

          <!-- 保留片段 -->
          <div
            v-for="(seg, idx) in segments"
            :key="idx"
            class="absolute top-0 h-full flex items-center justify-center text-[10px] text-white font-bold overflow-hidden transition-all"
            :class="idx === activeSegmentIndex ? 'bg-primary z-20 ring-2 ring-white' : 'bg-primary/70 z-10 hover:bg-primary/80'"
            :style="segmentStyle(seg)"
            @mousedown.stop="onSegmentMouseDown(idx, $event)"
          >
            <span v-if="(seg.end - seg.start) / duration > 0.06">{{ idx + 1 }}</span>
          </div>

          <!-- 当前播放位置（可拖动） -->
          <div
            class="absolute top-0 h-full w-3 -ml-1.5 z-20 cursor-ew-resize group"
            :style="{ left: `${(currentTime / duration) * 100}%` }"
            @mousedown.stop="startScrub"
          >
            <div class="absolute left-1/2 top-0 h-full w-0.5 bg-red-500 -translate-x-1/2" />
            <div class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-3.5 h-3.5 bg-red-500 rounded-full shadow ring-2 ring-white group-hover:scale-110 transition-transform" />
          </div>

          <!-- 选中片段的起点滑块 -->
          <div
            v-if="activeSegment && !disabled"
            class="absolute top-0 h-full w-5 bg-white border-2 border-primary rounded-l cursor-ew-resize flex items-center justify-center z-30 shadow"
            :style="{ left: `${(activeSegment.start / duration) * 100}%` }"
            @mousedown.stop="startResize('start', $event)"
          >
            <div class="w-0.5 h-4 bg-primary/50" />
          </div>

          <!-- 选中片段的终点滑块 -->
          <div
            v-if="activeSegment && !disabled"
            class="absolute top-0 h-full w-5 bg-white border-2 border-primary rounded-r cursor-ew-resize flex items-center justify-center z-30 shadow"
            :style="{ right: `${100 - (activeSegment.end / duration) * 100}%` }"
            @mousedown.stop="startResize('end', $event)"
          >
            <div class="w-0.5 h-4 bg-primary/50" />
          </div>
        </div>

        <!-- 片段操作按钮栏 -->
        <div class="flex items-center gap-2 flex-wrap">
          <!-- 在播放位置添加 3 秒新片段 -->
          <button
            v-if="!disabled"
            type="button"
            @click="addSegmentAtCurrent"
            class="px-2 py-1 text-xs bg-primary text-white rounded hover:bg-primary/90"
          >
            + 添加片段
          </button>
          <!-- 将当前播放位置设为选中片段的起点 -->
          <button
            v-if="!disabled && activeSegment"
            type="button"
            @click="markStart"
            class="px-2 py-1 text-xs border border-primary text-primary rounded hover:bg-primary/5"
          >
            标记起点
          </button>
          <!-- 将当前播放位置设为选中片段的终点 -->
          <button
            v-if="!disabled && activeSegment"
            type="button"
            @click="markEnd"
            class="px-2 py-1 text-xs border border-primary text-primary rounded hover:bg-primary/5"
          >
            标记终点
          </button>
          <!-- 删除当前选中的片段（至少保留一段） -->
          <button
            v-if="!disabled && segments.length > 1"
            type="button"
            @click="removeActiveSegment"
            class="px-2 py-1 text-xs text-red-500 border border-red-300 rounded hover:bg-red-50"
          >
            删除片段
          </button>
          <span class="text-xs text-text-secondary ml-auto">提示：点击片段选中，拖拽白色滑块调整边界</span>
        </div>

        <!-- 选中片段的精确输入 -->
        <div v-if="activeSegment" class="flex items-center gap-3 bg-white rounded p-2 border border-slate-200">
          <div class="flex items-center gap-1">
            <span class="text-xs text-text-secondary">起点</span>
            <input
              :value="formatTime(activeSegment.start)"
              @change="(e) => parseSegmentStart((e.target as HTMLInputElement).value)"
              type="text"
              class="input text-sm w-20"
              :disabled="disabled"
            />
          </div>
          <div class="flex items-center gap-1">
            <span class="text-xs text-text-secondary">终点</span>
            <input
              :value="formatTime(activeSegment.end)"
              @change="(e) => parseSegmentEnd((e.target as HTMLInputElement).value)"
              type="text"
              class="input text-sm w-20"
              :disabled="disabled"
            />
          </div>
          <span class="text-xs text-slate-500">
            时长 {{ formatTime(activeSegment.end - activeSegment.start) }}
          </span>
          <span class="text-xs text-primary ml-auto">片段 {{ activeSegmentIndex + 1 }}</span>
        </div>

        <!-- 片段列表 -->
        <div v-if="segments.length > 1" class="space-y-1 max-h-28 overflow-y-auto">
          <div
            v-for="(seg, idx) in segments"
            :key="idx"
            class="flex items-center gap-2 px-2 py-1 rounded text-xs cursor-pointer"
            :class="idx === activeSegmentIndex ? 'bg-primary/10' : 'hover:bg-slate-100'"
            @click="selectSegment(idx)"
          >
            <span class="font-mono text-primary w-5">{{ idx + 1 }}</span>
            <span class="font-mono">{{ formatTime(seg.start) }} - {{ formatTime(seg.end) }}</span>
            <span class="text-text-secondary">({{ formatTime(seg.end - seg.start) }})</span>
          </div>
        </div>

        <div class="text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded p-2">
          剪辑将在提交表单时由服务器处理。提交前播放器显示的是原始完整视频。
        </div>
      </div>

      <!-- 删除视频：清空上传的视频和剪辑数据 -->
      <button
        v-if="!disabled"
        type="button"
        @click="clearVideo"
        class="text-sm text-red-500 hover:underline"
      >
        删除视频
      </button>
    </div>

    <p v-if="description" class="text-xs text-text-secondary">{{ description }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onUnmounted } from 'vue'
import { uploadApi } from '@/api'

interface Segment {
  start: number
  end: number
}

interface EditorValue {
  video?: { url: string; filename: string; type: string }
  segments?: Segment[]
  audio_mode?: string
}

const props = defineProps<{
  modelValue?: EditorValue
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: EditorValue]
}>()

const fileInput = ref<HTMLInputElement | null>(null)
const videoEl = ref<HTMLVideoElement | null>(null)
const timelineEl = ref<HTMLElement | null>(null)
const uploading = ref(false)
const progress = ref(0)

const duration = ref(0)
const currentTime = ref(0)
const segments = ref<Segment[]>([])
const activeSegmentIndex = ref(0)
const audioMode = ref('keep')
const isScrubbing = ref(false)

const videoUrl = computed(() => {
  const url = props.modelValue?.video?.url || ''
  if (!url) return ''
  return url.startsWith('http') ? url : window.location.origin + url
})

const activeSegment = computed(() => {
  if (activeSegmentIndex.value < 0 || activeSegmentIndex.value >= segments.value.length) return null
  return segments.value[activeSegmentIndex.value]
})

const totalSegmentDuration = computed(() => {
  return segments.value.reduce((sum, seg) => sum + Math.max(0, seg.end - seg.start), 0)
})

// 从 modelValue 恢复
watch(() => props.modelValue, (val) => {
  console.log('[VideoEditorField] props.modelValue changed:', val)
  const incoming = val?.segments?.map(s => ({ start: s.start || 0, end: s.end || 0 })) || []
  const current = segments.value
  const changed = incoming.length !== current.length || incoming.some((s, i) => s.start !== current[i]?.start || s.end !== current[i]?.end)
  console.log('[VideoEditorField] incoming segments:', incoming, 'current:', current, 'changed:', changed)
  if (changed) {
    segments.value = incoming
    activeSegmentIndex.value = 0
  }
  const newAudioMode = val?.audio_mode || 'keep'
  if (audioMode.value !== newAudioMode) {
    audioMode.value = newAudioMode
  }
}, { immediate: true })

function save() {
  const payload = {
    video: props.modelValue?.video,
    segments: segments.value.map(s => ({ start: s.start, end: s.end })),
    audio_mode: audioMode.value,
  }

  const cur = props.modelValue
  if (
    cur?.audio_mode === payload.audio_mode &&
    JSON.stringify(cur?.segments) === JSON.stringify(payload.segments) &&
    JSON.stringify(cur?.video) === JSON.stringify(payload.video)
  ) {
    return
  }

  console.log('[VideoEditorField] save:', payload)
  emit('update:modelValue', payload)
}


function onLoadedMetadata() {
  if (videoEl.value) {
    const d = videoEl.value.duration || 0
    duration.value = d
    if (segments.value.length === 0 && d > 0) {
      segments.value = [{ start: 0, end: d }]
      save()
    }
  }
}

function onTimeUpdate() {
  if (videoEl.value && !isScrubbing.value) {
    currentTime.value = videoEl.value.currentTime
  }
}

function formatTime(seconds: number): string {
  if (!seconds || isNaN(seconds)) return '00:00'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
}

function parseTimeInput(input: string): number {
  const parts = input.split(':').map(Number)
  if (parts.length === 2) return parts[0] * 60 + parts[1]
  if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2]
  return 0
}

function segmentStyle(seg: Segment) {
  const left = (seg.start / duration.value) * 100
  const width = ((seg.end - seg.start) / duration.value) * 100
  return { left: `${left}%`, width: `${Math.max(width, 0.1)}%` }
}

function selectSegment(index: number) {
  activeSegmentIndex.value = index
}

// ===== 片段操作 =====
function addSegmentAtCurrent() {
  if (props.disabled || !videoEl.value || duration.value <= 0) return
  const time = Math.max(0, Math.min(currentTime.value, duration.value))
  const end = Math.min(time + 3, duration.value)
  console.log('[VideoEditorField] addSegmentAtCurrent:', { time, end, duration: duration.value })
  if (end > time + 0.3) {
    segments.value.push({ start: time, end })
    activeSegmentIndex.value = segments.value.length - 1
    console.log('[VideoEditorField] segments after push:', segments.value)
    save()
  }
}

function removeActiveSegment() {
  if (props.disabled || segments.value.length <= 1) return
  segments.value.splice(activeSegmentIndex.value, 1)
  activeSegmentIndex.value = Math.min(activeSegmentIndex.value, segments.value.length - 1)
  console.log('[VideoEditorField] removeActiveSegment, remaining:', segments.value)
  save()
}

function markStart() {
  if (!activeSegment.value || !videoEl.value || props.disabled) return
  const t = Math.max(0, Math.min(currentTime.value, activeSegment.value.end - 0.5))
  activeSegment.value.start = t
  videoEl.value.currentTime = t
  save()
}

function markEnd() {
  if (!activeSegment.value || !videoEl.value || props.disabled) return
  const t = Math.max(activeSegment.value.start + 0.5, Math.min(currentTime.value, duration.value))
  activeSegment.value.end = t
  save()
}

function parseSegmentStart(input: string) {
  if (!activeSegment.value) return
  const t = Math.max(0, Math.min(parseTimeInput(input), activeSegment.value.end - 0.5))
  activeSegment.value.start = t
  if (videoEl.value) videoEl.value.currentTime = t
  save()
}

function parseSegmentEnd(input: string) {
  if (!activeSegment.value) return
  const t = Math.max(activeSegment.value.start + 0.5, Math.min(parseTimeInput(input), duration.value))
  activeSegment.value.end = t
  save()
}

// ===== 时间轴交互 =====
function getTimeFromX(clientX: number): number {
  if (!timelineEl.value || !duration.value) return 0
  const rect = timelineEl.value.getBoundingClientRect()
  const percent = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width))
  return percent * duration.value
}

function onTimelineMouseDown(e: MouseEvent) {
  if (props.disabled || !videoEl.value) return
  const target = e.target as HTMLElement
  if (target.closest('.cursor-ew-resize') || target.closest('.bg-primary')) return
  const time = getTimeFromX(e.clientX)
  videoEl.value.currentTime = Math.max(0, Math.min(time, duration.value))
}

// ===== 滑块拖拽调整 =====
let resizeType: 'start' | 'end' | null = null

function startResize(type: 'start' | 'end', e: MouseEvent) {
  if (props.disabled) return
  resizeType = type
  document.addEventListener('mousemove', onResize)
  document.addEventListener('mouseup', stopResize)
  e.preventDefault()
}

function onResize(e: MouseEvent) {
  if (!resizeType || !duration.value || !activeSegment.value) return
  const time = getTimeFromX(e.clientX)
  if (resizeType === 'start') {
    activeSegment.value.start = Math.min(time, activeSegment.value.end - 0.5)
  } else {
    activeSegment.value.end = Math.max(time, activeSegment.value.start + 0.5)
  }
}

function stopResize() {
  resizeType = null
  document.removeEventListener('mousemove', onResize)
  document.removeEventListener('mouseup', stopResize)
  save()
}

// ===== 红线拖拽跳转 =====
function startScrub(e: MouseEvent) {
  if (props.disabled || !videoEl.value) return
  isScrubbing.value = true
  document.addEventListener('mousemove', onScrub)
  document.addEventListener('mouseup', stopScrub)
  onScrub(e)
  e.preventDefault()
}

function onScrub(e: MouseEvent) {
  if (!isScrubbing.value || !videoEl.value) return
  const time = getTimeFromX(e.clientX)
  const clamped = Math.max(0, Math.min(time, duration.value))
  videoEl.value.currentTime = clamped
  currentTime.value = clamped
}

function stopScrub() {
  isScrubbing.value = false
  document.removeEventListener('mousemove', onScrub)
  document.removeEventListener('mouseup', stopScrub)
}

// ===== 片段选中拖拽 =====
function onSegmentMouseDown(idx: number, e: MouseEvent) {
  if (props.disabled) return
  selectSegment(idx)

  const seg = segments.value[idx]
  const rect = timelineEl.value?.getBoundingClientRect()
  if (!rect) return

  const x = e.clientX - rect.left
  const segLeft = (seg.start / duration.value) * rect.width
  const segRight = (seg.end / duration.value) * rect.width

  const handleWidth = 12
  if (x <= segLeft + handleWidth) {
    startResize('start', e)
  } else if (x >= segRight - handleWidth) {
    startResize('end', e)
  }
}

// ===== 上传 =====
async function handleFileSelect(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) await uploadVideo(file)
}

async function handleDrop(e: DragEvent) {
  const file = e.dataTransfer?.files[0]
  if (file && file.type.startsWith('video/')) await uploadVideo(file)
}

async function uploadVideo(file: File) {
  uploading.value = true
  progress.value = 0
  try {
    const { data } = await uploadApi.upload(file, (p) => { progress.value = p })
    emit('update:modelValue', {
      video: data,
      segments: [],
      audio_mode: 'keep',
    })
    segments.value = []
    activeSegmentIndex.value = 0
    audioMode.value = 'keep'
    duration.value = 0
  } catch {
    alert('视频上传失败')
  } finally {
    uploading.value = false
  }
}

function clearVideo() {
  emit('update:modelValue', {})
  segments.value = []
  activeSegmentIndex.value = 0
  audioMode.value = 'keep'
  duration.value = 0
}

onUnmounted(() => {
  stopResize()
  stopScrub()
})
</script>
