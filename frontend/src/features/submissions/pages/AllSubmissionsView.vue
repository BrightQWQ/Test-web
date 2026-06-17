<template>
  <div ref="containerRef">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">
        测试结果
      </h2>
      <div class="flex items-center gap-3">
        <select
          v-model="selectedZoneId"
          class="input text-sm py-1.5"
        >
          <option value="">
            全部分区
          </option>
          <option
            v-for="z in zoneStore.zones"
            :key="z.id"
            :value="z.id"
          >
            {{ z.name }}
          </option>
        </select>
        <select
          v-model="selectedTaskId"
          class="input text-sm py-1.5 min-w-[180px]"
        >
          <option value="">
            选择任务以导出...
          </option>
          <option
            v-for="t in taskStore.tasks"
            :key="t.id"
            :value="t.id"
          >
            {{ t.title }}
          </option>
        </select>
        <template v-if="selectedTaskId">
          <button
            class="btn-warm text-sm"
            @click="exportXlsx"
          >
            导出 Excel
          </button>
          <button
            class="btn-accent text-sm"
            @click="exportHtml"
          >
            导出 HTML 报告
          </button>
        </template>
      </div>
    </div>

    <!-- 看板式分区展示 -->
    <div
      v-if="zoneColumns.length"
      class="flex gap-4 overflow-x-auto pb-2"
    >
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
            :data-id="s.id"
            class="card p-3 cursor-pointer hover:shadow-md transition-shadow"
            @click="openDetail(s)"
          >
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-medium text-text-secondary truncate pr-2">{{ taskNameById[s.task_id] || s.task_id }}</span>
              <span
                class="text-[10px] font-medium px-2 py-0.5 rounded-full shrink-0"
                :class="s.status === 'submitted' ? 'bg-accent/10 text-accent' : 'bg-slate-100 text-text-secondary'"
              >
                {{ s.status === 'submitted' ? '已提交' : '草稿' }}
              </span>
            </div>
            <div class="text-sm font-medium mb-1">
              {{ s.user?.name || s.user_id }}
            </div>
            <div class="text-xs text-text-secondary">
              {{ formatDate(s.created_at) }}
            </div>

            <div class="mt-2 flex items-center justify-end gap-1">
              <button
                class="p-1.5 rounded-lg text-text-secondary hover:text-primary hover:bg-primary/5 transition-colors"
                title="查看"
                @click.stop="openDetail(s)"
              >
                <svg
                  class="w-4 h-4"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                ><path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                /><path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
                /></svg>
              </button>
              <button
                v-if="authStore.isAdmin"
                class="p-1.5 rounded-lg text-text-secondary hover:text-red-500 hover:bg-red-50 transition-colors"
                title="删除"
                @click.stop="removeSubmission(s.id)"
              >
                <svg
                  class="w-4 h-4"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                ><path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                /></svg>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div
      v-else
      class="card p-8 text-center text-text-secondary text-sm"
    >
      当前没有测试结果
    </div>

    <!-- 详情抽屉 -->
    <SubmissionDetailDrawer
      v-if="selectedSubmission"
      :submission="selectedSubmission"
      :can-delete="authStore.isAdmin"
      :has-prev="selectedIndex !== null && selectedIndex > 0"
      :has-next="selectedIndex !== null && selectedIndex < flatSubmissions.length - 1"
      :current-index="selectedIndex ?? 0"
      :total-count="flatSubmissions.length"
      @close="selectedIndex = null"
      @delete="selectedSubmission && removeSubmission(selectedSubmission.id)"
      @prev="prevDetail"
      @next="nextDetail"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch, nextTick, onUnmounted, onActivated } from 'vue'
import type { Submission } from '@/types'
import { gsap } from 'gsap'
import { useAuthStore } from '@/features/auth/store'
import { useSubmissionStore } from '@/features/submissions/store'
import { useZoneStore } from '@/features/zones/store'
import { useTaskStore } from '@/features/tasks/store'
import { submissionApi } from '@/features/submissions/api'
import { formatDate } from '@/shared/utils/format'
import { downloadBlob } from '@/shared/utils/download'
import SubmissionDetailDrawer from '@/features/submissions/components/SubmissionDetailDrawer.vue'

const authStore = useAuthStore()
const submissionStore = useSubmissionStore()
const zoneStore = useZoneStore()
const taskStore = useTaskStore()
const containerRef = ref<HTMLElement | null>(null)
let animCtx: gsap.Context | null = null

watch(() => submissionStore.submissions.length, async (len) => {
  if (len === 0) return
  await nextTick()
  animCtx?.revert()
  animCtx = gsap.context(() => {
    gsap.from('.card', {
      opacity: 0,
      y: 12,
      stagger: 0.04,
      duration: 0.35,
      ease: 'power2.out',
    })
  }, containerRef.value)
})

onUnmounted(() => {
  animCtx?.revert()
})

const selectedIndex = ref<number | null>(null)
const selectedZoneId = ref<number | ''>('')
const selectedTaskId = ref<number | ''>('')

const taskNameById = computed(() => {
  const map: Record<number, string> = {}
  for (const t of taskStore.tasks) {
    map[t.id] = t.title
  }
  return map
})

const zoneNameByTaskId = computed(() => {
  const map: Record<number, string> = {}
  for (const t of taskStore.tasks) {
    if (t.zone_id) {
      const zone = zoneStore.zones.find(z => z.id === t.zone_id)
      if (zone) map[t.id] = zone.name
    }
  }
  return map
})

const filteredSubmissions = computed(() => {
  if (!selectedZoneId.value) return submissionStore.submissions
  const taskIdsInZone = new Set(
    taskStore.tasks.filter(t => t.zone_id === selectedZoneId.value).map(t => t.id)
  )
  return submissionStore.submissions.filter(s => taskIdsInZone.has(s.task_id))
})

/** 扁平化的提交列表（用于抽屉导航） */
const flatSubmissions = computed(() => {
  const result: Submission[] = []
  for (const col of zoneColumns.value) {
    result.push(...col.items)
  }
  return result
})

const selectedSubmission = computed(() => {
  if (selectedIndex.value === null) return null
  const list = flatSubmissions.value
  if (selectedIndex.value >= list.length) {
    selectedIndex.value = list.length > 0 ? list.length - 1 : null
  }
  return list[selectedIndex.value ?? 0]
})

/** 按分区分组的看板列数据 */
const zoneColumns = computed(() => {
  const columns: { zone: { id: number; name: string }; items: Submission[] }[] = []

  for (const zone of zoneStore.zones) {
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

onMounted(() => {
  submissionStore.load()
  zoneStore.load()
  taskStore.load()
})

// 键盘导航
onActivated(() => {
  window.addEventListener('keydown', onKeydown)
})
onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})

function onKeydown(e: KeyboardEvent) {
  if (selectedIndex.value === null) return
  if (e.key === 'ArrowLeft') {
    e.preventDefault()
    prevDetail()
  } else if (e.key === 'ArrowRight') {
    e.preventDefault()
    nextDetail()
  } else if (e.key === 'Escape') {
    selectedIndex.value = null
  }
}

function openDetail(s: Submission) {
  const idx = flatSubmissions.value.findIndex(item => item.id === s.id)
  selectedIndex.value = idx >= 0 ? idx : null
}

function prevDetail() {
  if (selectedIndex.value === null || selectedIndex.value <= 0) return
  selectedIndex.value--
}

function nextDetail() {
  if (selectedIndex.value === null || selectedIndex.value >= flatSubmissions.value.length - 1) return
  selectedIndex.value++
}

async function removeSubmission(id: number) {
  if (!confirm('确定要删除这条提交记录吗？关联的文件也会被删除。')) return
  const el = containerRef.value?.querySelector(`.card[data-id="${id}"]`)
  if (el) {
    await gsap.to(el, { opacity: 0, scale: 0.92, duration: 0.25, ease: 'power2.in' }).then()
  }
  try {
    await submissionStore.remove(id)
    // 重新计算选中索引：按 id 查找新位置，找不到则关闭
    const newIdx = flatSubmissions.value.findIndex(s => s.id === id)
    if (newIdx === -1) {
      selectedIndex.value = null
    }
  } catch (e: any) {
    alert('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

async function deleteAll() {
  const count = submissionStore.submissions.length
  if (!count) {
    alert('当前没有测试结果')
    return
  }
  if (!confirm(`警告：确定要删除全部 ${count} 条测试结果吗？此操作不可恢复，关联的所有文件也会被删除。`)) return
  try {
    await submissionStore.removeAll()
    selectedIndex.value = null
    alert('已全部删除')
  } catch (e: any) {
    alert('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

async function exportXlsx() {
  if (!selectedTaskId.value) {
    alert('请先选择要导出的任务')
    return
  }
  try {
    const response = await submissionApi.exportXlsx(Number(selectedTaskId.value))
    downloadBlob(response.data, `test-results-task-${selectedTaskId.value}.xlsx`)
  } catch (e: any) {
    alert('导出失败：' + (e.response?.data?.detail || e.message))
  }
}

async function exportHtml() {
  if (!selectedTaskId.value) {
    alert('请先选择要导出的任务')
    return
  }
  try {
    const response = await submissionApi.exportHtml(Number(selectedTaskId.value))
    downloadBlob(response.data, `test-results-task-${selectedTaskId.value}.html`)
  } catch (e: any) {
    alert('导出失败：' + (e.response?.data?.detail || e.message))
  }
}
</script>
