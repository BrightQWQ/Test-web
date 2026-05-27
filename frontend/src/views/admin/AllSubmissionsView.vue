<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">测试结果</h2>
      <button @click="exportCSV" class="btn-warm text-sm">导出 CSV</button>
    </div>
    <div class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-text-secondary">
          <tr>
            <th class="text-left px-4 py-3 font-medium">任务</th>
            <th class="text-left px-4 py-3 font-medium">用户</th>
            <th class="text-left px-4 py-3 font-medium">状态</th>
            <th class="text-left px-4 py-3 font-medium">提交时间</th>
            <th class="text-left px-4 py-3 font-medium">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in submissions" :key="s.id" class="border-t border-slate-100">
            <td class="px-4 py-3">{{ s.task_id }}</td>
            <td class="px-4 py-3">{{ s.user?.name || s.user_id }}</td>
            <td class="px-4 py-3">
              <span class="text-xs px-2 py-0.5 rounded" :class="s.status === 'submitted' ? 'bg-accent/10 text-accent' : 'bg-primary/10 text-primary'">
                {{ s.status }}
              </span>
            </td>
            <td class="px-4 py-3 text-text-secondary">{{ formatDate(s.created_at) }}</td>
            <td class="px-4 py-3">
              <button @click="openDetail(s)" class="text-sm text-primary hover:underline">查看</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 详情弹窗 -->
    <div v-if="selected" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="selected = null">
      <div class="card w-full max-w-2xl max-h-[85vh] overflow-auto">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">测试详情</h3>
          <button @click="selected = null" class="text-text-secondary hover:text-text-primary">✕</button>
        </div>

        <div class="space-y-4">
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
                  <div class="flex items-center gap-2 mb-2">
                    <span class="text-lg">{{ fileIcon(value.type) }}</span>
                    <span class="text-sm">{{ value.filename || value.url?.split('/').pop() }}</span>
                    <a :href="value.url" target="_blank" class="text-xs text-primary hover:underline">下载</a>
                  </div>
                  <video v-if="value.type?.startsWith('video/')" :src="fullUrl(value.url)" controls class="w-full max-h-64 rounded" />
                  <audio v-else-if="value.type?.startsWith('audio/')" :src="fullUrl(value.url)" controls class="w-full" />
                  <img v-else-if="value.type?.startsWith('image/')" :src="fullUrl(value.url)" class="max-h-48 rounded object-contain" />
                </div>

                <!-- 时间轴标记 -->
                <div v-else-if="Array.isArray(value) && value.length && value[0]?.timestamp !== undefined" class="space-y-1">
                  <div v-for="(item, idx) in value" :key="idx" class="text-sm flex gap-2">
                    <span class="text-primary font-mono">{{ formatTime(item.timestamp) }}</span>
                    <span>{{ item.label }}</span>
                  </div>
                </div>

                <!-- AI 交流结果（Qwen 等） -->
                <div v-else-if="isAIResponse(value)" class="text-sm space-y-2">
                  <div class="flex items-center gap-2">
                    <span class="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded">AI 分析</span>
                    <span class="text-xs text-text-secondary">{{ value.model }}</span>
                  </div>
                  <p class="text-sm text-text-secondary line-clamp-3">{{ value.response }}</p>
                </div>

                <!-- AI 对话（chat 字段） -->
                <div v-else-if="isChatMessages(value)" class="space-y-3">
                  <div
                    v-for="(msg, idx) in value"
                    :key="idx"
                    class="space-y-1 p-3 bg-white rounded-lg border border-slate-100"
                  >
                    <div class="flex items-center justify-between">
                      <span class="text-xs font-medium text-text-secondary">对话 {{ idx + 1 }}</span>
                    </div>
                    <div>
                      <span class="text-xs text-text-secondary">用户：</span>
                      <span class="text-sm">{{ msg.user }}</span>
                    </div>
                    <div>
                      <span class="text-xs text-text-secondary">AI：</span>
                      <span class="text-sm whitespace-pre-wrap">{{ msg.ai }}</span>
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
                      <p class="text-sm whitespace-pre-wrap">{{ value.prompt }}</p>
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
                  <div v-for="(v, k) in value" :key="k" class="flex gap-2 text-sm">
                    <span class="text-text-secondary shrink-0">{{ k }}：</span>
                    <span class="break-words">{{ formatSimpleValue(v) }}</span>
                  </div>
                </div>

                <!-- 普通文本/其他 -->
                <div v-else class="text-sm whitespace-pre-wrap break-words">{{ formatSimpleValue(value) }}</div>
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
                  <div class="text-sm truncate">{{ f.filename || f.url.split('/').pop() }}</div>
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
import { ref, onMounted } from 'vue'
import type { Submission } from '@/types'
import { submissionApi } from '@/api'
import { formatDate, exportToCSV } from '@/utils/format'

const submissions = ref<Submission[]>([])
const selected = ref<Submission | null>(null)

onMounted(async () => {
  const { data } = await submissionApi.list()
  submissions.value = data
})

function openDetail(s: Submission) {
  selected.value = s
}

function isFileValue(value: any): boolean {
  return value && typeof value === 'object' && value.url && value.type
}

function isAIResponse(value: any): boolean {
  return value && typeof value === 'object' && !Array.isArray(value) && (
    ('prompt' in value && 'response' in value) ||
    ('done' in value)
  )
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

function exportCSV() {
  const rows = submissions.value.map(s => ({
    任务ID: s.task_id,
    用户: s.user?.name || s.user_id,
    状态: s.status,
    提交时间: formatDate(s.created_at),
    ...s.data,
  }))
  exportToCSV(rows, 'test-results.csv')
}
</script>
