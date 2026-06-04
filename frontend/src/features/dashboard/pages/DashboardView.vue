<template>
  <div>
    <h2 class="text-xl font-bold mb-6">数据看板</h2>
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8" :class="auth.isAdmin ? 'lg:grid-cols-3' : ''">
      <div class="card">
        <p class="text-sm text-text-secondary">总任务数</p>
        <p class="text-3xl font-bold text-primary">{{ stats?.total_tasks || 0 }}</p>
      </div>
      <div class="card">
        <p class="text-sm text-text-secondary">总提交数</p>
        <p class="text-3xl font-bold text-accent">{{ stats?.total_submissions || 0 }}</p>
      </div>
      <div v-if="auth.isAdmin" class="card">
        <p class="text-sm text-text-secondary">模板数</p>
        <p class="text-3xl font-bold text-warm">{{ stats?.total_templates || 0 }}</p>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="card">
        <h3 class="font-medium mb-4">最近任务</h3>
        <div v-if="stats?.recent_tasks?.length" class="space-y-3">
          <div v-for="task in stats.recent_tasks" :key="task.id" class="flex justify-between text-sm">
            <span>{{ task.title }}</span>
            <span class="text-text-secondary">{{ formatDate(task.created_at) }}</span>
          </div>
        </div>
        <p v-else class="text-text-secondary text-sm">暂无任务</p>
      </div>
      <div class="card">
        <h3 class="font-medium mb-4">最近提交</h3>
        <div v-if="stats?.recent_submissions?.length" class="space-y-3">
          <div v-for="s in stats.recent_submissions" :key="s.id" class="flex justify-between text-sm">
            <span>任务 #{{ s.task_id }}</span>
            <span class="text-text-secondary">{{ formatDate(s.created_at) }}</span>
          </div>
        </div>
        <p v-else class="text-text-secondary text-sm">暂无提交</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/features/auth/store'
import type { DashboardStats } from '@/types'
import { statsApi } from '@/api'
import { formatDate } from '@/shared/utils/format'

const auth = useAuthStore()
const stats = ref<DashboardStats | null>(null)

onMounted(async () => {
  try {
    const { data } = await statsApi.dashboard()
    stats.value = data
  } catch (e) {
    console.error(e)
  }
})
</script>
