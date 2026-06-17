<template>
  <div ref="containerRef">
    <h2 class="text-xl font-bold mb-6">
      数据看板
    </h2>

    <!-- 指标卡片：图标 + 数字 + 标签 -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
      <div class="stat-card card card-hover flex items-center gap-4 h-full min-w-0">
        <div class="w-11 h-11 rounded-xl bg-primary/10 flex items-center justify-center shrink-0">
          <svg
            class="w-5 h-5 text-primary"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="1.5"
              d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
            />
          </svg>
        </div>
        <div>
          <p class="text-2xl font-bold text-text-primary leading-none">
            {{ displayTasks }}
          </p>
          <p class="text-xs text-text-secondary mt-1">
            总任务数
          </p>
        </div>
      </div>

      <div class="stat-card card card-hover flex items-center gap-4 h-full min-w-0">
        <div class="w-11 h-11 rounded-xl bg-accent/10 flex items-center justify-center shrink-0">
          <svg
            class="w-5 h-5 text-accent"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="1.5"
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        </div>
        <div>
          <p class="text-2xl font-bold text-text-primary leading-none">
            {{ displaySubmissions }}
          </p>
          <p class="text-xs text-text-secondary mt-1">
            总提交数
          </p>
        </div>
      </div>

      <div
        v-if="auth.isAdmin"
        class="stat-card card card-hover flex items-center gap-4 h-full min-w-0"
      >
        <div class="w-11 h-11 rounded-xl bg-warm/10 flex items-center justify-center shrink-0">
          <svg
            class="w-5 h-5 text-warm"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="1.5"
              d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z"
            />
          </svg>
        </div>
        <div>
          <p class="text-2xl font-bold text-text-primary leading-none">
            {{ displayTemplates }}
          </p>
          <p class="text-xs text-text-secondary mt-1">
            模板数
          </p>
        </div>
      </div>

      <!-- 占位卡片：完成率 -->
      <div class="stat-card card card-hover flex items-center gap-4 h-full min-w-0">
        <div class="w-11 h-11 rounded-xl bg-slate-100 flex items-center justify-center shrink-0">
          <svg
            class="w-5 h-5 text-text-secondary"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="1.5"
              d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"
            />
          </svg>
        </div>
        <div>
          <p class="text-2xl font-bold text-text-primary leading-none">
            {{ completionRate }}
          </p>
          <p class="text-xs text-text-secondary mt-1">
            完成率（{{ stats?.completed_tasks ?? 0 }}/{{ stats?.published_tasks ?? 0 }}）
          </p>
        </div>
      </div>
    </div>

    <!-- 最近列表 -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="list-card card">
        <h3 class="font-medium mb-4 text-sm text-text-secondary">
          最近任务
        </h3>
        <div
          v-if="stats?.recent_tasks?.length"
          class="space-y-1"
        >
          <div
            v-for="task in stats.recent_tasks"
            :key="task.id"
            class="list-item flex items-center justify-between text-sm px-2 py-1.5 rounded-lg hover:bg-slate-50 transition-colors cursor-pointer"
            @click="$router.push(`/dashboard/test/${task.id}`)"
          >
            <span class="truncate pr-4 text-text-primary">{{ task.title }}</span>
            <span class="text-xs text-slate-400 shrink-0">{{ formatDate(task.created_at) }}</span>
          </div>
        </div>
        <p
          v-else
          class="text-text-secondary text-sm py-4 text-center"
        >
          暂无任务
        </p>
      </div>

      <div class="list-card card">
        <h3 class="font-medium mb-4 text-sm text-text-secondary">
          最近提交
        </h3>
        <div
          v-if="stats?.recent_submissions?.length"
          class="space-y-1"
        >
          <div
            v-for="s in stats.recent_submissions"
            :key="s.id"
            class="list-item flex items-center justify-between text-sm px-2 py-1.5 rounded-lg hover:bg-slate-50 transition-colors"
          >
            <span class="truncate pr-4 text-text-primary">任务 #{{ s.task_id }}</span>
            <span class="text-xs text-slate-400 shrink-0">{{ formatDate(s.created_at) }}</span>
          </div>
        </div>
        <p
          v-else
          class="text-text-secondary text-sm py-4 text-center"
        >
          暂无提交
        </p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, computed } from 'vue'
import { useRouter } from 'vue-router'
import { gsap } from 'gsap'
import { useAuthStore } from '@/features/auth/store'
import { logger } from '@/shared/utils/logger'
import type { DashboardStats } from '@/types'
import { statsApi } from '@/api'
import { formatDate } from '@/shared/utils/format'

const auth = useAuthStore()
const stats = ref<DashboardStats | null>(null)
const containerRef = ref<HTMLElement | null>(null)
const router = useRouter()

const displayTasks = ref(0)
const displaySubmissions = ref(0)
const displayTemplates = ref(0)

let animCtx: gsap.Context | null = null

onUnmounted(() => {
  animCtx?.revert()
})

const completionRate = computed(() => {
  // 完成率 = 被至少一个测试员提交过的任务数 / 已发布任务数。
  // 分子用 distinct submitted task_id（不含草稿、不计同任务多次提交），永远在 [0%, 100%]。
  if (!stats.value || stats.value.published_tasks === 0) return '0%'
  const rate = (stats.value.completed_tasks / stats.value.published_tasks) * 100
  return `${Math.round(rate)}%`
})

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
  animCtx = gsap.context(() => {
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
}, { once: true })
</script>
