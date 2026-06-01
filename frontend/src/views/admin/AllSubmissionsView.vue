<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">测试结果</h2>
      <div class="flex items-center gap-3">
        <select v-model="selectedZoneId" class="input text-sm py-1.5">
          <option value="">全部分区</option>
          <option v-for="z in zones" :key="z.id" :value="z.id">{{ z.name }}</option>
        </select>
        <button @click="exportCSV" class="btn-warm text-sm">导出 CSV</button>
      </div>
    </div>

    <!-- 看板式分区展示 -->
    <div v-if="zoneColumns.length" class="flex gap-4 overflow-x-auto pb-2">
      <div
        v-for="col in zoneColumns"
        :key="col.zone.id"
        class="flex-shrink-0 w-80 flex flex-col max-h-[calc(100vh-180px)]"
      >
        <!-- 列标题 -->
        <div class="flex items-center justify-between mb-3 px-1">
          <div class="flex items-center gap-2">
            <span class="text-sm font-bold">{{ col.zone.name }}</span>
            <span class="text-xs px-1.5 py-0.5 rounded-full bg-slate-100 text-text-secondary">{{ col.items.length }}</span>
          </div>
        </div>

        <!-- 提交卡片列表 -->
        <div class="flex-1 overflow-y-auto space-y-2 pr-1">
          <div
            v-for="s in col.items"
            :key="s.id"
            class="card p-3 cursor-pointer hover:shadow-md transition-shadow"
            @click="openDetail(s)"
          >
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-medium text-text-secondary">{{ taskNameById[s.task_id] || s.task_id }}</span>
              <span
                class="text-xs px-1.5 py-0.5 rounded"
                :class="s.status === 'submitted' ? 'bg-accent/10 text-accent' : 'bg-primary/10 text-primary'"
              >
                {{ s.status }}
              </span>
            </div>
            <div class="text-sm font-medium mb-1">{{ s.user?.name || s.user_id }}</div>
            <div class="text-xs text-text-secondary">{{ formatDate(s.created_at) }}</div>

            <!-- 快捷预览：展示表单数据前3个字段 -->
            <div v-if="s.data && Object.keys(s.data).length" class="mt-2 space-y-1">
              <div
                v-for="key in Object.keys(s.data).slice(0, 3)"
                :key="key"
                class="text-xs truncate"
              >
                <span class="text-text-secondary">{{ key }}:</span>
                <span class="ml-1">{{ formatPreviewValue(s.data[key]) }}</span>
              </div>
              <div v-if="Object.keys(s.data).length > 3" class="text-xs text-text-secondary">+{{ Object.keys(s.data).length - 3 }} 个字段</div>
            </div>

            <div class="mt-2 flex items-center justify-end gap-2">
              <button @click.stop="openDetail(s)" class="text-xs text-primary hover:underline">查看</button>
              <button v-if="authStore.user" @click.stop="removeSubmission(s)" class="text-xs text-red-500 hover:underline">删除</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="card p-8 text-center text-text-secondary text-sm">
      当前没有测试结果
    </div>

    <!-- 详情弹窗 -->
    <div v-if="selected" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" @click.self="selected = null">
      <div class="card w-full max-w-5xl max-h-[90vh] overflow-auto min-w-0">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">测试详情</h3>
          <div class="flex items-center gap-3">
            <button v-if="authStore.user && selected" @click="removeSubmission(selected)" class="text-sm px-2 py-1 rounded bg-red-50 text-red-500 hover:bg-red-100 transition-colors">删除</button>
            <button @click="selected = null" class="text-text-secondary hover:text-text-primary">✕</button>
          </div>
        </div>

        <div class="space-y-4 min-w-0">
          <div class="grid grid-cols-2 gap-3 text-sm">
            <div><span class="text-text-secondary">用户：</span>{{ selected.user?.name || selected.user_id }}</div>
            <div><span class="text-text-secondary">任务ID：</span>{{ selected.task_id }}</div>
            <div><span class="text-text-secondary">状态：</span>{{ selected.status }}</div>
            <div><span class="text-text-secondary">提交时间：</span>{{ formatDate(selected.created_at) }}</div>
          </div>

          <!-- 表单数据 -->
          <div v-if="selected.data && Object.keys(selected.data).length">
            <h4 class="font-medium mb-2 text-sm">表单内容</h4>
            <div class="space-y-3">
              <div v-for="(value, key) in selected.data" :key="key" class="bg-slate-50 p-3 rounded">
                <div class="text-xs text-text-secondary mb-2">{{ key }}</div>

                <!-- 文件类型 -->
                <div v-if="isFileValue(value)">
                  <div class="flex items-center gap-2 mb-2 min-w-0">
                    <span class="text-lg shrink-0">{{ fileIcon(value.type) }}</span>
                    <span class="text-sm break-all min-w-0">{{ value.filename || value.url?.split('/').pop() }}</span>
                    <a :href="value.url" target="_blank" class="text-xs text-primary hover:underline shrink-0">下载</a>
                  </div>
                  <video v-if="value.type?.startsWith('video/')" :src="fullUrl(value.url)" controls class="w-full max-h-64 rounded" />
                  <audio v-else-if="value.type?.startsWith('audio/')" :src="fullUrl(value.url)" controls class="w-full" />
                  <img v-else-if="value.type?.startsWith('image/')" :src="fullUrl(value.url)" class="max-h-48 rounded object-contain max-w-full" />
                </div>

                <!-- 视频剪辑 -->
                <div v-else-if="isVideoEditorValue(value)" class="space-y-2">
                  <div class="flex items-center gap-2 mb-2 min-w-0">
                    <span class="text-lg shrink-0">{{ fileIcon(value.video?.type) }}</span>
                    <span class="text-sm break-all min-w-0">{{ value.video?.filename || value.video?.url?.split('/').pop() }}</span>
                    <a :href="value.video?.url" target="_blank" class="text-xs text-primary hover:underline shrink-0">下载</a>
                  </div>
                  <video v-if="value.video?.type?.startsWith('video/')" :src="fullUrl(value.video?.url)" controls class="w-full max-h-64 rounded" />
                  <div v-if="value.segments?.length" class="text-xs text-text-secondary">
                    片段：{{ value.segments.map((s: any) => formatTime(s.start) + '-' + formatTime(s.end)).join(', ') }}
                  </div>
                  <div v-if="value.audio_mode" class="text-xs text-text-secondary">
                    音频：{{ value.audio_mode === 'keep' ? '保留原声' : value.audio_mode === 'mute' ? '静音' : '视频黑屏' }}
                  </div>
                </div>

                <!-- 时间轴标记 -->
                <div v-else-if="Array.isArray(value) && value.length && value[0]?.timestamp !== undefined" class="space-y-1">
                  <div v-for="(item, idx) in value" :key="idx" class="text-sm flex gap-2">
                    <span class="text-primary font-mono">{{ formatTime(item.timestamp) }}</span>
                    <span>{{ item.label }}</span>
                  </div>
                </div>

                <!-- AI 交流结果（Gemini / Qwen 多轮对话） -->
                <div v-else-if="isAIResponse(value)" class="space-y-3 max-w-full">
                  <div
                    v-for="(msg, idx) in aiMessages(value)"
                    :key="idx"
                    class="space-y-2 p-3 bg-white rounded-lg border border-slate-100 break-words"
                  >
                    <div class="flex items-center justify-between">
                      <span class="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded">对话 {{ idx + 1 }}</span>
                      <span class="text-xs text-text-secondary">{{ msg.model }}</span>
                    </div>
                    <div>
                      <span class="text-xs text-text-secondary">用户：</span>
                      <span class="text-sm break-all whitespace-pre-wrap">{{ msg.prompt }}</span>
                    </div>
                    <div>
                      <span class="text-xs text-text-secondary">AI：</span>
                      <span class="text-sm whitespace-pre-wrap break-all">{{ msg.response }}</span>
                    </div>
                  </div>
                </div>

                <!-- AI 对话（chat 字段） -->
                <div v-else-if="isChatMessages(value)" class="space-y-3 max-w-full">
                  <div
                    v-for="(msg, idx) in value"
                    :key="idx"
                    class="space-y-1 p-3 bg-white rounded-lg border border-slate-100 break-words"
                  >
                    <div class="flex items-center justify-between">
                      <span class="text-xs font-medium text-text-secondary">对话 {{ idx + 1 }}</span>
                    </div>
                    <div>
                      <span class="text-xs text-text-secondary">用户：</span>
                      <span class="text-sm break-all">{{ msg.user }}</span>
                    </div>
                    <div>
                      <span class="text-xs text-text-secondary">AI：</span>
                      <span class="text-sm whitespace-pre-wrap break-all">{{ msg.ai }}</span>
                    </div>
                  </div>
                </div>

                <!-- Lyria 生成结果 -->
                <div v-else-if="isLyriaValue(value)" class="space-y-3">
                  <div class="space-y-2">
                    <div v-if="value.song_name">
                      <span class="text-xs text-text-secondary">歌名：</span>
                      <span class="text-sm">{{ value.song_name }}</span>
                    </div>
                    <div v-if="value.model">
                      <span class="text-xs text-text-secondary">模型：</span>
                      <span class="text-sm">{{ value.model }}</span>
                    </div>
                    <div v-if="value.output_format">
                      <span class="text-xs text-text-secondary">输出格式：</span>
                      <span class="text-sm">{{ value.output_format }}</span>
                    </div>
                    <div v-if="value.prompt">
                      <span class="text-xs text-text-secondary">提示词：</span>
                      <p class="text-sm whitespace-pre-wrap break-all">{{ value.prompt }}</p>
                    </div>
                  </div>
                  <audio v-if="value.audio_url" :src="fullUrl(value.audio_url)" controls class="w-full" />
                </div>

                <!-- 评分 -->
                <div v-else-if="typeof value === 'number' && value >= 1 && value <= 10">
                  <div class="flex items-center gap-1">
                    <span v-for="n in Math.floor(value)" :key="n" class="text-lg text-yellow-400">★</span>
                    <span v-for="n in (10 - Math.floor(value))" :key="n" class="text-lg text-slate-200">★</span>
                    <span class="text-sm text-text-secondary ml-1">{{ value }}</span>
                  </div>
                </div>

                <!-- 普通对象：键值对卡片 -->
                <div v-else-if="value && typeof value === 'object' && !Array.isArray(value)" class="space-y-1">
                  <div v-for="(v, k) in value" :key="k" class="flex gap-2 text-sm min-w-0">
                    <span class="text-text-secondary shrink-0">{{ k }}：</span>
                    <span class="break-all min-w-0">{{ formatSimpleValue(v) }}</span>
                  </div>
                </div>

                <!-- 普通文本/其他 -->
                <div v-else class="text-sm whitespace-pre-wrap break-all">{{ formatSimpleValue(value) }}</div>
              </div>
            </div>
          </div>

          <!-- 独立上传文件（向后兼容） -->
          <div v-if="selected.files?.length">
            <h4 class="font-medium mb-2 text-sm">附件</h4>
            <div class="space-y-2">
              <div v-for="f in selected.files" :key="f.id" class="flex items-center gap-3 bg-slate-50 p-3 rounded">
                <span class="text-lg">{{ fileIcon(f.type) }}</span>
                <div class="flex-1 min-w-0">
                  <div class="text-sm break-all">{{ f.filename || f.url.split('/').pop() }}</div>
                  <div class="text-xs text-text-secondary">{{ f.type }}</div>
                </div>
                <a :href="f.url" target="_blank" class="text-sm text-primary hover:underline whitespace-nowrap">打开</a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import type { Submission, Zone, TestTask } from '@/types'
import { submissionApi, zoneApi, taskApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { formatDate, exportToCSV } from '@/utils/format'

const authStore = useAuthStore()

const submissions = ref<Submission[]>([])
const zones = ref<Zone[]>([])
const tasks = ref<TestTask[]>([])
const selected = ref<Submission | null>(null)
const selectedZoneId = ref<number | ''>('')

const taskNameById = computed(() => {
  const map: Record<number, string> = {}
  for (const t of tasks.value) {
    map[t.id] = t.title
  }
  return map
})

const zoneNameByTaskId = computed(() => {
  const map: Record<number, string> = {}
  for (const t of tasks.value) {
    if (t.zone_id) {
      const zone = zones.value.find(z => z.id === t.zone_id)
      if (zone) map[t.id] = zone.name
    }
  }
  return map
})

const filteredSubmissions = computed(() => {
  if (!selectedZoneId.value) return submissions.value
  const taskIdsInZone = new Set(
    tasks.value.filter(t => t.zone_id === selectedZoneId.value).map(t => t.id)
  )
  return submissions.value.filter(s => taskIdsInZone.has(s.task_id))
})

/** 按分区分组的看板列数据 */
const zoneColumns = computed(() => {
  const columns: { zone: { id: number; name: string }; items: Submission[] }[] = []

  for (const zone of zones.value) {
    const items = filteredSubmissions.value.filter(
      s => zoneNameByTaskId.value[s.task_id] === zone.name
    )
    columns.push({ zone, items })
  }

  // 未分区的提交
  const unzoned = filteredSubmissions.value.filter(
    s => !zoneNameByTaskId.value[s.task_id]
  )
  if (unzoned.length) {
    columns.push({ zone: { id: 0, name: '未分区' }, items: unzoned })
  }

  return columns.filter(c => c.items.length > 0)
})

onMounted(async () => {
  try {
    const { data: subs } = await submissionApi.list()
    submissions.value = subs
  } catch (e: any) {
    console.error('加载提交失败', e)
  }
  try {
    const { data: zlist } = await zoneApi.list()
    zones.value = zlist
  } catch {
    // 无权限查看分区，忽略
  }
  try {
    const { data: tlist } = await taskApi.list()
    tasks.value = tlist
  } catch (e: any) {
    console.error('加载任务失败', e)
  }
})

function openDetail(s: Submission) {
  selected.value = s
}

async function removeSubmission(s: Submission) {
  if (!confirm(`确定要删除用户 "${s.user?.name || s.user_id}" 的这条提交记录吗？关联的文件也会被删除。`))
    return
  try {
    await submissionApi.delete(s.id)
    submissions.value = submissions.value.filter((item) => item.id !== s.id)
    if (selected.value?.id === s.id) {
      selected.value = null
    }
  } catch (e: any) {
    alert('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

async function deleteAll() {
  const count = submissions.value.length
  if (!count) {
    alert('当前没有测试结果')
    return
  }
  if (!confirm(`警告：确定要删除全部 ${count} 条测试结果吗？此操作不可恢复，关联的所有文件也会被删除。`))
    return
  try {
    await submissionApi.deleteAll()
    submissions.value = []
    selected.value = null
    alert('已全部删除')
  } catch (e: any) {
    alert('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

function isFileValue(value: any): boolean {
  return value && typeof value === 'object' && value.url && value.type
}

function isVideoEditorValue(value: any): boolean {
  return value && typeof value === 'object' && value.video && value.video.url && value.video.type
}

/** 判断是否为 AI 对话数据（支持单条对象或数组） */
function isAIResponse(value: any): boolean {
  if (!value || typeof value !== 'object') return false
  // 数组格式（多轮对话）
  if (Array.isArray(value)) {
    return value.length > 0 && value.every(
      (item) => item && typeof item === 'object' && 'prompt' in item && 'response' in item
    )
  }
  // 单条对象格式（向后兼容）
  return 'prompt' in value && 'response' in value
}

/** 统一转为数组格式 */
function aiMessages(value: any): { prompt: string; response: string; model: string }[] {
  if (Array.isArray(value)) return value
  if (value && 'prompt' in value) return [value]
  return []
}

function isChatMessages(value: any): boolean {
  return Array.isArray(value) && value.length > 0 && value.every(
    (item) => item && typeof item === 'object' && 'user' in item && 'ai' in item
  )
}

function isLyriaValue(value: any): boolean {
  return value && typeof value === 'object' && !Array.isArray(value) && (
    'song_name' in value || 'model' in value || 'output_format' in value || 'prompt' in value || 'audio_url' in value
  )
}

function fullUrl(url: string): string {
  if (!url) return ''
  return url.startsWith('http') ? url : window.location.origin + url
}

function fileIcon(type: string) {
  if (!type) return '📄'
  if (type.startsWith('audio/')) return '🔊'
  if (type.startsWith('video/')) return '🎬'
  if (type.startsWith('image/')) return '🖼️'
  return '📄'
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

function formatSimpleValue(value: any): string {
  if (value === null || value === undefined) return ''
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) return value.map(formatSimpleValue).join(', ')
  return JSON.stringify(value)
}

/** 卡片预览：将字段值格式化为短文本 */
function formatPreviewValue(value: any): string {
  if (value === null || value === undefined) return '-'
  if (typeof value === 'string') {
    return value.length > 20 ? value.slice(0, 20) + '...' : value
  }
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) {
    if (value.length === 0) return '[]'
    return `[${value.length} 项]`
  }
  if (typeof value === 'object') {
    if (value.url) return value.filename || '文件'
    if (value.response) return value.response.slice(0, 20) + '...'
    return `{${Object.keys(value).length} 个字段}`
  }
  return String(value)
}

function exportCSV() {
  const data = filteredSubmissions.value
  if (!data.length) {
    alert('当前没有可导出的数据')
    return
  }
  const rows = data.map(s => ({
    分区: zoneNameByTaskId[s.task_id] || '-',
    任务: taskNameById[s.task_id] || s.task_id,
    用户: s.user?.name || s.user_id,
    状态: s.status,
    提交时间: formatDate(s.created_at),
    ...s.data,
  }))
  const zoneLabel = selectedZoneId.value
    ? zones.value.find(z => z.id === selectedZoneId.value)?.name || '分区'
    : '全部'
  exportToCSV(rows, `test-results-${zoneLabel}.csv`)
}
</script>
