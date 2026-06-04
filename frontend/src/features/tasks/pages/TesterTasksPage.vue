<template>
  <div ref="containerRef">
    <h2 class="text-xl font-bold mb-6">任务大厅</h2>

    <!-- 按分区展示测试任务 -->
    <div v-if="groupedTasks.length">
      <div v-for="(group, idx) in groupedTasks" :key="group.zone?.id ?? 'ungrouped-' + idx" class="mb-8">
        <h3 class="text-lg font-bold mb-4 flex items-center gap-2">
          <span class="w-1.5 h-5 rounded-full" :class="group.color"></span>
          {{ group.zone?.name ?? '未分区' }}
          <span class="text-xs font-normal text-text-secondary">({{ group.tasks.length }})</span>
        </h3>
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div v-for="task in group.tasks" :key="task.id" class="task-card card hover:shadow-md transition-shadow">
            <div class="flex items-center justify-between mb-2">
              <div class="flex items-center gap-2">
                <span
                  class="text-xs px-2 py-0.5 rounded"
                  :class="submissionStore.submittedTaskIds.has(task.id) ? 'bg-accent/10 text-accent' : 'bg-primary/10 text-primary'"
                >
                  {{ submissionStore.submittedTaskIds.has(task.id) ? '已完成' : '待完成' }}
                </span>
                <span
                  v-if="task.repeatable"
                  class="text-xs px-2 py-0.5 rounded bg-warm/10 text-warm"
                >
                  可重复
                </span>
              </div>
            </div>
            <h3 class="font-medium mb-2">{{ task.title }}</h3>
            <p class="text-sm text-text-secondary mb-4 line-clamp-2">{{ task.description || '暂无描述' }}</p>
            <button
              v-if="!submissionStore.submittedTaskIds.has(task.id)"
              @click="startTest(task.id)"
              class="btn-primary w-full text-sm"
            >
              开始测试
            </button>
            <button
              v-else-if="task.repeatable"
              @click="startTest(task.id)"
              class="btn-warm w-full text-sm"
            >
              再次测试
            </button>
            <button
              v-else
              @click="startTest(task.id)"
              class="w-full text-sm px-4 py-2 rounded-lg bg-slate-100 text-text-secondary hover:bg-slate-200 transition-colors"
            >
              查看结果
            </button>
          </div>
        </div>
      </div>
    </div>
    <p v-else class="text-text-secondary text-sm">暂无分配给你的测试任务</p>

    <!-- 评测任务区域 -->
    <div>
      <h3 class="text-lg font-bold mb-4 flex items-center gap-2">
        <span class="w-1.5 h-5 rounded-full bg-warm"></span>
        评测任务
      </h3>
      <div class="card bg-slate-50/50 border-dashed border-slate-200 py-12 text-center">
        <span class="text-3xl mb-3 block">🔍</span>
        <p class="text-sm text-text-secondary font-medium">暂无评测任务</p>
        <p class="text-xs text-text-secondary mt-1">AI 测试审核功能即将上线</p>
      </div>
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
</script>
