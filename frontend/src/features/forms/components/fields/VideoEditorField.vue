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
      v-if="!videoUrl"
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
        accept="video/*"
        class="hidden"
        @change="handleFileSelect"
      >
      <!-- 视频图标 -->
      <svg
        class="h-5 w-5 shrink-0 text-slate-400 group-hover:text-primary"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          stroke-linecap="round"
          stroke-linejoin="round"
          stroke-width="1.5"
          d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
        />
      </svg>

      <span class="flex-1 text-sm text-text-secondary truncate">
        {{ uploading ? `上传中 ${progress}%` : '拖拽视频到此处，或点击选择' }}
      </span>

      <button
        type="button"
        class="shrink-0 text-sm font-medium text-primary hover:text-primary/80 disabled:opacity-50"
        :disabled="uploading"
        @click="fileInput?.click()"
      >
        {{ uploading ? '上传中...' : '选择视频' }}
      </button>
    </div>

    <!-- 视频编辑区：播放器 + 时间轴 + 剪辑控制 -->
    <div
      v-else
      class="space-y-3"
    >
      <!-- 视频播放器 -->
      <div class="relative rounded-lg overflow-hidden bg-black">
        <video
          ref="videoEl"
          :src="videoUrl"
          class="w-full max-h-96"
          controls
          @loadedmetadata="onLoadedMetadata"
          @timeupdate="onTimeUpdate"
        />
      </div>

      <!-- 剪辑控制 -->
      <div
        v-if="duration > 0"
        class="bg-slate-50 border border-slate-200 rounded-lg p-4 space-y-3"
      >
        <!-- 音频处理模式选择：提交后由服务器执行音频滤镜 -->
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="text-sm font-medium">音频处理</span>
            <select
              v-model="audioMode"
              :disabled="disabled"
              class="input text-sm py-1"
              @change="save"
            >
              <option value="keep">
                保留原声
              </option>
              <option value="mute">
                静音（去掉声音）
              </option>
              <option value="video_black">
                视频黑屏（只保留声音）
              </option>
            </select>
          </div>
          <span class="text-xs text-text-secondary">
            {{ segments.length }} 段 / 总时长 {{ formatTime(totalSegmentDuration) }}
          </span>
        </div>

        <!-- 缩放控制 -->
        <div class="flex items-center gap-2">
          <span class="text-xs text-text-secondary">时间轴缩放</span>
          <button
            type="button"
            :disabled="zoom <= 1"
            class="text-xs px-2 py-1 rounded border border-slate-200 hover:bg-slate-100 disabled:opacity-40"
            @click="zoomOut"
          >
            -
          </button>
          <span class="text-xs text-text-secondary w-12 text-center">{{ Math.round(zoom * 100) }}%</span>
          <button
            type="button"
            :disabled="zoom >= 10"
            class="text-xs px-2 py-1 rounded border border-slate-200 hover:bg-slate-100 disabled:opacity-40"
            @click="zoomIn"
          >
            +
          </button>
          <button
            type="button"
            class="text-xs px-2 py-1 rounded border border-slate-200 hover:bg-slate-100"
            @click="zoomFit"
          >
            适应
          </button>
          <span class="text-xs text-text-secondary ml-auto">Ctrl+滚轮缩放 · 空格播放/暂停 · ←→微调 · Shift+←→调边界 · [标记起点 · ]标记终点 · Delete删除</span>
        </div>

        <!-- 时间轴 -->
        <div
          ref="timelineContainer"
          class="relative h-12 bg-slate-200 rounded overflow-x-auto overflow-y-hidden select-none"
          @mousedown="onTimelineMouseDown"
          @wheel="onWheel"
        >
          <div
            ref="timelineEl"
            class="relative h-full"
            :style="{ width: `${zoom * 100}%`, minWidth: '100%' }"
          >
            <!-- 删除区域（斜线纹理） -->
            <div
              class="absolute inset-0 opacity-20"
              style="background-image: repeating-linear-gradient(45deg, transparent, transparent 6px, #64748b 6px, #64748b 7px);"
            />

            <!-- 时间刻度 -->
            <div class="absolute bottom-0 left-0 right-0 h-3 flex items-end pointer-events-none">
              <div
                v-for="tick in timeTicks"
                :key="tick.time"
                class="absolute bottom-0 border-l border-slate-400/40"
                :style="{ left: `${tick.left}%`, height: tick.major ? '10px' : '5px' }"
              />
            </div>
            <div class="absolute top-0 left-0 right-0 h-3 flex items-start pointer-events-none">
              <span
                v-for="tick in majorTicks"
                :key="tick.time"
                class="absolute text-[9px] text-slate-500 font-mono"
                :style="{ left: `${tick.left}%`, transform: 'translateX(-50%)' }"
              >
                {{ tick.label }}
              </span>
            </div>

            <!-- 保留片段 -->
            <div
              v-for="(seg, idx) in segments"
              :key="idx"
              class="absolute top-2 bottom-3 flex items-center justify-center text-[10px] text-white font-bold overflow-hidden transition-all rounded"
              :class="idx === activeSegmentIndex ? 'bg-primary z-20 ring-2 ring-white' : 'bg-primary/70 z-10 hover:bg-primary/80'"
              :style="segmentStyle(seg)"
              @mousedown.stop="onSegmentMouseDown(idx, $event)"
            >
              <span v-if="(seg.end - seg.start) / duration > 0.04">{{ idx + 1 }}</span>
            </div>

            <!-- 当前播放位置（可拖动） -->
            <div
              class="absolute top-0 bottom-0 w-3 -ml-1.5 z-20 cursor-ew-resize group"
              :style="{ left: `${(currentTime / duration) * 100}%` }"
              @mousedown.stop="startScrub"
            >
              <div class="absolute left-1/2 top-0 bottom-0 w-0.5 bg-red-500 -translate-x-1/2" />
              <div class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-3.5 h-3.5 bg-red-500 rounded-full shadow ring-2 ring-white group-hover:scale-110 transition-transform" />
            </div>

            <!-- 选中片段的起点滑块 -->
            <div
              v-if="activeSegment && !disabled"
              class="absolute top-0 bottom-0 w-5 bg-white border-2 border-primary rounded-l cursor-ew-resize flex items-center justify-center z-30 shadow"
              :style="{ left: `${(activeSegment.start / duration) * 100}%` }"
              @mousedown.stop="startResize('start', $event)"
            >
              <div class="w-0.5 h-4 bg-primary/50" />
            </div>

            <!-- 选中片段的终点滑块 -->
            <div
              v-if="activeSegment && !disabled"
              class="absolute top-0 bottom-0 w-5 bg-white border-2 border-primary rounded-r cursor-ew-resize flex items-center justify-center z-30 shadow"
              :style="{ right: `${100 - (activeSegment.end / duration) * 100}%` }"
              @mousedown.stop="startResize('end', $event)"
            >
              <div class="w-0.5 h-4 bg-primary/50" />
            </div>
          </div>
        </div>

        <!-- 片段操作按钮栏 -->
        <div class="flex items-center gap-2 flex-wrap">
          <!-- 在播放位置添加 3 秒新片段 -->
          <button
            v-if="!disabled"
            type="button"
            class="px-2 py-1 text-xs bg-primary text-white rounded hover:bg-primary/90"
            @click="addSegmentAtCurrent"
          >
            + 添加片段
          </button>
          <!-- 将当前播放位置设为选中片段的起点 -->
          <button
            v-if="!disabled && activeSegment"
            type="button"
            class="px-2 py-1 text-xs border border-primary text-primary rounded hover:bg-primary/5"
            @click="markStart"
          >
            标记起点
          </button>
          <!-- 将当前播放位置设为选中片段的终点 -->
          <button
            v-if="!disabled && activeSegment"
            type="button"
            class="px-2 py-1 text-xs border border-primary text-primary rounded hover:bg-primary/5"
            @click="markEnd"
          >
            标记终点
          </button>
          <!-- 删除当前选中的片段（至少保留一段） -->
          <button
            v-if="!disabled && segments.length > 1"
            type="button"
            class="px-2 py-1 text-xs text-red-500 border border-red-300 rounded hover:bg-red-50"
            @click="removeActiveSegment"
          >
            删除片段
          </button>
          <span class="text-xs text-text-secondary ml-auto">提示：点击片段选中，拖拽白色滑块调整边界</span>
        </div>

        <!-- 选中片段的精确输入 -->
        <div
          v-if="activeSegment"
          class="flex items-center gap-3 bg-white rounded p-2 border border-slate-200"
        >
          <div class="flex items-center gap-1">
            <span class="text-xs text-text-secondary">起点</span>
            <input
              :value="formatTime(activeSegment.start)"
              type="text"
              class="input text-sm w-20"
              :disabled="disabled"
              @change="(e) => parseSegmentStart((e.target as HTMLInputElement).value)"
            >
          </div>
          <div class="flex items-center gap-1">
            <span class="text-xs text-text-secondary">终点</span>
            <input
              :value="formatTime(activeSegment.end)"
              type="text"
              class="input text-sm w-20"
              :disabled="disabled"
              @change="(e) => parseSegmentEnd((e.target as HTMLInputElement).value)"
            >
          </div>
          <span class="text-xs text-slate-500">
            时长 {{ formatTime(activeSegment.end - activeSegment.start) }}
          </span>
          <span class="text-xs text-primary ml-auto">片段 {{ activeSegmentIndex + 1 }}</span>
        </div>

        <!-- 片段列表 -->
        <div
          v-if="segments.length > 1"
          class="space-y-1 max-h-28 overflow-y-auto"
        >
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
        class="text-sm text-red-500 hover:underline"
        @click="clearVideo"
      >
        删除视频
      </button>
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
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { uploadApi } from '@/api'
import { logger } from '@/shared/utils/logger'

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
const timelineContainer = ref<HTMLElement | null>(null)
const uploading = ref(false)
const progress = ref(0)

const duration = ref(0)
const currentTime = ref(0)
const segments = ref<Segment[]>([])
const activeSegmentIndex = ref(0)
const audioMode = ref('keep')
const isScrubbing = ref(false)
const isDragging = ref(false)
const zoom = ref(1)

// 时间刻度
const SNAP_THRESHOLD = 0.3 // 吸附阈值（秒）
const NUDGE_STEP = 0.5     // 播放头微调步长
const NUDGE_BOUNDARY_STEP = 0.1 // 边界微调步长

let saveTimer: ReturnType<typeof setTimeout> | null = null

const videoUrl = computed(() => {
  const url = props.modelValue?.video?.url || ''
  if (!url) return ''
  return url.startsWith('http') ? url : window.location.origin + url
})

// 后端第一次保存草稿时会移动视频文件，导致 videoUrl 变化。
// 这里在 URL 变化时自动恢复播放进度，避免播放器卡住。
watch(videoUrl, (newUrl, oldUrl) => {
  if (!newUrl || !oldUrl || newUrl === oldUrl || !videoEl.value) return
  const video = videoEl.value
  const wasPlaying = !video.paused
  const lastTime = video.currentTime || 0

  const handleCanPlay = () => {
    if (lastTime > 0 && lastTime < (video.duration || Infinity)) {
      video.currentTime = lastTime
    }
    if (wasPlaying) {
      video.play().catch(() => {})
    }
    video.removeEventListener('canplay', handleCanPlay)
  }
  video.addEventListener('canplay', handleCanPlay)
})

const activeSegment = computed(() => {
  if (activeSegmentIndex.value < 0 || activeSegmentIndex.value >= segments.value.length) return null
  return segments.value[activeSegmentIndex.value]
})

const totalSegmentDuration = computed(() => {
  return segments.value.reduce((sum, seg) => sum + Math.max(0, seg.end - seg.start), 0)
})

// 时间轴刻度
const timeTicks = computed(() => {
  if (!duration.value) return []
  const ticks: { time: number; left: number; major: boolean }[] = []
  const step = duration.value <= 60 ? 5 : duration.value <= 300 ? 15 : 60
  for (let t = 0; t <= duration.value; t += step) {
    ticks.push({ time: t, left: (t / duration.value) * 100, major: true })
  }
  // 次要刻度
  const minorStep = step / 5
  for (let t = 0; t <= duration.value; t += minorStep) {
    if (ticks.find((tk) => Math.abs(tk.time - t) < 0.01)) continue
    ticks.push({ time: t, left: (t / duration.value) * 100, major: false })
  }
  return ticks
})

const majorTicks = computed(() => {
  return timeTicks.value
    .filter((t) => t.major)
    .map((t) => ({
      time: t.time,
      left: t.left,
      label: formatTime(t.time),
    }))
})

// 从 modelValue 恢复
watch(() => props.modelValue, (val) => {
  logger.debug('[VideoEditorField] props.modelValue changed', { val })
  const incoming = val?.segments?.map(s => ({ start: s.start || 0, end: s.end || 0 })) || []
  const current = segments.value
  const changed = incoming.length !== current.length || incoming.some((s, i) => s.start !== current[i]?.start || s.end !== current[i]?.end)
  logger.debug('[VideoEditorField] segments compare', { incoming, current, changed })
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
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => doSave(), 200)
}

function doSave() {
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

  logger.debug('[VideoEditorField] save', { payload })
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

onMounted(() => {
  window.addEventListener('keydown', onKeyDown)
})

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
  logger.debug('[VideoEditorField] addSegmentAtCurrent', { time, end, duration: duration.value })
  if (end > time + 0.3) {
    segments.value.push({ start: time, end })
    activeSegmentIndex.value = segments.value.length - 1
    logger.debug('[VideoEditorField] segments after push', { segments: segments.value })
    save()
  }
}

function removeActiveSegment() {
  if (props.disabled || segments.value.length <= 1) return
  segments.value.splice(activeSegmentIndex.value, 1)
  activeSegmentIndex.value = Math.min(activeSegmentIndex.value, segments.value.length - 1)
  logger.debug('[VideoEditorField] removeActiveSegment', { segments: segments.value })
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
  if (!timelineContainer.value || !timelineEl.value || !duration.value) return 0
  const containerRect = timelineContainer.value.getBoundingClientRect()
  const scrollLeft = timelineContainer.value.scrollLeft
  const innerWidth = containerRect.width * zoom.value
  const x = clientX - containerRect.left + scrollLeft
  const percent = Math.max(0, Math.min(1, x / innerWidth))
  return percent * duration.value
}

function scrollToTime(time: number) {
  if (!timelineContainer.value || !duration.value || zoom.value <= 1) return
  const containerWidth = timelineContainer.value.clientWidth
  const innerWidth = containerWidth * zoom.value
  const px = (time / duration.value) * innerWidth
  const targetScroll = px - containerWidth / 2
  timelineContainer.value.scrollLeft = Math.max(0, targetScroll)
}

function onTimelineMouseDown(e: MouseEvent) {
  if (props.disabled || !videoEl.value) return
  const target = e.target as HTMLElement
  if (target.closest('.cursor-ew-resize') || target.closest('.bg-primary')) return
  const time = getTimeFromX(e.clientX)
  videoEl.value.currentTime = Math.max(0, Math.min(time, duration.value))
}

// ===== 吸附辅助 =====
function snapTime(time: number, excludeIndex?: number): number {
  // 吸附到播放头
  if (Math.abs(time - currentTime.value) < SNAP_THRESHOLD) {
    return currentTime.value
  }
  // 吸附到其他片段边界
  for (let i = 0; i < segments.value.length; i++) {
    if (excludeIndex !== undefined && i === excludeIndex) continue
    const seg = segments.value[i]
    if (Math.abs(time - seg.start) < SNAP_THRESHOLD) return seg.start
    if (Math.abs(time - seg.end) < SNAP_THRESHOLD) return seg.end
  }
  // 吸附到起点/终点
  if (time < SNAP_THRESHOLD) return 0
  if (Math.abs(time - duration.value) < SNAP_THRESHOLD) return duration.value
  return time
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
  let time = getTimeFromX(e.clientX)
  time = snapTime(time, activeSegmentIndex.value)
  if (resizeType === 'start') {
    activeSegment.value.start = Math.max(0, Math.min(time, activeSegment.value.end - 0.5))
  } else {
    activeSegment.value.end = Math.max(activeSegment.value.start + 0.5, Math.min(time, duration.value))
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
  const container = timelineContainer.value
  if (!container || !duration.value) return

  const containerRect = container.getBoundingClientRect()
  const scrollLeft = container.scrollLeft
  const innerWidth = containerRect.width * zoom.value

  const x = e.clientX - containerRect.left + scrollLeft
  const segLeftPx = (seg.start / duration.value) * innerWidth
  const segRightPx = (seg.end / duration.value) * innerWidth
  const segWidthPx = segRightPx - segLeftPx

  // 动态边界检测：边缘 15% 或固定 16px（取较大值）
  const edgeRatio = 0.15
  const minHandlePx = 16
  const handlePx = Math.max(minHandlePx, segWidthPx * edgeRatio)

  if (x <= segLeftPx + handlePx) {
    startResize('start', e)
  } else if (x >= segRightPx - handlePx) {
    startResize('end', e)
  }
}

// ===== 上传 =====
async function handleFileSelect(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) await uploadVideo(file)
}

async function handleDrop(e: DragEvent) {
  isDragging.value = false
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
    isDragging.value = false
  }
}

function clearVideo() {
  emit('update:modelValue', {})
  segments.value = []
  activeSegmentIndex.value = 0
  audioMode.value = 'keep'
  duration.value = 0
}

// ===== 缩放控制 =====
function zoomIn() {
  zoom.value = Math.min(10, +(zoom.value + 0.5).toFixed(1))
}
function zoomOut() {
  zoom.value = Math.max(1, +(zoom.value - 0.5).toFixed(1))
}
function zoomFit() {
  zoom.value = 1
  if (timelineContainer.value) {
    timelineContainer.value.scrollLeft = 0
  }
}
function onWheel(e: WheelEvent) {
  if (!e.ctrlKey && !e.metaKey) return
  e.preventDefault()
  const delta = e.deltaY > 0 ? -0.3 : 0.3
  const newZoom = +(zoom.value + delta).toFixed(1)
  zoom.value = Math.max(1, Math.min(10, newZoom))
}

// ===== 键盘快捷键 =====
function togglePlay() {
  if (!videoEl.value) return
  if (videoEl.value.paused) {
    videoEl.value.play()
  } else {
    videoEl.value.pause()
  }
}

function nudgePlayhead(delta: number) {
  if (!videoEl.value || !duration.value) return
  videoEl.value.currentTime = Math.max(0, Math.min(duration.value, videoEl.value.currentTime + delta))
}

function nudgeBoundary(delta: number) {
  if (!activeSegment.value || !videoEl.value) return
  const seg = activeSegment.value
  if (resizeType === 'start' || resizeType === null) {
    seg.start = Math.max(0, Math.min(seg.start + delta, seg.end - 0.5))
  } else {
    seg.end = Math.max(seg.start + 0.5, Math.min(seg.end + delta, duration.value))
  }
  videoEl.value.currentTime = Math.max(0, Math.min(videoEl.value.currentTime + delta, duration.value))
  save()
}

function onKeyDown(e: KeyboardEvent) {
  // 忽略输入框内的按键
  const target = e.target as HTMLElement
  if (target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement || target.isContentEditable) {
    return
  }

  switch (e.key) {
    case ' ':
    case 'Spacebar':
      e.preventDefault()
      togglePlay()
      break
    case 'ArrowLeft':
      e.preventDefault()
      if (e.shiftKey && activeSegment.value) {
        nudgeBoundary(-NUDGE_BOUNDARY_STEP)
      } else {
        nudgePlayhead(-NUDGE_STEP)
      }
      break
    case 'ArrowRight':
      e.preventDefault()
      if (e.shiftKey && activeSegment.value) {
        nudgeBoundary(NUDGE_BOUNDARY_STEP)
      } else {
        nudgePlayhead(NUDGE_STEP)
      }
      break
    case 'Delete':
    case 'Backspace':
      if (segments.value.length > 1 && activeSegment.value) {
        e.preventDefault()
        removeActiveSegment()
      }
      break
    case '[':
      e.preventDefault()
      markStart()
      break
    case ']':
      e.preventDefault()
      markEnd()
      break
  }
}

onUnmounted(() => {
  stopResize()
  stopScrub()
  window.removeEventListener('keydown', onKeyDown)
})
</script>
