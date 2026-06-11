<template>
  <div ref="containerRef">
    <h2 class="text-xl font-bold mb-6">数据看板</h2>
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8" :class="auth.isAdmin ? 'lg:grid-cols-3' : ''">
      <div class="stat-card card">
        <p class="text-sm text-text-secondary">总任务数</p>
        <p class="text-3xl font-bold text-primary">{{ displayTasks }}</p>
      </div>
      <div class="stat-card card">
        <p class="text-sm text-text-secondary">总提交数</p>
        <p class="text-3xl font-bold text-accent">{{ displaySubmissions }}</p>
      </div>
      <div v-if="auth.isAdmin" class="stat-card card">
        <p class="text-sm text-text-secondary">模板数</p>
        <p class="text-3xl font-bold text-warm">{{ displayTemplates }}</p>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="list-card card">
        <h3 class="font-medium mb-4">最近任务</h3>
        <div v-if="stats?.recent_tasks?.length" class="space-y-3">
          <div v-for="task in stats.recent_tasks" :key="task.id" class="list-item flex justify-between text-sm">
            <span>{{ task.title }}</span>
            <span class="text-text-secondary">{{ formatDate(task.created_at) }}</span>
          </div>
        </div>
        <p v-else class="text-text-secondary text-sm">暂无任务</p>
      </div>
      <div class="list-card card">
        <h3 class="font-medium mb-4">最近提交</h3>
        <div v-if="stats?.recent_submissions?.length" class="space-y-3">
          <div v-for="s in stats.recent_submissions" :key="s.id" class="list-item flex justify-between text-sm">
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
import { ref, onMounted, watch } from 'vue'
import { gsap } from 'gsap'
import { useAuthStore } from '@/features/auth/store'
import { logger } from '@/shared/utils/logger'
import type { DashboardStats } from '@/types'
import { statsApi } from '@/api'
import { formatDate } from '@/shared/utils/format'

const auth = useAuthStore()
const stats = ref<DashboardStats | null>(null)
const containerRef = ref<HTMLElement | null>(null)

const displayTasks = ref(0)
const displaySubmissions = ref(0)
const displayTemplates = ref(0)

onMounted(async () => {
  try {
    const { data } = await statsApi.dashboard()
    stats.value = data
  } catch (e) {
    logger.error('加载仪表盘数据失败', e)
  }
})

watch(() => stats.value, (s) => {
  if (!s) return

  gsap.to({ val: displayTasks.value }, {
    val: s.total_tasks,
    duration: 1,
    ease: 'power1.out',
    onUpdate: function () {
      displayTasks.value = Math.round(this.targets()[0].val)
    }
  })

  gsap.to({ val: displaySubmissions.value }, {
    val: s.total_submissions,
    duration: 1,
    ease: 'power1.out',
    delay: 0.15,
    onUpdate: function () {
      displaySubmissions.value = Math.round(this.targets()[0].val)
    }
  })

  gsap.to({ val: displayTemplates.value }, {
    val: s.total_templates,
    duration: 1,
    ease: 'power1.out',
    delay: 0.3,
    onUpdate: function () {
      displayTemplates.value = Math.round(this.targets()[0].val)
    }
  })

  // 卡片 stagger 入场
  const ctx = gsap.context(() => {
    gsap.from('.stat-card', {
      opacity: 0,
      y: 30,
      stagger: 0.1,
      duration: 0.5,
      ease: 'power2.out'
    })

    gsap.from('.list-card', {
      opacity: 0,
      y: 20,
      stagger: 0.15,
      duration: 0.5,
      ease: 'power2.out',
      delay: 0.3
    })

    gsap.from('.list-item', {
      opacity: 0,
      x: -12,
      stagger: 0.05,
      duration: 0.35,
      ease: 'power2.out',
      delay: 0.5
    })
  }, containerRef.value)

  return () => ctx.revert()
}, { once: true })
</script>
