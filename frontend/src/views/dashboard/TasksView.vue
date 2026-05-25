<template>
  <div>
    <h2 class="text-xl font-bold mb-6">任务大厅</h2>
    <div v-if="tasks.length" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <div v-for="task in tasks" :key="task.id" class="card hover:shadow-md transition-shadow">
        <div class="flex items-center justify-between mb-2">
          <div class="flex items-center gap-2">
            <span
              class="text-xs px-2 py-0.5 rounded"
              :class="submittedIds.has(task.id) ? 'bg-accent/10 text-accent' : 'bg-primary/10 text-primary'"
            >
              {{ submittedIds.has(task.id) ? '已完成' : '待完成' }}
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
          v-if="!submittedIds.has(task.id)"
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
    <p v-else class="text-text-secondary">暂无分配给你的任务</p>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import type { TestTask, Submission } from '@/types'
import { taskApi, submissionApi } from '@/api'

const router = useRouter()
const tasks = ref<TestTask[]>([])
const submittedIds = ref<Set<number>>(new Set())

onMounted(async () => {
  try {
    const [{ data: taskList }, { data: subs }] = await Promise.all([
      taskApi.list(),
      submissionApi.list(),
    ])
    tasks.value = taskList.filter(t => t.status === 'published')
    submittedIds.value = new Set(
      subs.filter((s: Submission) => s.status === 'submitted').map((s: Submission) => s.task_id)
    )
  } catch (e: any) {
    console.error(e)
    alert('加载任务失败：' + (e.response?.data?.detail || e.message))
  }
})

function startTest(taskId: number) {
  router.push(`/dashboard/test/${taskId}`)
}
</script>
