<template>
  <div ref="containerRef">
    <h2 class="text-xl font-bold mb-6">
      任务大厅
    </h2>

    <!-- 按分区展示测试任务 -->
    <div v-if="groupedTasks.length">
      <div
        v-for="(group, idx) in groupedTasks"
        :id="`zone-${sectionKey(group, idx)}`"
        :key="group.zone?.id ?? 'ungrouped-' + idx"
        class="mb-8"
      >
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-xl font-semibold flex items-center gap-3">
            {{ group.zone?.name ?? '未分区' }}
            <span class="text-xs font-medium text-text-secondary bg-slate-100 rounded-full px-2.5 py-0.5">{{ group.tasks.length }}</span>
          </h3>
          <button
            class="text-text-secondary hover:text-text-primary transition-colors p-1 rounded-lg hover:bg-slate-100"
            :aria-label="collapsedMap[sectionKey(group, idx)] ? '展开' : '收起'"
            @click="toggleSection(sectionKey(group, idx))"
          >
            <svg
              class="w-4 h-4 transition-transform duration-200"
              :class="collapsedMap[sectionKey(group, idx)] ? '-rotate-90' : ''"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M19 9l-7 7-7-7"
              />
            </svg>
          </button>
        </div>
        <div
          v-show="!collapsedMap[sectionKey(group, idx)]"
          class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
        >
          <div
            v-for="task in group.tasks"
            :key="task.id"
            class="task-card card card-hover relative flex flex-col"
          >
            <!-- 右上角状态标签 -->
            <div class="absolute top-4 right-4 flex items-center gap-1.5">
              <span
                class="text-[10px] font-medium px-2 py-0.5 rounded-full"
                :class="submissionStore.submittedTaskIds.has(task.id) ? 'bg-accent/10 text-accent' : 'bg-primary/10 text-primary'"
              >
                {{ submissionStore.submittedTaskIds.has(task.id) ? '已完成' : '待完成' }}
              </span>
            </div>

            <!-- 可重复标签 -->
            <div
              v-if="task.repeatable"
              class="mb-3"
            >
              <span
                class="inline-block text-[10px] font-medium px-2 py-0.5 rounded-full bg-warm/10 text-warm"
              >
                可重复
              </span>
            </div>

            <!-- 标题 -->
            <h3 class="font-medium text-text-primary leading-snug pr-16 mb-2">
              {{ task.title }}
            </h3>

            <!-- 描述（有内容才显示） -->
            <p
              v-if="task.description"
              class="text-sm text-text-secondary mb-4 line-clamp-2"
            >
              {{ task.description }}
            </p>

            <!-- 元数据行：截止时间 / 可重复 -->
            <div class="flex items-center gap-3 mt-auto mb-4">
              <span
                v-if="task.deadline"
                class="flex items-center gap-1 text-[11px] text-text-secondary"
              >
                <svg
                  class="w-3.5 h-3.5"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="1.5"
                    d="M12 6v6l4 2m6-2a10 10 0 11-20 0 10 10 0 0120 0z"
                  />
                </svg>
                {{ formatDeadline(task.deadline) }}
              </span>
              <span
                v-if="task.repeatable && task.template?.title"
                class="text-[11px] text-warm"
              >可重复</span>
            </div>

            <!-- 操作按钮 -->
            <button
              v-if="!submissionStore.submittedTaskIds.has(task.id)"
              class="btn-primary w-full text-sm"
              @click="startTest(task.id)"
            >
              开始测试
            </button>
            <button
              v-else-if="task.repeatable"
              class="btn-ghost-warm w-full text-sm"
              @click="startTest(task.id)"
            >
              再次测试
            </button>
            <button
              v-else
              class="w-full text-sm px-4 py-2 rounded-xl bg-slate-100 text-text-secondary hover:bg-slate-200 transition-colors"
              @click="startTest(task.id)"
            >
              查看结果
            </button>
          </div>
        </div>
      </div>
    </div>
    <p
      v-else
      class="text-text-secondary text-sm"
    >
      暂无分配给你的测试任务
    </p>

    <!-- 评测任务区域 -->
    <div
      id="zone-review"
      class="mb-8"
    >
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-xl font-semibold flex items-center gap-3">
          评测任务
        </h3>
        <button
          class="text-text-secondary hover:text-text-primary transition-colors p-1 rounded-lg hover:bg-slate-100"
          :aria-label="collapsedMap['review'] ? '展开' : '收起'"
          @click="toggleSection('review')"
        >
          <svg
            class="w-4 h-4 transition-transform duration-200"
            :class="collapsedMap['review'] ? '-rotate-90' : ''"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M19 9l-7 7-7-7"
            />
          </svg>
        </button>
      </div>
      <div
        v-show="!collapsedMap['review']"
        class="card bg-slate-50/50 border-dashed border-slate-200 py-12 text-center"
      >
        <span class="text-3xl mb-3 block">🔍</span>
        <p class="text-sm text-text-secondary font-medium">
          暂无评测任务
        </p>
        <p class="text-xs text-text-secondary mt-1">
          AI 测试审核功能即将上线
        </p>
      </div>
    </div>

    <!-- 右侧电梯导航 -->
    <div class="fixed right-4 top-1/2 -translate-y-1/2 z-50 hidden lg:flex flex-col gap-2 bg-white/80 backdrop-blur-sm rounded-xl p-2 border border-slate-100 shadow-sm">
      <button
        v-for="item in navItems"
        :key="item.id"
        class="group relative flex items-center justify-center w-8 h-8 rounded-lg hover:bg-slate-100 transition-colors"
        :title="item.label"
        @click="scrollToZone(item.id)"
      >
        <span class="w-2 h-2 rounded-full bg-slate-300 group-hover:bg-primary transition-colors" />
        <span class="absolute right-full mr-2 px-2 py-1 rounded-lg bg-slate-800 text-white text-xs whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none">
          {{ item.label }}
        </span>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { gsap } from 'gsap'
import { useTaskStore } from '@/features/tasks/store'
import { useSubmissionStore } from '@/features/submissions/store'
import type { TestTask, Zone } from '@/types'

const router = useRouter()
const taskStore = useTaskStore()
const submissionStore = useSubmissionStore()
const containerRef = ref<HTMLElement | null>(null)
let animCtx: gsap.Context | null = null

const collapsedMap = ref<Record<string, boolean>>({})

function sectionKey(group: TaskGroup, idx: number): string {
  return group.zone?.id?.toString() ?? `ungrouped-${idx}`
}

function toggleSection(key: string) {
  collapsedMap.value[key] = !collapsedMap.value[key]
}

const navItems = computed(() => {
  const items = groupedTasks.value.map((g, i) => ({
    id: `zone-${sectionKey(g, i)}`,
    label: g.zone?.name ?? '未分区',
  }))
  items.push({ id: 'zone-review', label: '评测任务' })
  return items
})

function scrollToZone(id: string) {
  const el = document.getElementById(id)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

watch(() => taskStore.publishedTasks.length, async (len) => {
  if (len === 0) return
  await nextTick()
  animCtx?.revert()
  animCtx = gsap.context(() => {
    gsap.from('.task-card', {
      opacity: 0,
      y: 16,
      stagger: 0.06,
      duration: 0.4,
      ease: 'power2.out',
    })
  }, containerRef.value)
})

onUnmounted(() => {
  animCtx?.revert()
})

const ZONE_COLORS = ['bg-primary', 'bg-warm', 'bg-accent']

interface TaskGroup {
  zone: Zone | null
  tasks: TestTask[]
  color: string
}

const groupedTasks = computed(() => {
  const groups = new Map<number | null, { zone: Zone | null; tasks: TestTask[] }>()
  for (const task of taskStore.publishedTasks) {
    const zid = task.zone_id ?? null
    if (!groups.has(zid)) {
      groups.set(zid, { zone: task.zone ?? null, tasks: [] })
    }
    groups.get(zid)!.tasks.push(task)
  }

  const result: TaskGroup[] = []
  let colorIdx = 0
  for (const [, { zone, tasks }] of groups) {
    result.push({
      zone,
      tasks,
      color: ZONE_COLORS[colorIdx % ZONE_COLORS.length],
    })
    colorIdx++
  }
  return result
})

onMounted(() => {
  taskStore.load()
  submissionStore.load()
})

function startTest(taskId: number) {
  router.push(`/dashboard/test/${taskId}`)
}

function formatDeadline(iso: string): string {
  const d = new Date(iso)
  const now = new Date()
  const diffMs = d.getTime() - now.getTime()
  const diffDays = Math.ceil(diffMs / (1000 * 60 * 60 * 24))
  if (diffDays <= 0) return '已截止'
  if (diffDays === 1) return '明天截止'
  if (diffDays <= 7) return `${diffDays} 天后截止`
  return `${d.getMonth() + 1}月${d.getDate()}日截止`
}
</script>
